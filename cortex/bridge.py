from datetime import datetime
import json
import re
import sqlite3
import traceback
from uuid import uuid4

from PySide6.QtCore import QObject, Property, QTimer, Signal, Slot, QUrl
from PySide6.QtGui import QDesktopServices
from studyqueues.learning_store import GRADES
from .clock import Focus, duration, decimal, workday
from .storage import check_day, check_time, shift, TASK


class Bridge(QObject):
    changed = Signal()
    pulse = Signal()
    libraryChanged = Signal()
    message = Signal(str)
    alert = Signal(str,bool)

    def __init__(self, store, now=datetime.now):
        super().__init__()
        self.store = store
        self.now = now
        self.today = self.selected = workday(now())
        self.period = 7
        self.focus = Focus(store.get('focus'))
        self.rest = store.get('rest')
        self.alarms = set(store.get('alarms',[]))
        self._data = {}
        self._clock = {}
        self._library = {}
        self.load_catalogue()
        self.refresh()
        self.refresh_clock()
        self.pending = {}
        self.writer = QTimer(self,interval=220,singleShot=True)
        self.writer.timeout.connect(self.flush)
        self.ticker = QTimer(self,interval=500)
        self.ticker.timeout.connect(self.tick)
        self.ticker.start()

    @Property('QVariantMap', notify=changed)
    def data(self):
        return self._data

    @Property('QVariantMap', notify=pulse)
    def clock(self):
        return self._clock

    @Property('QVariantMap', notify=libraryChanged)
    def library(self):
        return self._library

    def load_catalogue(self):
        db = self.store.db
        subjects = [dict(r) for r in db.execute('SELECT * FROM subjects ORDER BY rowid')]
        topics = [dict(r) for r in db.execute('SELECT * FROM topics ORDER BY position,rowid')]
        items = [dict(r) for r in db.execute("""SELECT m.id,m.title,m.topic_id,m.kind,m.number,m.status,m.secured,
            t.title AS topic,t.subject_id AS sub,
            (SELECT grade FROM checks WHERE material_id=m.id ORDER BY at DESC LIMIT 1) AS last
            FROM materials m JOIN topics t ON t.id=m.topic_id ORDER BY m.number,t.position,m.rowid""")]
        for s in subjects:
            rows = [r for r in items if r['sub']==s['id']]
            s.update(total=len(rows), learned=sum(r['status']==2 for r in rows),
                     errors=sum(r['last'] in GRADES[1:] for r in rows))
        self._library = dict(subjects=subjects,items=items,topics=topics)
        self.libraryChanged.emit()

    def refresh(self):
        self._data = self.store.plan(self.today,self.selected,self.period)
        self._data['path'] = str(self.store.directory)
        self._data['period'] = self.period
        self._data['linked'] = [self.store.one('task',key) for key in self.focus.state['tasks']]
        self.changed.emit()

    def refresh_clock(self):
        f = self.focus
        now = self.now()
        stamp = int(now.timestamp())
        state = f.state
        rest = self.rest or {}
        left = max(0,rest.get('end',0)-stamp)
        value = dict(strict=state['strict'],seconds=f.elapsed,limit=state['limit'] or self.store.settings['minutes']*60,
                     active=bool(state['start']),running=f.running,subject=state['subject'],tasks=state['tasks'],
                     rest=rest.get('kind',''),left=left,span=rest.get('span',0),day=state.get('day',self.today),
                     epoch=stamp,wall=now.strftime('%H:%M:%S'))
        if value!=self._clock:
            self._clock=value
            self.pulse.emit()

    def persist(self):
        self.store.put('focus',self.focus.state)
        self.store.put('rest',self.rest)

    @Slot()
    def close(self):
        self.ticker.stop()
        self.writer.stop()
        self.flush()
        self.focus.pause()
        with self.store.db:
            self.persist()

    def end_rest(self, now):
        r = self.rest
        if not r:
            return
        end = min(now.timestamp(), r.get('end',now.timestamp()))
        self.store.save('log',dict(id=uuid4().hex,day=r['day'],kind=r['kind'],note=r['note'],
                                  start=datetime.fromtimestamp(r['start']).isoformat(),
                                  at=datetime.fromtimestamp(end).isoformat(), seconds=max(0,int(end-r['start']))))
        self.rest=None

    @Slot()
    def tick(self):
        try:
            self._tick()
        except (sqlite3.Error,OSError,ValueError) as e:
            self.focus.running = False
            self.message.emit(str(e))

    def _tick(self):
        now = self.now()
        stamp = int(now.timestamp())
        day = workday(now)
        f = self.focus
        dirty = f.tick() and (f.elapsed%5==0 or not f.running)
        refresh = False
        if day!=self.today:
            if self.today==self.selected:
                self.selected=day
            self.today=day
            refresh=True
        notices = []
        if self.rest and self.rest.get('end',stamp+1)<=stamp:
            self.end_rest(now)
            refresh=dirty=True
            notices.append(('Медитация завершена',False))
        s = f.state
        if s['strict'] and s['start'] and f.elapsed>=s['limit'] and not s['notified']:
            s['notified']=True
            notices.append(('Время вышло. Продолжаю учитывать работу.',False))
            dirty=True
        for e in self._data['agenda']:
            key = e['id']+str(e['leave'])
            if key not in self.alarms and 0 <= stamp-e['leave'] < 60:
                self.alarms.add(key)
                self.store.put('alarms',list(self.alarms)[-500:])
                outdoor = e['kind']=='event'
                if outdoor:
                    f.pause()
                notices.append((('Пора выходить · ' if outdoor else 'Начало · ')+e['title'],outdoor))
                dirty=True
        if dirty:
            with self.store.db:
                self.persist()
        if refresh:
            self.refresh()
        self.refresh_clock()
        for text,home in notices:
            self.alert.emit(text,home)

    @Slot(str,'QVariantMap',result='QVariant')
    def query(self, name, args):
        s = self.store
        if name=='render':
            if not hasattr(self,'reader'):
                from .reader import Reader
                self.reader=Reader()
            return self.reader.render(args['text'])
        if name=='read':
            key = args['id']
            return self.pending[key] if key in self.pending else s.get('draft:'+key,None)
        if name=='ticket':
            m = s.material(args['id'])
            m['checks'] = [dict(r) for r in s.db.execute('SELECT grade,at,note FROM checks WHERE material_id=? ORDER BY at DESC',(m['id'],))]
            m['links'] = [r[0] for r in s.db.execute("""SELECT practice_id FROM dependencies WHERE theory_id=?
                      UNION SELECT theory_id FROM dependencies WHERE practice_id=?""",(m['id'],m['id']))]
            return m
        if name=='search':
            return [json.loads(r[0]) for r in s.db.execute("""SELECT payload FROM cx_entries WHERE kind='task'
                AND day>=? ORDER BY day DESC""",(args.get('lo',''),))
                    if args.get('text','').casefold() in r[0].casefold()]
        if name=='shift':
            return shift(args['day'],args['n'])
        if name=='tasks':
            return [s.one('task',key) for key in args['ids']]
        if name=='blank':
            return dict(TASK,day=self.selected)
        return None

    @Slot(str,str)
    def write(self,key,value):
        self.pending[key] = value
        if not self.writer.isActive():
            self.writer.start()

    @Slot()
    def flush(self):
        try:
            if self.pending:
                with self.store.db:
                    for key,value in self.pending.items():
                        self.store.put('draft:'+key,value)
                self.pending.clear()
        except sqlite3.Error as e:
            self.message.emit('Не удалось сохранить текст. '+str(e))
            self.writer.start(1500)

    @Slot(str,'QVariantMap',result=bool)
    def act(self,name,args):
        try:
            self.flush()
            if self.pending:
                return False
            with self.store.db:
                update = self.dispatch(name,args)
                if name in ('toggle','mode','finish','choose','correct','rest','return','attach','free'):
                    self.persist()
            if update:
                self.refresh()
            self.refresh_clock()
            return True
        except (ValueError,TypeError,KeyError,OSError,sqlite3.Error) as e:
            self.message.emit(str(e))
            return False
        except Exception as e:
            traceback.print_exc()
            self.message.emit(str(e))
            return False

    def dispatch(self, name, a):
        s,f,now = self.store,self.focus,self.now()
        if name=='toggle':
            if self.rest:
                raise ValueError('Сначала завершите перерыв.')
            if f.running:
                f.pause()
            else:
                f.start(now,s.settings['minutes'])
        elif name=='choose':
            f.choose(a['id'])
        elif name=='mode':
            if f.state['start']:
                raise ValueError('Сначала завершите активное занятие.')
            tasks = f.state['tasks']
            f.reset(a['strict'])
            f.state['tasks'] = tasks
        elif name=='correct':
            f.correct(duration(a['value']))
        elif name=='finish':
            density = decimal(a['density'])
            f.pause()
            if f.elapsed:
                e = f.record(density,now)
                e['note'] = a.get('note','')
                s.save('log',e)
            f.reset(a.get('strict',f.state['strict']))
            if not a.get('switch'):
                f.choose('')
                f.state.update(subject='',grace=0)
            if a.get('switch') and not self.rest:
                f.start(now,s.settings['minutes'])
            return True
        elif name=='rest':
            if self.rest:
                raise ValueError('Уже идёт перерыв.')
            span = int(decimal(a.get('minutes',10),1,180)*60)
            f.pause()
            self.rest = dict(day=self.today,kind=a['kind'],start=int(now.timestamp()),note=a.get('note',''))
            if a['kind']=='meditation':
                self.rest.update(end=self.rest['start']+span,span=span)
        elif name=='return':
            self.end_rest(now)
            return True
        elif name=='select':
            self.selected=check_day(a['day'])
            return True
        elif name=='period':
            self.period=int(decimal(a['days'],1,90))
            return True
        elif name=='command':
            match = re.fullmatch(r'/(task|event|online|due)\s+(\d{4}-\d\d-\d\d)\s+(?:(\d\d:\d\d)\s+)?(.+)',a['text'].strip())
            if not match:
                raise ValueError('Например, /task 2026-12-29 17:00 Контрольная')
            kind,day,at,title = match.groups()
            s.task(dict(title=title,kind='task' if kind=='due' else kind,day=day,
                        at=at or '',due=day if kind=='due' else '',main=kind in ('task','due')))
            self.message.emit('Добавлено · '+day)
            return True
        elif name in ('task','free','attach'):
            t = s.one('task',a['id']) if name=='attach' else s.task(a)
            if name in ('free','attach'):
                if t['id'] not in f.state['tasks']:
                    f.state['tasks'].append(t['id'])
            if a.get('day') and t['moves']>=2 and t['moves']!=a.get('moves',0):
                self.message.emit('Повторный перенос. Проверьте объём задачи.')
            return True
        elif name=='carry':
            for key in a['ids']:
                s.task(dict(id=key,day=self.today))
            s.put('dismissed',self.today)
            return True
        elif name=='template':
            templates=s.get('templates',{})
            if a['save']:
                if not a['name'].strip():
                    raise ValueError('Введите название шаблона.')
                templates[a['name']]=[t['title'] for t in self._data['current']['items'] if t['kind']=='task']
                s.put('templates',templates)
            else:
                for title in templates[a['name']]:
                    s.task(dict(title=title,day=self.selected,main=False))
            return True
        elif name=='log':
            s.log(a)
            return True
        elif name=='undo':
            s.undo()
            return True
        elif name=='set':
            if not a['name'].strip():
                raise ValueError('Укажите упражнение.')
            for field in ('weight','reps','distance','minutes'):
                if a.get(field):
                    a[field]=decimal(a[field],0,100000)
            s.save('set',dict(a,id=uuid4().hex,day=self.selected))
            return True
        elif name=='deleteSet':
            s.db.execute("DELETE FROM cx_entries WHERE kind='set' AND id=?",(a['id'],))
            return True
        elif name=='rating':
            entry=s.get('days'+self.selected,{})
            for k in ('bedtime','wake'):
                check_time(a[k])
            for k in ('sleep','progress'):
                if str(a[k]) not in ('','1','2','3','4','5'):
                    raise ValueError('Оценки от 1 до 5.')
            s.put('days'+self.selected,{**entry,**a})
            return True
        elif name=='mark':
            s.set_status(a['id'],int(a['status']),bool(a['secured']))
            self.load_catalogue()
        elif name=='grade':
            s.save_check(uuid4().hex,a['id'],a['grade'],a['note'])
            s.put('draft:error'+a['id'],'')
            self.load_catalogue()
        elif name=='settings':
            cfg = s.settings.copy()
            for k,max_n in [('goal',10000),('minutes',1440),('travel',1440),('meditation',180)]:
                cfg[k]=int(decimal(a[k],0 if k=='travel' else 1,max_n))
            cfg['splash']=a['splash']
            cfg['places']={}
            for line in a['places'].splitlines():
                if line.strip():
                    key,_,value=line.rpartition('=')
                    if not key.strip():
                        raise ValueError('Ожидается место = минуты')
                    cfg['places'][key.strip()]=int(decimal(value,0,1440))
            s.put('settings',cfg)
            s.settings=cfg
            self.message.emit('Настройки сохранены')
            return True
        elif name=='backup':
            # SQLite backup must start outside a write transaction.
            with s.db:
                f.tick()
                self.persist()
            p = s.directory/'backups'/now.strftime('CORTEX-%Y%m%d-%H%M%S-%f.sqlite3')
            p.parent.mkdir(exist_ok=True)
            s.backup(p)
            self.message.emit('Снимок сохранён · '+p.name)
        elif name=='folder':
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(s.directory)))
        else:
            raise ValueError('Неизвестная команда.')
        return False
