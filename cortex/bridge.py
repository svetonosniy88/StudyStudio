from datetime import datetime
from contextlib import contextmanager
from copy import deepcopy
import json
import re
import sqlite3
import traceback
from uuid import uuid4

from PySide6.QtCore import QObject, Property, QTimer, Signal, Slot, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from cortex.data.learning_store import GRADES
from .clock import Focus, duration, decimal, workday
from .storage import backup_profile, check_day, check_time, shift, TASK, ROOT
from .study import PILOT, exercises, export_text
from .planning import DEPARTURE_BUFFER, fitting, timeline, LIMITS, template_row, minutes_for, travel_for
from . import annotations, series, warmup

CATALOGUE = ROOT.parent/'study-studio-data'/'learning.sqlite3'


def check_rating(value):
    if not re.fullmatch(r'(?:[1-4](?:[.,][0-9]+)?|5(?:[.,]0+)?)?', str(value)):
        raise ValueError('Оценки от 1 до 5.')


class Bridge(QObject):
    changed = Signal()
    pulse = Signal()
    libraryChanged = Signal()
    message = Signal(str)
    alert = Signal(str,bool)
    stepChanged = Signal(str)
    savingChanged = Signal()

    def __init__(self, store, now=datetime.now):
        super().__init__()
        self.store = store
        self.now = now
        self.today = self.selected = workday(now())
        self.period = 7
        self.focus = Focus(store.get('focus'))
        self.reset_workday()
        self.rest = store.get('rest')
        self.alarms = set(store.get('alarms',[]))
        self._data = {}
        self._clock = {}
        self._library = {}
        self.load_catalogue()
        self.refresh()
        self.refresh_clock()
        self.pending = {}
        self.write_failed = False
        self.closed = False
        self.last_saved = self.focus.elapsed
        self.writer = QTimer(self,interval=220,singleShot=True)
        self.writer.timeout.connect(self.flush)
        self.ticker = QTimer(self,interval=500)
        self.ticker.timeout.connect(self.tick)
        self.ticker.start()

    @Property('QVariantMap', notify=changed)
    def data(self):
        return self._data

    @Property(str,notify=savingChanged)
    def saving(self):
        return 'error' if self.write_failed else 'pending' if self.pending else 'saved'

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
        retries = {r[0][6:]:json.loads(r[1]) for r in db.execute("SELECT key,payload FROM cx_kv WHERE key LIKE 'retry:%'")}
        for row in items:
            row['pilot'] = row['id'] in PILOT
            row['retry'] = retries.get(row['id'], [])
        for s in subjects:
            rows = [r for r in items if r['sub']==s['id'] and r['topic_id']!='cx-review']
            current = self.store.get('round:'+s['id'])
            s['unfinished'] = len(current['cards'])-len(current['answers']) if current else 0
            s['hasReport'] = bool(self.store.get('report:'+s['id']))
            s.update(total=len(rows), learned=sum(r['status']==2 for r in rows),
                     inProgress=sum(r['status']==1 for r in rows),
                     errors=sum(len(r['retry']) if r['kind']=='practice' else r['last'] in GRADES[1:] for r in rows))
        self._library = dict(subjects=subjects,items=items,topics=topics,
                             canImport=not items and CATALOGUE.is_file())
        self.libraryChanged.emit()

    def refresh(self):
        self._data = self.store.plan(self.today,self.selected,self.period)
        self._data['path'] = str(self.store.directory)
        self._data['period'] = self.period
        self._data['reserve'] = DEPARTURE_BUFFER
        linked = []
        for key in self.focus.state['tasks']:
            task = self.store.one('task',key,missing_ok=True)
            if task is not None:
                linked.append(task)
        self.focus.state['tasks'] = [row['id'] for row in linked]
        self._data['linked'] = linked
        self.changed.emit()

    def reset_workday(self):
        state = self.focus.state
        if state.get('workDay') != self.today:
            state.update(workDay=self.today, worked=0)
            state.pop('remindAt', None)

    def refresh_clock(self):
        f = self.focus
        now = self.now()
        stamp = int(now.timestamp())
        state = f.state
        rest = self.rest or {}
        left = max(0,rest.get('end',0)-stamp)
        value = dict(strict=state['strict'],seconds=f.elapsed,limit=state['limit'] or self.store.settings['minutes']*60,
                     active=bool(state['start']),running=f.running,subject=state['subject'],tasks=list(state['tasks']),
                     rest=rest.get('kind',''),left=left,span=rest.get('span',0),day=state.get('day',self.today),
                     epoch=stamp,wall=now.strftime('%H:%M:%S'))
        value['warmup'] = warmup.view(rest['routine'],stamp) if 'routine' in rest else {}
        interval = self.store.settings['warmupMinutes']*60
        worked = state['worked']
        value['suggest'] = bool(interval and f.running and not rest and worked >= state.get('remindAt',interval))
        value['worked'] = worked
        if value!=self._clock:
            self._clock=value
            self.pulse.emit()

    def persist(self):
        self.store.put('focus',self.focus.state)
        self.store.put('rest',self.rest)

    @contextmanager
    def session_transaction(self):
        # A failed COMMIT must not leave the UI one action ahead of the database.
        f = self.focus
        previous = (deepcopy(f.state),f.running,f.last,f.selected,deepcopy(self.rest),
                    self.store.settings,self.today,self.selected,self.period,self.alarms.copy())
        try:
            with self.store.db:
                yield
        except Exception:
            (f.state,f.running,f.last,f.selected,self.rest,self.store.settings,
             self.today,self.selected,self.period,self.alarms) = previous
            raise

    @Slot(result=bool)
    def close(self):
        if self.closed:
            return True
        self.flush()
        if self.pending:
            return False
        try:
            with self.session_transaction():
                self.focus.pause()
                self.sync_warmup(self.now(), 'pause')
                self.persist()
        except (sqlite3.Error,OSError,ValueError) as exc:
            self.message.emit('Не удалось закрыть профиль. '+str(exc))
            return False
        self.ticker.stop()
        self.writer.stop()
        self.closed = True
        return True

    def sync_warmup(self, now, command=None, expected=None):
        if not self.rest or 'routine' not in self.rest:
            return ''
        state = self.rest['routine']
        stamp = int(now.timestamp())
        old = state['index'], state['since']
        end = warmup.advance(state, stamp)
        if end is not None:
            self.end_rest(datetime.fromtimestamp(end), complete=True)
            return 'Разминка завершена'
        if command and (expected is None or expected == state['index']):
            if warmup.control(state, command, stamp):
                self.end_rest(now, complete=True)
                return 'Разминка завершена'
        if old != (state['index'], state['since']):
            if not state['remaining']:
                return 'Время вышло · продолжите разминку вручную'
            return 'Разминка · ' + state['steps'][state['index']]['title'][:48]
        return ''

    def end_rest(self, now, complete=False):
        r = self.rest
        if not r:
            return
        end = min(now.timestamp(), r.get('end',now.timestamp()))
        seconds, note = max(0,int(end-r['start'])), r['note']
        if 'routine' in r:
            state = r['routine']
            seconds = state['elapsed'] + warmup.elapsed(state,int(end))
            status = 'Завершена' if complete else 'Прервана'
            note = f"{status} · шаг {state['index']+1} из {len(state['steps'])}"
        self.store.save('log',dict(id=uuid4().hex,day=r['day'],kind=r['kind'],note=note,
                                  start=datetime.fromtimestamp(r['start']).isoformat(),
                                  at=datetime.fromtimestamp(end).isoformat(), seconds=seconds))
        self.rest=None

    @Slot()
    def tick(self):
        try:
            with self.session_transaction():
                dirty, refresh, transition, notices = self._tick()
            if dirty:
                self.last_saved = self.focus.elapsed
            if refresh:
                self.refresh()
            self.refresh_clock()
            if transition and self.rest:
                self.stepChanged.emit(transition)
            for text,home in notices:
                self.alert.emit(text,home)
        except (sqlite3.Error,OSError,ValueError) as e:
            # Rollback restores the last tick. Credit elapsed time in RAM before pausing.
            self.focus.pause()
            self.refresh_clock()
            self.message.emit('Ошибка записи. Таймер на паузе. '+str(e))

    def _tick(self):
        now = self.now()
        stamp = int(now.timestamp())
        day = workday(now)
        f = self.focus
        dirty = f.tick() and (abs(f.elapsed-self.last_saved)>=5 or not f.running)
        refresh = False
        if day!=self.today:
            if self.today==self.selected:
                self.selected=day
            self.today=day
            self.reset_workday()
            refresh=dirty=True
        notices = []
        transition = self.sync_warmup(now)
        if transition:
            dirty=True
            refresh = refresh or not self.rest
            if not self.rest:
                notices.append((transition,False))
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
            self.persist()
        return dirty, refresh, transition, notices

    @Slot(str,'QVariantMap',result='QVariant')
    def query(self, name, args):
        s = self.store
        if name=='metrics':
            day = check_day(args['day'])
            key = 'metrics:'+day
            return self.pending.get(key) or s.get('draft:'+key) or s.get('days'+day,{})
        if name in ('round','report'):
            return s.get(name+':'+args['subject'])
        if name=='warmup':
            try:
                steps = warmup.parse(args.get('text',warmup.DEFAULT))
                return dict(steps=steps, total=sum(step['seconds'] for step in steps),
                            defaultText=warmup.DEFAULT, auto=s.get('warmupAuto',True))
            except ValueError as error:
                return dict(error=str(error), steps=[], total=0)
        if name=='definition':
            return annotations.TERMS.get(args['term'], ('', ''))[1]
        if name=='outline':
            return annotations.headings(args['html'])
        if name=='marks':
            return s.get('marks:'+args['id'], [])
        if name=='render':
            if not hasattr(self,'reader'):
                from .reader import Reader
                self.reader=Reader()
            html = self.reader.render(args['text'])
            return annotations.annotate(html) if args.get('terms') else html
        if name=='read':
            key = args['id']
            return self.pending[key] if key in self.pending else s.get('draft:'+key,None)
        if name=='exercise':
            tasks = exercises(s.material(args['id'])['main'])
            index = args['exercise']
            return tasks[index] if 0 <= index < len(tasks) else ''
        if name=='exerciseCount':
            return len(exercises(s.material(args['id'])['main']))
        if name=='ticket':
            m = s.material(args['id'])
            m['challenge'] = s.get('challenge:'+m['id'], list(PILOT.get(m['id'], ())))
            m['parents'] = self.store.parents(m)
            m['exercises'] = len(exercises(m['main'])) if m['kind']=='practice' else 0
            m['checks'] = [dict(r) for r in s.db.execute("""SELECT grade,at,note,flag.key IS NOT NULL AS confident
                FROM checks LEFT JOIN cx_kv flag ON flag.key='confident:'||checks.id
                WHERE material_id=? ORDER BY at DESC""",(m['id'],))]
            links = [r[0] for r in s.db.execute("""SELECT practice_id FROM dependencies WHERE theory_id=?
                      UNION SELECT theory_id FROM dependencies WHERE practice_id=?""",(m['id'],m['id']))]
            m['links'] = list(dict.fromkeys(links + m['parents']))
            return m
        if name=='search':
            return s.search_tasks(args.get('text',''),args.get('lo',''),max(0,int(args.get('offset',0))),
                                  61 if args.get('lookahead') else 60)
        if name=='nextDay':
            try:
                return check_day(shift(check_day(args['day']),1))
            except ValueError:
                return ''
        if name=='shift':
            return shift(args['day'],args['n'])
        if name=='tasks':
            return [s.one('task',key) for key in args['ids']]
        if name=='blank':
            return dict(TASK,day=self.selected)
        if name=='fitting':
            return fitting(self._data['home'], int(args['available']), s.settings)
        if name=='timeline':
            return timeline(self._data['current']['items'], int(args['minute']), s.settings)
        if name=='estimate':
            item = dict(TASK, **args)
            return dict(length=minutes_for(item, s.settings), travel=travel_for(item, s.settings))
        if name=='forecast':
            try:
                return s.preview(args)
            except (ValueError, TypeError):
                return None
        if name=='templatePreview':
            return s.template_preview(self.selected, args['rows'])
        return None

    @Slot(str,str)
    def write(self,key,value):
        was_empty = not self.pending
        self.pending[key] = value
        if was_empty:
            self.savingChanged.emit()
        if not self.writer.isActive():
            self.writer.start()

    @Slot(str,'QVariantMap')
    def metrics(self,day,values):
        self.write('metrics:'+check_day(day),{k:str(values.get(k,'')) for k in ('bedtime','wake','sleep','progress')})

    def save_metrics(self, day, values):
        record = self.store.get('days'+day,{})
        invalid = False
        for key,value in values.items():
            try:
                if key in ('bedtime','wake'):
                    check_time(value)
                else:
                    check_rating(value)
            except ValueError:
                invalid = True
            else:
                record[key] = value
        self.store.put('days'+day,record)
        self.store.put('draft:metrics:'+day,values if invalid else None)

    @Slot()
    def flush(self):
        try:
            if self.pending:
                with self.store.db:
                    for key,value in self.pending.items():
                        if key.startswith('metrics:'):
                            self.save_metrics(key[8:],value)
                        else:
                            self.store.put('draft:'+key,value)
                self.pending.clear()
                self.write_failed = False
                self.savingChanged.emit()
        except sqlite3.Error as e:
            self.write_failed = True
            self.savingChanged.emit()
            self.message.emit('Не удалось сохранить текст. '+str(e))
            self.writer.start(1500)

    @Slot(str,'QVariantMap',result=bool)
    def act(self,name,args):
        try:
            self.flush()
            if self.pending:
                return False
            with self.session_transaction():
                update = self.dispatch(name,args)
                persist = name in ('toggle','mode','finish','choose','correct','rest','return','attach','free','warmup','reminder','settings','backup')
                if persist:
                    self.persist()
            if persist:
                self.last_saved = self.focus.elapsed
            if name in ('importCatalogue','editMaterial','mark','startRound','gradeExercise','grade'):
                self.load_catalogue()
            if name=='backup':
                p = self.store.directory/'backups'/self.now().strftime('CORTEX-%Y%m%d-%H%M%S-%f.sqlite3')
                backup_profile(self.store,p)
                self.message.emit('Снимок проверен · '+p.name)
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
        elif name=='reminder':
            if not f.running or self.rest:
                raise ValueError('Работа уже на паузе.')
            f.tick()
            if a['action']=='accept':
                f.pause()
            elif a['action']=='later':
                f.state['remindAt'] = f.state['worked'] + 300
            elif a['action']=='skip':
                f.state['worked'] = 0
                f.state.pop('remindAt',None)
            else:
                raise ValueError('Неизвестная команда напоминания.')
        elif name=='rest':
            if self.rest:
                raise ValueError('Уже идёт перерыв.')
            span = int(decimal(a.get('minutes',10),1,180)*60)
            if a['kind']=='exercise':
                steps = warmup.parse(s.get('draft:exercises',warmup.DEFAULT))
                auto = a.get('auto',s.get('warmupAuto',True))
                s.put('warmupAuto',auto)
            f.pause()
            self.rest = dict(day=self.today,kind=a['kind'],start=int(now.timestamp()),note=a.get('note',''))
            if a['kind']=='meditation':
                self.rest.update(end=self.rest['start']+span,span=span)
            elif a['kind']=='exercise':
                self.rest['routine'] = warmup.begin(steps,auto,self.rest['start'])
                f.state['worked'] = 0
                f.state.pop('remindAt',None)
        elif name=='warmup':
            self.sync_warmup(now,a['command'],a['index'])
            return not self.rest
        elif name=='return':
            self.sync_warmup(now)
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
        elif name in ('bookmark','removeBookmark'):
            annotations.bookmark(s, a, name=='removeBookmark')
        elif name in ('task','free','attach'):
            if name=='task' and a.get('newBookmark'):
                anchor = a['anchor']
                anchor['id'] = annotations.bookmark(s, anchor)
            t = s.one('task',a['id']) if name=='attach' else s.task(a)
            if name in ('free','attach'):
                if t['id'] not in f.state['tasks']:
                    f.state['tasks'].append(t['id'])
            if a.get('day') and t['moves']>=2 and t['moves']!=a.get('moves',0):
                self.message.emit('Повторный перенос. Проверьте объём задачи.')
            return True
        elif name=='sweep':
            if a['status'] not in ('plan', 'done'):
                raise ValueError('Недопустимый статус.')
            for key in dict.fromkeys(a['ids']):
                item = s.one('task', key)
                if item['status'] in ('plan','done') and item['status'] != a['status']:
                    s.task(dict(id=key, status=a['status']))
            return True
        elif name=='deleteTask':
            s.delete_task(a['id'])
            return True
        elif name=='carry':
            for key in a['ids']:
                s.task(dict(id=key,day=self.today))
            s.put('dismissed',self.today)
            return True
        elif name=='template':
            if a['save']:
                rows = a.get('rows')
                if rows is None:
                    rows = [template_row(t) for t in self._data['current']['items']
                            if t['kind']=='task' and t['status'] in ('plan','done')]
                s.save_template(a['name'], rows)
                self.message.emit('Шаблон сохранён')
            else:
                count = s.apply_template(self.selected, a['name'])
                self.message.emit(f'Добавлено задач · {count}' if count else 'Все пункты уже есть в плане')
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
                check_rating(a[k])
            s.put('days'+self.selected,{**entry,**a})
            s.put('draft:metrics:'+self.selected,None)
            return True
        elif name=='importCatalogue':
            s.import_catalogue(CATALOGUE)
            self.message.emit('Учебные материалы загружены')
        elif name=='copyMaterial':
            ticket = s.material(a['id'])
            ticket['challenge'] = s.get('challenge:'+a['id'], PILOT.get(a['id']))
            subject = next(row['name'] for row in self._library['subjects'] if row['id']==ticket['subject_id'])
            value = export_text(ticket, subject, a.get('exercise'), a.get('challenge', False))
            QGuiApplication.clipboard().setText(value)
            self.message.emit('Условие скопировано' if 'exercise' in a or a.get('challenge') else 'Билет скопирован')
        elif name=='editMaterial':
            s.edit_material(a)
            self.message.emit('Материал сохранён')
        elif name=='mark':
            s.set_status(a['id'],int(a['status']),bool(a['secured']))
        elif name=='startRound':
            series.begin(s,a['subject'],a['mode'],a['cards'],a.get('replace'))
        elif name in ('grade','gradeExercise'):
            series.record(s,a,name=='gradeExercise')
        elif name=='settings':
            cfg = s.settings.copy()
            if 'warmupMinutes' in a:
                interval = decimal(a['warmupMinutes'],0,1440)
                if not interval.is_integer():
                    raise ValueError('Для интервала разминки укажите целое число минут.')
                cfg['warmupMinutes'] = int(interval)
            for key in LIMITS:
                if key in a:
                    cfg[key] = int(decimal(a[key],1,1440 if key=='dayMinutes' else 999))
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
            if cfg['warmupMinutes']!=s.settings['warmupMinutes']:
                f.state['worked'] = 0
                f.state.pop('remindAt',None)
            s.put('settings',cfg)
            s.settings=cfg
            self.message.emit('Настройки сохранены')
            return True
        elif name=='backup':
            f.tick()
        elif name=='folder':
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(s.directory)))
        else:
            raise ValueError('Неизвестная команда.')
        return False
