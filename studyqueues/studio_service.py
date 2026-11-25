"""Desktop clocks survive navigation; browser animation never owns accounting."""
from datetime import timedelta
import json

from .session import Session
from .learning_store import encoded, stamp
from .studio_store import number, resize_segments, local_day


class StudioService:
    def __init__(self, store, clock=None, now=None):
        self.store=store
        self.args={}
        if clock is not None:self.args['clock']=clock
        if now is not None:self.args['now']=now
        self.clocks={}
        for row in store.db.execute('SELECT * FROM studio_clocks').fetchall():
            kind=row['kind'];meta=json.loads(row['meta'])
            table='sessions' if kind=='study' else 'studio_activity'
            saved=store.db.execute(f'SELECT payload FROM {table} WHERE id=? AND active=1',(row['id'],)).fetchone()
            if not saved:continue
            payload=json.loads(saved[0]);record=payload if kind=='study' else payload['record']
            self.clocks[kind]=(Session.restore(record,**self.args),meta)
        # An unfinished dev1 learning session remains available in the new interface.
        active=store.active()
        if active and 'study' not in self.clocks:
            record=json.loads(active['payload'])
            self.clocks['study']=(Session.restore(record,**self.args),dict(subject=active['subject_id'],label=store.db.execute('SELECT name FROM subjects WHERE id=?',(active['subject_id'],)).fetchone()[0],offset=-sum(b-a for a,b in store.excluded(active['id']))))
        self.checkpoint()

    def completed_tasks(self):
        return {row['id'] for row in self.store.db.execute('SELECT id,payload FROM studio_tasks') if json.loads(row['payload'])['done']}

    def elapsed(self, session, meta):
        return max(0,session.active_seconds+meta.get('offset',0))

    def timers(self):
        result={kind:None for kind in ('study','work','meditation')}
        for kind,(s,m) in self.clocks.items():
            elapsed=self.elapsed(s,m)
            result[kind]={key:m[key] for key in ('subject','task','label') if key in m}
            result[kind].update(id=s.id,elapsed=elapsed,since=0 if s.running else None,
                          limit=None if kind=='work' else s.planned_seconds,
                          expired=kind!='work' and elapsed>=s.planned_seconds)
        return result

    def _persist(self, kind, s, m, active=True):
        db=self.store.db
        if kind=='study':
            db.execute('INSERT INTO sessions VALUES (?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,active=excluded.active',
                       (s.id,m['subject'],encoded(s.to_dict()),int(active),''))
        else:
            event=dict(id=s.id,kind=kind,at=s.ended_at or s.started_at,startedAt=s.started_at,seconds=self.elapsed(s,m),label=m['label'],task=m.get('task'))
            if kind=='work':event['segments']=resize_segments(m.get('segments',[]),event['seconds'],m.get('task'),m['label'])
            db.execute('INSERT INTO studio_activity VALUES (?,?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,active=excluded.active',
                       (s.id,kind,encoded({'record':s.to_dict(),'event':event}),int(active)))
        if active:
            db.execute('INSERT INTO studio_clocks VALUES (?,?,?) ON CONFLICT(kind) DO UPDATE SET id=excluded.id,meta=excluded.meta',(kind,s.id,encoded(m)))
        else:
            db.execute('DELETE FROM studio_clocks WHERE kind=?',(kind,))
            if kind=='study' and m.get('offset'):
                db.execute('INSERT INTO studio_journal VALUES (?,?,0) ON CONFLICT(id) DO UPDATE SET patch=excluded.patch',
                           (s.id,encoded({'seconds':self.elapsed(s,m)})))

    def checkpoint(self):
        try:
            with self.store.db:
                for kind,(s,m) in self.clocks.items():self._persist(kind,s,m)
        except Exception:
            for s,m in self.clocks.values():s.running=False;s._merge=False
            raise

    def tick(self):
        changed=False
        ended=[]
        for kind,(s,m) in list(self.clocks.items()):
            running=s.running
            if s.tick():changed=True
            if kind!='work' and running and self.elapsed(s,m)>=s.planned_seconds:
                excess=self.elapsed(s,m)-s.planned_seconds
                if excess>0 and s.intervals:
                    part=s.intervals[-1];take=min(excess,part['seconds'])
                    part['seconds']-=take;s.active_seconds-=take
                    from datetime import datetime
                    end=datetime.fromisoformat(part['end'])
                    part['end']=(end-timedelta(seconds=take)).isoformat()
                    if part['seconds']<=1e-8:s.intervals.pop()
                s.running=False;s._merge=False;changed=True
                if kind=='meditation':ended.append(kind)
        for kind in ended:self.finish(kind, tick=False)
        if changed:self.checkpoint()
        return changed

    def select_task(self):
        pair=self.clocks.get('work')
        if not pair:return
        s,m=pair
        key=self.store.pref('selectedTask')
        row=self.store.db.execute('SELECT payload FROM studio_tasks WHERE id=?',(key,)).fetchone()
        task=json.loads(row[0]) if row else None
        if task and task['done']:task=None
        key=task['id'] if task else None
        label=task['title'] if task else 'Свободный режим'
        if m.get('task')!=key or m['label']!=label:
            s.tick()
            m['segments']=resize_segments(m.get('segments',[]),self.elapsed(s,m),m.get('task'),m['label'])
            m['task']=key;m['label']=label
            self.checkpoint()

    def command(self, name, data):
        kind=data.get('kind')
        if kind not in ('study','work','meditation'):raise ValueError('Неизвестный режим.')
        self.tick()
        pair=self.clocks.get(kind)
        result=None
        if name=='start':
            if kind!='meditation':
                other=self.clocks.get('work' if kind=='study' else 'study')
                if other and other[0].running:
                    if not data.get('switch'):raise ValueError('Сначала поставьте другой режим на паузу.')
                    other[0].pause()
            if pair:
                s,m=pair
                if kind!='work' and self.elapsed(s,m)>=s.planned_seconds:raise ValueError('Продлите или завершите занятие.')
                s.resume()
            else:
                attrs=data.get('attrs',{})
                minutes=100 if kind=='study' else self.store.pref('meditationMinutes',10) if kind=='meditation' else 0
                m={'label':'Медитация' if kind=='meditation' else 'Свободный режим','offset':0}
                if kind=='study':
                    subject=self.store.db.execute('SELECT id,name FROM subjects WHERE id=?',(attrs.get('subject'),)).fetchone()
                    if not subject:raise ValueError('Выберите дисциплину.')
                    m.update(subject=subject['id'],label=subject['name'])
                if kind=='work':m.update(task=None,segments=[],doneAtStart=list(self.completed_tasks()))
                s=Session('creative' if kind=='work' else 'university','studio:'+kind,minutes,**self.args)
                self.clocks[kind]=(s,m)
                if kind=='work':self.select_task()
        elif not pair:
            return None
        elif name=='pause':pair[0].pause()
        elif name=='finish':return self.finish(kind)
        elif name=='extend':
            minutes=data.get('minutes')
            if kind!='study' or minutes not in (15,20):raise ValueError('Можно добавить 15 или 20 минут.')
            pair[0].planned_seconds+=minutes*60;pair[0].resume()
        elif name=='correct':
            s,m=pair
            value=number(data['seconds'])
            if kind!='work' and value>s.planned_seconds:raise ValueError('Время превышает план.')
            previous=self.elapsed(s,m)
            if kind=='work':m['segments']=resize_segments(resize_segments(m.get('segments',[]),previous,m.get('task'),m['label']),value,m.get('task'),m['label'])
            m.setdefault('corrections',[]).append({'at':stamp(),'before':previous,'after':value})
            m['offset']=value-s.active_seconds
            if kind!='work' and value==s.planned_seconds:s.pause()
        else:raise ValueError('Неизвестное действие таймера.')
        self.checkpoint()
        return result

    def finish(self, kind, tick=True):
        if tick:self.tick()
        pair=self.clocks.get(kind)
        if not pair:return None
        s,m=pair
        # Keep the ended object on storage failure; retries cannot accrue more time.
        if not s.ended_at:s.finish()
        with self.store.db:
            self._persist(kind,s,m,False)
            if kind in ('study','work'):
                row=self.store.db.execute('SELECT patch FROM studio_journal WHERE id=?',(s.id,)).fetchone()
                patch=json.loads(row[0]) if row else {}
                patch.update(density=3,journalDate=local_day(s.started_at))
                if kind=='work':
                    patch['completedTasks']=len(self.completed_tasks()-set(m.get('doneAtStart',self.completed_tasks())))
                else:
                    patch['checks']=self.store.db.execute('SELECT COUNT(*) FROM checks WHERE session_id=?',(s.id,)).fetchone()[0]
                    marked={row['material_id'] for row in self.store.db.execute("SELECT * FROM events WHERE session_id=? AND kind='mastery'",(s.id,))
                            if json.loads(row['after_value'])[0]>json.loads(row['before_value'])[0]}
                    patch['markedMaterials']=len(marked)
                self.store.db.execute('INSERT INTO studio_journal VALUES (?,?,0) ON CONFLICT(id) DO UPDATE SET patch=excluded.patch',(s.id,encoded(patch)))
        del self.clocks[kind]
        return self.store.history(event_id=s.id)[0]

    def close(self):
        self.tick()
        for s,m in self.clocks.values():s.pause()
        self.checkpoint()
