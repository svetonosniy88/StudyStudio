"""Persistent domains for the new desktop interface, sharing the learning database."""
from datetime import datetime
import json
import math
import re

from .learning_store import LearningStore, GRADES, encoded, stamp
from . import accounting

DOMAINS = {'tasks': 'studio_tasks', 'workouts': 'studio_workouts', 'advice': 'studio_advice'}
PREFS = ('openTopics', 'readerTabs', 'positions', 'recommendations', 'trainer', 'singleCheck', 'selectedTask',
         'workoutId', 'meditationMinutes', 'analytics', 'formDrafts', 'route', 'dialogDraft', 'diaryDrafts')


def ident(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', value):
        raise ValueError('Некорректный идентификатор записи.')
    return value


def text(value, limit=20000, empty=True):
    if not isinstance(value, str) or len(value) > limit or (not empty and not value.strip()):
        raise ValueError('Проверьте текст записи.')
    return value


def number(value, maximum=31536000):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= maximum:
        raise ValueError('Некорректное числовое значение.')
    return value


def date(value):
    result = datetime.fromisoformat(text(value, 100).replace('Z', '+00:00'))
    if result.tzinfo is None:
        raise ValueError('В дате отсутствует часовой пояс.')
    return value


def diary_date(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError('Некорректная дата журнала.')
    datetime.strptime(value, '%Y-%m-%d')
    return value


def local_day(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone().date().isoformat()


def work_coefficient(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 1 <= value <= 5:
        raise ValueError('Введите плотность от 1 до 5.')
    factors = (.5, .8, 1, 1.4, 2)
    lower = int(value)-1
    return factors[lower] if lower == 4 else factors[lower]+(value-int(value))*(factors[lower+1]-factors[lower])


def validate_diary(journal):
    if not isinstance(journal, dict) or set(journal)-{'days', 'weeks', 'template'}:
        raise ValueError('Некорректные данные журнала.')
    def items(rows):
        if not isinstance(rows, list) or len(rows)>10000:
            raise ValueError('Слишком много задач дня.')
        seen=set()
        for row in rows:
            key=ident(row['id'])
            if key in seen:raise ValueError('Повтор задачи дня.')
            seen.add(key)
            if row.get('kind')!='separator':
                if row.get('kind') not in (None, 'task') or type(row['done']) is not bool:
                    raise ValueError('Некорректная задача дня.')
                text(row['title'],500,False)
            if 'templateId' in row:ident(row['templateId'])
    for kind in ('days','weeks'):
        records=journal.get(kind)
        if not isinstance(records,dict) or len(records)>50000:raise ValueError('Некорректные записи журнала.')
        for day,entry in records.items():
            diary_date(day)
            if not isinstance(entry,dict):raise ValueError('Некорректная запись дня.')
            text(entry['text'],1_000_000)
            if kind=='weeks':
                if datetime.fromisoformat(day).weekday()!=0:raise ValueError('Неделя должна начинаться с понедельника.')
                continue
            for field in ('sleep','progress'):
                rating=entry[field]
                if rating!='' and (isinstance(rating,bool) or str(rating) not in ('1','2','3','4','5')):
                    raise ValueError('Оценка должна быть целым числом от 1 до 5.')
            for field in ('bedtime','wake'):
                if not isinstance(entry[field],str) or (entry[field] and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',entry[field])):
                    raise ValueError('Некорректное время сна.')
            items(entry['tasks'])
    items(journal.get('template',[]))


def validate_rows(domain, rows):
    if not isinstance(rows, list) or len(rows) > 10000:
        raise ValueError('Слишком много записей.')
    seen = set()
    for row in rows:
        key = ident(row['id'])
        if key in seen:
            raise ValueError('Повторяющийся идентификатор.')
        seen.add(key)
        text(row['title'], 500, False)
        if domain == 'tasks':
            if type(row['done']) is not bool:
                raise ValueError('Некорректная отметка задачи.')
        elif domain == 'advice':
            text(row['category'], 100, False)
            text(row['text'], 100000, False)
        else:
            date(row['at'])
            exercises = row['exercises']
            if not isinstance(exercises, list) or len(exercises) > 500:
                raise ValueError('Слишком много упражнений.')
            exercise_ids = set()
            for exercise in exercises:
                key = ident(exercise['id'])
                if key in exercise_ids:
                    raise ValueError('Повтор упражнения.')
                exercise_ids.add(key)
                text(exercise['title'], 500, False)
                kind = exercise.get('kind', 'strength')
                if kind not in ('strength', 'cardio', 'custom'):
                    raise ValueError('Неизвестный тип упражнения.')
                if not isinstance(exercise['sets'], list) or len(exercise['sets']) > 1000:
                    raise ValueError('Слишком много подходов.')
                for entry in exercise['sets']:
                    text(entry.get('note', ''), 20000)
                    fields = ('weight', 'reps') if kind == 'strength' else ('distance', 'minutes')
                    if kind == 'custom':
                        for field in ('value', 'unit'):
                            text(str(entry.get(field, '')), 500)
                    else:
                        for field in fields:
                            if entry.get(field, '') != '':
                                number(entry[field])


class StudioStore(LearningStore):
    def __init__(self, directory):
        super().__init__(directory)
        version = self.db.execute('PRAGMA user_version').fetchone()[0]
        if version < 2:
            self.backup(self.directory / 'before-studio-v2.sqlite3')
            self.db.executescript('''
                BEGIN IMMEDIATE;
                CREATE TABLE studio_tasks(id TEXT PRIMARY KEY, position INTEGER NOT NULL, payload TEXT NOT NULL);
                CREATE TABLE studio_workouts(id TEXT PRIMARY KEY, position INTEGER NOT NULL, payload TEXT NOT NULL);
                CREATE TABLE studio_advice(id TEXT PRIMARY KEY, position INTEGER NOT NULL, payload TEXT NOT NULL);
                CREATE TABLE studio_ui(key TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE studio_activity(id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL, active INTEGER NOT NULL);
                CREATE TABLE studio_clocks(kind TEXT PRIMARY KEY, id TEXT NOT NULL, meta TEXT NOT NULL);
                CREATE TABLE studio_journal(id TEXT PRIMARY KEY, patch TEXT NOT NULL, hidden INTEGER NOT NULL DEFAULT 0);
                INSERT INTO studio_ui VALUES ('revision','0');
                PRAGMA user_version=2;
                COMMIT;
            ''')
        if version < 3:
            self.backup(self.directory / 'before-studio-v3.sqlite3')
            self.db.executescript('''
                BEGIN IMMEDIATE;
                CREATE TABLE studio_diary_days(day TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE studio_diary_weeks(day TEXT PRIMARY KEY, payload TEXT NOT NULL);
                PRAGMA user_version=3;
                COMMIT;
            ''')

    def pref(self, key, default=None):
        row = self.db.execute('SELECT payload FROM studio_ui WHERE key=?', (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put_pref(self, key, value):
        self.db.execute('INSERT INTO studio_ui VALUES (?,?) ON CONFLICT(key) DO UPDATE SET payload=excluded.payload', (key, encoded(value)))

    def catalogue(self):
        dependencies = {}
        # The editor and importer write the preferred Reader link first.
        for row in self.db.execute('SELECT practice_id,theory_id FROM dependencies ORDER BY rowid'):
            dependencies.setdefault(row['practice_id'], []).append(row['theory_id'])
        return dict(subjects=[dict(r, title=r['name']) for r in self.db.execute('SELECT * FROM subjects ORDER BY rowid')],
                    topics=[dict(r) for r in self.db.execute('SELECT * FROM topics ORDER BY position,rowid')],
                    materials=[dict(r, requires=dependencies.get(r['id'], []))
                               for r in self.db.execute('SELECT * FROM materials ORDER BY number,rowid')])

    def history(self, include_hidden=False, event_id=None):
        events = []
        if event_id is None:
            corrections = {}
            for row in self.db.execute('SELECT session_id,ranges FROM corrections WHERE undone=0'):
                corrections.setdefault(row['session_id'], []).extend(json.loads(row['ranges']))
        else:
            corrections = {event_id: self.excluded(event_id)}
        suffix, args = (' AND id=?', (event_id,)) if event_id is not None else ('', ())
        study_suffix = suffix.replace('id=?', 's.id=?')
        for row in self.db.execute(
            'SELECT s.*,subjects.name AS subject_name FROM sessions s JOIN subjects ON subjects.id=s.subject_id WHERE s.active=0'
            + study_suffix, args
        ):
            record = json.loads(row['payload'])
            events.append(dict(id=row['id'], kind='study', subject=row['subject_id'],
                               label=row['subject_name'],
                               startedAt=record['started_at'],
                               at=record.get('ended_at') or record['started_at'],
                               seconds=max(0, record['active_seconds']-accounting.duration(corrections.get(row['id'], []))),
                               note=row['note']))
        for row in self.db.execute('SELECT payload FROM studio_activity WHERE active=0'+suffix, args):
            payload=json.loads(row[0])
            event=payload['event']
            event.setdefault('startedAt',payload.get('record',{}).get('started_at',event['at']))
            events.append(event)
        overrides = {r['id']: r for r in self.db.execute('SELECT * FROM studio_journal'+(' WHERE id=?' if args else ''), args)}
        result = []
        for event in events:
            override = overrides.get(event['id'])
            if override:
                if override['hidden'] and not include_hidden:
                    continue
                event = {**event, **json.loads(override['patch'])}
            if event['kind'] in ('study','work','manual'):
                event.setdefault('journalDate',local_day(event.get('startedAt') or event['at']))
                event.setdefault('density',3)
                event['workScore']=event['seconds']/60*work_coefficient(event['density'])
            result.append(event)
        return sorted(result, key=lambda e: datetime.fromisoformat(e['at'].replace('Z','+00:00')), reverse=True)

    def state(self):
        result = {name: [json.loads(r[0]) for r in self.db.execute(f'SELECT payload FROM {table} ORDER BY position')]
                  for name, table in DOMAINS.items()}
        result.update({key: self.pref(key, {} if key in ('openTopics','readerTabs','positions','recommendations','formDrafts') else None) for key in PREFS})
        result['analytics'] = result['analytics'] or {'kind':'all', 'days':7}
        result['meditationMinutes'] = result['meditationMinutes'] or 10
        result['marks'] = {r['id']: {'level':r['status'], 'secured':bool(r['secured'])} for r in self.db.execute('SELECT id,status,secured FROM materials')}
        result['attempts'] = [dict(id=r['id'], material=r['material_id'], grade=GRADES.index(r['grade']), note=r['note'], at=r['at'])
                              for r in self.db.execute('SELECT * FROM checks ORDER BY at DESC,rowid DESC')]
        result['sessions'] = self.history()
        result['timers'] = {'study':None, 'work':None, 'meditation':None}
        result['journal']={kind:{r['day']:json.loads(r['payload']) for r in self.db.execute(f'SELECT * FROM studio_diary_{kind}')}
                           for kind in ('days','weeks')}
        result['journal']['template']=self.pref('diaryTemplate',[])
        return result

    def save_changes(self, changes, known_sessions=None):
        """Write only changed domains; UI state cannot overwrite timer records."""
        if not isinstance(changes, dict) or set(changes)-set(DOMAINS)-set(PREFS)-{'marks','attempts','sessions','journal'}:
            raise ValueError('Неизвестный раздел данных.')
        for domain in DOMAINS:
            if domain in changes:
                validate_rows(domain, changes[domain])
        if 'journal' in changes:validate_diary(changes['journal'])
        if 'meditationMinutes' in changes and changes['meditationMinutes'] not in (1,5,10,15,20,30):
            raise ValueError('Неизвестная длительность медитации.')
        if 'analytics' in changes:
            analytics = changes['analytics']
            if analytics['days'] not in (7,30,90) or analytics['kind'] not in ('all','study','work','meditation','workout'):
                raise ValueError('Неизвестный фильтр истории.')
        for key in ('selectedTask','workoutId'):
            if changes.get(key) is not None:
                ident(changes[key])
        for key in ('openTopics','readerTabs','positions','recommendations','formDrafts','diaryDrafts'):
            if key in changes and not isinstance(changes[key],dict):
                raise ValueError('Некорректное состояние интерфейса.')
        if changes.get('route') is not None:
            text(changes['route'],2000)
        for key in ('trainer', 'singleCheck'):
            trainer=changes.get(key)
            if trainer is None:
                continue
            if not isinstance(trainer,dict) or not isinstance(trainer.get('ids'),list):
                raise ValueError('Некорректный набор проверок.')
            for material_id in trainer['ids']:
                if self.material(material_id)['kind']!='theory':raise ValueError('Проверка требует теоретический билет.')
            if type(trainer.get('index')) is not int or not 0<=trainer['index']<=len(trainer['ids']):
                raise ValueError('Некорректная позиция проверки.')
        marks = changes.get('marks', {})
        for key, value in marks.items():
            self.material(key)
            if type(value['level']) is not int or value['level'] not in (0,1,2) or type(value['secured']) is not bool:
                raise ValueError('Некорректный статус.')
        attempts = changes.get('attempts', [])
        for attempt in attempts:
            ident(attempt['id']); date(attempt['at']); text(attempt['note'])
            if self.material(attempt['material'])['kind'] != 'theory' or type(attempt['grade']) is not int or attempt['grade'] not in range(4):
                raise ValueError('Некорректная проверка.')
            old = self.db.execute('SELECT * FROM checks WHERE id=?', (attempt['id'],)).fetchone()
            if old and (old['material_id'],old['grade'],old['note'],old['at']) != (attempt['material'],GRADES[attempt['grade']],attempt['note'],attempt['at']):
                raise ValueError('Уже сохранённая проверка не может быть перезаписана.')
        if 'sessions' in changes:
            if known_sessions is not None:
                if not isinstance(known_sessions,list):raise ValueError('Некорректная версия истории.')
                known_sessions={ident(key) for key in known_sessions}
            history = {e['id']:e for e in self.history(True)}
            if not isinstance(changes['sessions'],list):raise ValueError('Некорректная история.')
            ids = set()
            manual=[]
            for event in changes['sessions']:
                key = ident(event['id'])
                if key in ids:
                    raise ValueError('Неизвестное занятие.')
                ids.add(key)
                number(event['seconds']); date(event['at']); text(event.get('note',''))
                if key not in history:
                    if event['kind']!='manual' or event['seconds']<=0 or self.db.execute('SELECT 1 FROM sessions WHERE id=? UNION ALL SELECT 1 FROM studio_activity WHERE id=?',(key,key)).fetchone():
                        raise ValueError('Неизвестное занятие.')
                    manual.append(event)
                elif event['kind'] != history[key]['kind']:
                    raise ValueError('Нельзя менять режим завершённого занятия.')
                if 'label' in event:text(event['label'],500,False)
                if 'journalDate' in event:diary_date(event['journalDate'])
                if 'density' in event:work_coefficient(event['density'])
        # Validate before entering transaction; no nested store context managers here.
        with self.db:
            for domain, table in DOMAINS.items():
                if domain not in changes:
                    continue
                rows = changes[domain]
                keep = {r['id'] for r in rows}
                for old in self.db.execute(f'SELECT id FROM {table}').fetchall():
                    if old[0] not in keep:
                        self.db.execute(f'DELETE FROM {table} WHERE id=?', (old[0],))
                self.db.executemany(f'INSERT INTO {table} VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET position=excluded.position,payload=excluded.payload WHERE position<>excluded.position OR payload<>excluded.payload',
                                    [(r['id'],i,encoded(r)) for i,r in enumerate(rows)])
            for key in PREFS:
                if key in changes:
                    self.put_pref(key, changes[key])
            if 'journal' in changes:
                journal=changes['journal']
                for kind in ('days','weeks'):
                    rows=journal[kind]
                    table='studio_diary_'+kind
                    for old in self.db.execute(f'SELECT day FROM {table}').fetchall():
                        if old[0] not in rows:self.db.execute(f'DELETE FROM {table} WHERE day=?',(old[0],))
                    self.db.executemany(f'INSERT INTO {table} VALUES (?,?) ON CONFLICT(day) DO UPDATE SET payload=excluded.payload WHERE payload<>excluded.payload',
                                        [(day,encoded(entry)) for day,entry in rows.items()])
                self.put_pref('diaryTemplate',journal.get('template',[]))
            active = self.active() if marks or attempts else None
            for key, value in marks.items():
                material = self.material(key)
                before = [material['status'], bool(material['secured'])]
                after = [value['level'], value['secured']]
                if before != after:
                    session_id = active['id'] if active and active['subject_id'] == material['subject_id'] else None
                    self.db.execute('UPDATE materials SET status=?,secured=? WHERE id=?', (*after,key))
                    self.db.execute('INSERT INTO events(material_id,session_id,kind,before_value,after_value,at) VALUES (?,?,?,?,?,?)',
                                    (key,session_id,'mastery',encoded(before),encoded(after),stamp()))
            for a in attempts:
                material = self.material(a['material'])
                session_id = active['id'] if active and active['subject_id'] == material['subject_id'] else None
                self.db.execute('INSERT OR IGNORE INTO checks VALUES (?,?,?,?,?,?)',
                                (a['id'],a['material'],session_id,GRADES[a['grade']],a['note'],a['at']))
            if 'sessions' in changes:
                for event in manual:
                    saved={k:event[k] for k in ('id','kind','at','seconds','label','journalDate','density','note') if k in event}
                    saved.setdefault('label','Продуктивная деятельность')
                    self.db.execute('INSERT INTO studio_activity VALUES (?,?,?,0)',(event['id'],'manual',encoded({'event':saved})))
                visible = {e['id']:e for e in changes['sessions']}
                for key, original in history.items():
                    event = visible.get(key)
                    # A clock may finish while the browser's save is in flight.
                    if event is None and known_sessions is not None and key not in known_sessions:
                        continue
                    fields=('at','seconds','note','label')+ (('density','journalDate') if original['kind'] in ('study','work','manual') else ())
                    patch = {} if event is None else {k:event[k] for k in fields if k in event}
                    if event:
                        patch.update({k:original[k] for k in ('completedTasks','markedMaterials','checks') if k in original})
                    if event and 'segments' in original:
                        patch['segments'] = resize_segments(original['segments'], event['seconds'])
                    self.db.execute('INSERT INTO studio_journal VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET patch=CASE WHEN excluded.hidden=1 THEN studio_journal.patch ELSE excluded.patch END,hidden=excluded.hidden',
                                    (key,encoded(patch),int(event is None)))
            self.put_pref('revision', self.pref('revision',0)+1)
        return self.pref('revision')


def resize_segments(segments, seconds, task=None, label='Коррекция времени'):
    result=[]
    remaining=seconds
    for part in segments:
        value=min(part['seconds'],remaining)
        if value>0:
            result.append({**part,'seconds':value})
        remaining-=value
    if remaining>1e-8:
        if result and result[-1].get('task')==task and result[-1]['label']==label:
            result[-1]['seconds']+=remaining
        else:
            result.append({'task':task,'label':label,'seconds':remaining})
    return result
