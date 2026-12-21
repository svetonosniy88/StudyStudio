"""SQLite snapshot and independent CORTEX records. No writes to the source profile."""
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path
import json
import os
import re
import sqlite3
import tempfile
from uuid import uuid4

from cortex.data.learning_store import encoded
from cortex.data.studio_store import StudioStore, work_coefficient
from .clock import decimal, duration, redistribute, workday
from .study import PARENTS, REFRESHERS
from .series import practice_changed
from .planning import LIMITS, conflict, forecast, missing_rows, sort_key, template_row, templates, travel_for

ROOT = Path(__file__).resolve().parents[1]
DEFAULTS = dict(minutes=50, goal=200, travel=60, meditation=10, warmupMinutes=45, places={}, splash=True, **LIMITS)
TASK = dict(id='', day='', title='', status='plan', kind='task', main=True, at='', length=0,
            due='', place='', travel='', subject='', group='', note='', repeat='', parent='', moves=0, block='', anchor=None)
WEEK = ['ПН','ВТ','СР','ЧТ','ПТ','СБ','ВС']
MONTH = 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()


def shift(day, n):
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def monday(day):
    return shift(day, -date.fromisoformat(day).weekday())


def check_time(value):
    if value and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', value):
        raise ValueError('Ожидается время ЧЧ:ММ.')
    return value


def check_day(value):
    try:
        d = date.fromisoformat(value)
        if not 1900 <= d.year <= 2200:
            raise ValueError()
        return d.isoformat()
    except (TypeError, ValueError):
        raise ValueError('Ожидается дата ГГГГ-ММ-ДД.') from None


def source_file():
    for parent in (Path(os.environ.get('LOCALAPPDATA', '')), Path.home() / 'AppData/Local'):
        p = parent / 'StudyQueues/studio/learning.sqlite3'
        if p.is_file():
            return p


def snapshot(source, target):
    """Import once, publishing only a complete validated SQLite backup."""
    source = Path(source).resolve(strict=True)
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError('Профиль уже существует. Выберите новый каталог для импорта.')
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / 'learning.sqlite3'
        # A closed WAL database in a read-only folder cannot create -shm.
        def closed():
            return not any(Path(str(source)+s).exists() for s in ('-wal','-shm','-journal'))
        signature = source.stat().st_mtime_ns
        immutable = closed()
        flags = '?mode=ro' + ('&immutable=1' if immutable else '')
        with closing(sqlite3.connect(source.as_uri()+flags, uri=True)) as src:
            with closing(sqlite3.connect(staged)) as dest:
                src.backup(dest)
                if immutable and (not closed() or source.stat().st_mtime_ns != signature):
                    raise ValueError('База изменилась во время импорта. Закройте Study Studio и повторите.')
                if dest.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                    raise ValueError('Повреждён исходный файл.')
                if dest.execute('PRAGMA user_version').fetchone()[0] not in (1, 2, 3):
                    raise ValueError('Неподдерживаемая версия базы.')
                dest.execute('SELECT id, topic_id, main FROM materials LIMIT 1')
        staged.rename(target)


def backup_profile(store, target):
    """Stage a live backup on the destination volume before publishing it."""
    target = Path(target).resolve()
    target.parent.mkdir(exist_ok=True,parents=True)
    if target.exists():
        raise FileExistsError('Такой снимок уже существует.')
    if store.db.in_transaction:
        raise ValueError('Сначала завершите запись изменений.')
    with tempfile.TemporaryDirectory(dir=target.parent) as directory:
        staged = Path(directory)/'profile.sqlite3'
        store.backup(staged)
        with closing(sqlite3.connect(staged.as_uri()+'?mode=ro',uri=True)) as check:
            if check.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                raise ValueError('Проверка резервной копии не пройдена.')
            check.execute('SELECT kind,id,day,payload FROM cx_entries LIMIT 1')
            check.execute('SELECT id,topic_id,main FROM materials LIMIT 1')
            if not check.execute("SELECT 1 FROM cx_kv WHERE key='version'").fetchone():
                raise ValueError('В снимке отсутствует профиль Cortex.')
        if target.exists():
            raise FileExistsError('Такой снимок уже существует.')
        staged.rename(target)


def open_profile(directory, today, source=None, demo=False):
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / 'learning.sqlite3'
    original = source_file()
    if original and (target.resolve() == original.resolve() or (target.exists() and target.samefile(original))):
        raise ValueError('Нельзя открывать рабочую базу Study Studio для записи.')
    if source:
        snapshot(source, target)
    elif not target.exists() and not demo and original:
        snapshot(original, target)
        source = original
    if target.exists():
        with closing(sqlite3.connect(target.as_uri()+'?mode=ro', uri=True)) as con:
            cortex = con.execute("SELECT 1 FROM sqlite_master WHERE name='cx_entries'").fetchone()
        if not cortex and not source:
            raise ValueError('Чужой профиль. Импортируйте снимок в новый каталог.')
    return Store(directory, today, demo)


class Store(StudioStore):
    def __init__(self, directory, today, demo=False):
        super().__init__(directory)
        self.current_day=today
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS cx_kv (key TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS cx_entries (
                kind TEXT NOT NULL, id TEXT NOT NULL, day TEXT NOT NULL,
                payload TEXT NOT NULL, PRIMARY KEY(kind,id));
            CREATE INDEX IF NOT EXISTS cx_dates ON cx_entries(kind,day);
            CREATE INDEX IF NOT EXISTS cx_recent_checks ON checks(material_id,at DESC);
            CREATE INDEX IF NOT EXISTS cx_open_deadlines ON cx_entries(json_extract(payload,'$.due'))
                WHERE kind='task' AND json_extract(payload,'$.due')!='' AND json_extract(payload,'$.status')='plan';
            CREATE TABLE IF NOT EXISTS cx_task_search (
                id TEXT PRIMARY KEY, day TEXT NOT NULL, words TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS cx_search_order ON cx_task_search(day,id);
            CREATE TRIGGER IF NOT EXISTS cx_forget_task AFTER DELETE ON cx_entries
                WHEN OLD.kind='task' BEGIN DELETE FROM cx_task_search WHERE id=OLD.id; END;
            CREATE TRIGGER IF NOT EXISTS cx_invalidate_task AFTER UPDATE ON cx_entries
                WHEN OLD.kind='task' BEGIN DELETE FROM cx_task_search WHERE id=OLD.id; END;
        """)
        self._subjects = {r[0]:r[1]+' '+r[2] for r in self.db.execute('SELECT id,name,short FROM subjects')}
        if not self.get('version'):
            self.migrate(today, demo)
        with self.db:
            self.add_refreshers()
        self.settings = {**DEFAULTS, **self.get('settings', {})}

        # Existing profiles and edits made by earlier versions may have unindexed rows.
        with self.db:
            missing = self.db.execute("""SELECT payload FROM cx_entries AS e WHERE kind='task'
                AND NOT EXISTS(SELECT 1 FROM cx_task_search AS t WHERE t.id=e.id) ORDER BY e.rowid""").fetchall()
            for row in missing:
                self.index_task(json.loads(row[0]))

    @staticmethod
    def search_key(text):
        return text.casefold().replace('ё','е')

    def index_task(self, task):
        fields = [str(task.get(k) or '') for k in ('title','day','due','place','group','note','at','subject')]
        fields.append(self._subjects.get(task.get('subject'),''))
        self.db.execute("INSERT INTO cx_task_search(id,day,words) VALUES (?,?,?)",
                        (task['id'],task['day'],self.search_key('\n'.join(fields))))

    def search_tasks(self, text, lo='', offset=0, limit=60):
        """Search normalized text, decoding only one page of full records."""
        rows = self.db.execute("""SELECT id FROM cx_task_search WHERE day>=? AND instr(words,?)>0
            ORDER BY day DESC,id DESC LIMIT ? OFFSET ?""",
            (lo,self.search_key(text.strip()),limit,offset))
        return [self.one('task',row[0]) for row in rows]

    def add_refreshers(self):
        if not self.db.execute("SELECT 1 FROM materials WHERE id IN ('ma-archive-theory-15','tv-archive-theory-41')").fetchone():
            return
        self.db.execute("INSERT OR IGNORE INTO topics VALUES ('cx-review','math','Повторение основ',9999)")
        for number, (key, title, question, main, explanation) in enumerate(REFRESHERS, 1):
            self.db.execute("""INSERT OR IGNORE INTO materials
                (id,topic_id,kind,number,title,question,main,explanation)
                VALUES (?,'cx-review','theory',?,?,?,?,?)""",
                (key, number, title, question, main, explanation))

    def import_catalogue(self, source):
        if self.db.execute("SELECT 1 FROM materials LIMIT 1").fetchone():
            raise ValueError('Загрузить каталог можно только в пустой профиль.')
        with closing(sqlite3.connect(source.resolve(strict=True).as_uri()+'?mode=ro', uri=True)) as src:
            src.row_factory = sqlite3.Row
            src.execute("BEGIN")
            topics = [dict(row) for row in src.execute('SELECT id,subject_id,title,position FROM topics')]
            materials = [dict(row) for row in src.execute(
                'SELECT id,topic_id,kind,number,title,question,main,explanation FROM materials')]
            if not materials:
                raise ValueError('В файле нет учебных материалов.')
            required = {}
            for practice, theory in src.execute('SELECT practice_id,theory_id FROM dependencies'):
                required.setdefault(practice, []).append(theory)
            for row in materials:
                row['question'] = row['question'].strip() or row['title']
                row['requires'] = required.get(row['id'], [])
        self.import_package(dict(format='studyqueues-learning-1', topics=topics, materials=materials))
        self.add_refreshers()

    def parents(self, ticket):
        saved = self.get('parents:'+ticket['id'])
        if saved is not None:
            return saved
        if ticket['kind'] == 'practice':
            return [row[0] for row in self.db.execute(
                'SELECT theory_id FROM dependencies WHERE practice_id=?', (ticket['id'],))]
        return [key for key in PARENTS.get(ticket['id'], ())
                if self.db.execute('SELECT 1 FROM materials WHERE id=?', (key,)).fetchone()]

    def edit_material(self, fields):
        key = fields['id']
        ticket = self.material(key)
        title = fields['title'].strip()
        if not title or len(title) > 500 or not fields['main'].strip():
            raise ValueError('Нужны заголовок до 500 символов и основной текст.')
        parents = list(dict.fromkeys(fields['parents']))
        challenge = fields.get('challenge')
        if challenge and (len(challenge) != 2 or not all(part.strip() for part in challenge)):
            raise ValueError('Заполните условие и решение задачи.')
        pending = parents.copy()
        seen = set()
        while pending:
            parent = pending.pop()
            if parent == key:
                raise ValueError('Циклическая связь. Проверьте список предыдущих тем.')
            if parent in seen:
                continue
            seen.add(parent)
            item = self.material(parent)
            if item['kind'] != 'theory':
                raise ValueError('Выберите теоретический материал.')
            pending.extend(self.parents(item))
        if challenge:
            self.put('challenge:'+key, challenge)
        if ticket['kind'] == 'practice':
            self.db.execute('DELETE FROM dependencies WHERE practice_id=?', (key,))
            self.db.executemany('INSERT INTO dependencies VALUES (?,?)', [(key, parent) for parent in parents])
            if fields['main'] != ticket['main']:
                self.put('retry:'+key, [])
                practice_changed(self,ticket)
        else:
            self.put('parents:'+key, parents)
        self.db.execute('UPDATE materials SET title=?,question=?,main=?,explanation=? WHERE id=?',
                        (title, fields['question'], fields['main'], fields['explanation'], ticket['id']))

    def get(self, key, default=None):
        row = self.db.execute('SELECT payload FROM cx_kv WHERE key=?', (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, key, value):
        self.db.execute('INSERT OR REPLACE INTO cx_kv VALUES (?,?)', (key, encoded(value)))

    def save(self, kind, entry):
        self.db.execute('INSERT INTO cx_entries VALUES (?,?,?,?) ON CONFLICT(kind,id) '
                        'DO UPDATE SET day=excluded.day,payload=excluded.payload',
                        (kind, entry['id'], entry['day'], encoded(entry)))
        if kind=='task':
            self.index_task(entry)
        return entry

    def one(self, kind, key, *, missing_ok=False):
        row = self.db.execute('SELECT payload FROM cx_entries WHERE kind=? AND id=?', (kind,key)).fetchone()
        if not row and missing_ok:
            return None
        if not row:
            raise ValueError('Запись не найдена.')
        return json.loads(row[0])

    def rows(self, kind, lo='', hi='9999'):
        return [json.loads(r[0]) for r in self.db.execute(
            'SELECT payload FROM cx_entries WHERE kind=? AND day BETWEEN ? AND ? ORDER BY day,rowid',
            (kind,lo,hi))]

    def migrate(self, today, demo):
        if demo:
            self.import_package(json.loads((ROOT/'cortex/assets/demo.json').read_text('utf8')))
        with self.db:
            for kind in ('days','weeks'):
                for day, raw in self.db.execute('SELECT day,payload FROM studio_diary_'+kind):
                    item = json.loads(raw)
                    for i,t in enumerate(item.pop('tasks', [])):
                        if t.get('kind') != 'separator':
                            self.save('task', dict(TASK,id=uuid4().hex,day=day,title=t['title'],
                                                   status='done' if t['done'] else 'plan'))
                    self.put(kind+day, item)
            template = [r['title'] for r in self.pref('diaryTemplate',[]) if r.get('title')]
            self.put('templates', {'Обычный день':template} if template else {})
            for route, fields in (self.pref('formDrafts',{}) or {}).items():
                if route.startswith('#/journal/day/') and isinstance(fields,dict):
                    title=fields.get('diary-task:',{}).get('title','')
                    if title:
                        self.put('draft:task-title'+route.rsplit('/',1)[1],title)
            for row in self.db.execute('SELECT payload FROM studio_tasks ORDER BY position'):
                t = json.loads(row[0])
                self.save('task', dict(TASK,id=uuid4().hex,day=today,title=t['title'],main=False,
                                       group='Study Studio',status='done' if t['done'] else 'plan'))
            for row in self.db.execute('SELECT payload FROM studio_workouts ORDER BY position'):
                w = json.loads(row[0])
                day = datetime.fromisoformat(w['at']).astimezone().date().isoformat()
                for e in w['exercises']:
                    for s in e['sets']:
                        self.save('set', dict(id=uuid4().hex,day=day,name=e['title'],training=w['title'],
                                              style=e.get('kind','strength'), **s))
            for e in self.history():
                day = e.get('journalDate') or workday(datetime.fromisoformat(e['at']).astimezone())
                self.save('log', dict(e,day=day,start=e.get('startedAt',e['at']),
                                          parts={e.get('subject') or '':e['seconds']}))
            for row in self.db.execute("SELECT * FROM subjects WHERE exam_date IS NOT NULL"):
                self.save('task',dict(TASK,id=uuid4().hex,day=row['exam_date'],due=row['exam_date'],
                                      subject=row['id'],title='Экзамен · '+row['short']))
            self.put('settings', dict(DEFAULTS,meditation=self.pref('meditationMinutes',10) or 10))
            if demo:
                self.examples(today)
            self.put('version',1)

    def examples(self, day):
        for title,sub in [('Разобрать критерий Коши','math'),('Повторить доказательство теоремы Мертенса','math'),
                          ('Решить задачи на распределения','prob'),('Подготовить дерево формулы к защите','sdia'),
                          ('Закончить лабораторную № 5','yasp')]:
            self.task(dict(title=title,subject=sub,day=day,status='done' if 'Коши' in title else 'plan'))
        for at,title,sub,place in [('09:00','Математический анализ','math','Университет'),
                                   ('13:30','Защита лабораторной','sdia','Аудитория 214'),
                                   ('17:00','Теория вероятностей','prob','Онлайн')]:
            self.task(dict(title=title,subject=sub,at=at,kind='online' if place=='Онлайн' else 'event',
                           place=place,day=day,length=90,main=False))
        for n,title in [(1,'Защита главы'),(3,'Контрольная по терверу'),(5,'Сдача проекта'),(8,'Зачёт по веб-разработке')]:
            self.task(dict(title=title,day=shift(day,n),due=shift(day,n)))
        for i,m in enumerate([86,125,34,205,177,53,153]):
            self.log(dict(day=shift(day,-i),minutes=m,density=3,subject='math',note='Подготовка к экзамену'))

    def task(self, fields):
        old = self.one('task',fields['id']) if fields.get('id') else {}
        t = {**TASK,**old,**{k:v for k,v in fields.items() if k in TASK}}
        t['id'] = t['id'] or uuid4().hex
        t['title'] = t['title'].strip()
        if not t['title'] or len(t['title'])>500:
            raise ValueError('Укажите название до 500 символов.')
        t['day'] = check_day(t['day'])
        if t['due']:
            t['due'] = check_day(t['due'])
        check_time(t['at'])
        if old.get('status')=='moved':
            raise ValueError('Перенесённая запись доступна только для просмотра.')
        if t['kind'] not in ('task','event','online') or t['status'] not in ('plan','done','moved','skip','failed'):
            raise ValueError('Неизвестный тип записи.')
        if t['kind']!='task' and not t['at']:
            raise ValueError('Для события нужно указать время.')
        t['length'] = int(decimal(t['length'] or 0,0,1440))
        if t['travel']!='':
            t['travel'] = int(decimal(t['travel'],0,1440))
        if t['repeat'] and not re.fullmatch(r'[1-9]\d{0,3}|month|c1[01]+',t['repeat']):
            raise ValueError('Повтор задаётся числом дней, month или циклом из нулей и единиц.')
        if old and old['day']!=t['day']:
            self.save('task',dict(old,id=uuid4().hex,status='failed' if fields.get('failed') else 'moved',
                                  due='',repeat='',parent='',movedTo=t['day']))
            t.update(status='plan',moves=t['moves']+1)
        if old and '_' in t['id'] and any(old.get(k)!=t.get(k) for k in TASK if k!='status'):
            t['customized']=True
        if t['parent']:
            parent = self.one('task',t['parent'])
            if parent['id']==t['id'] or parent['parent']:
                raise ValueError('Выберите корневую задачу проекта.')
        self.save('task',t)
        if t['repeat'] and t['status']!='skip':
            self.save('rule',t)
        else:
            self.db.execute("DELETE FROM cx_entries WHERE kind='rule' AND id=?", (t['id'],))
        if old.get('repeat') and (old['repeat']!=t['repeat'] or t['status']=='skip' or old['day']!=t['day']):
            self.db.execute("""DELETE FROM cx_entries WHERE kind='task' AND id GLOB ?
                            AND coalesce(json_extract(payload,'$.customized'),0)=0
                            AND day>? AND json_extract(payload,'$.status')='plan'""",
                            (t['id']+'_*',max(old['day'],self.current_day)))
        for parent_id in {old.get('parent'),t['parent']} - {'',None}:
            parent = self.one('task',parent_id)
            if not self.db.execute("""SELECT 1 FROM cx_entries WHERE kind='task'
                    AND json_extract(payload,'$.parent')=?""",(parent_id,)).fetchone():
                continue
            parent['status'] = 'done' if not self.db.execute(
                """SELECT 1 FROM cx_entries WHERE kind='task' AND json_extract(payload,'$.parent')=?
                AND json_extract(payload,'$.status') NOT IN ('done','skip')""",(parent['id'],)).fetchone() else 'plan'
            self.save('task',parent)
        return t

    def delete_task(self, key):
        item = self.one('task', key)
        if item['status'] == 'moved':
            raise ValueError('Перенесённая запись доступна только для просмотра.')
        if self.db.execute("SELECT 1 FROM cx_entries WHERE kind='task' AND json_extract(payload,'$.parent')=?",
                           (key,)).fetchone():
            raise ValueError('Сначала отвяжите подзадачи проекта.')
        if item['repeat'] or item['parent']:
            # Reuse normal rule cleanup and update project completion.
            self.task(dict(id=key, status='skip'))
        if '_' in key:
            self.put('deleted:' + key, True)
        self.db.execute("DELETE FROM cx_entries WHERE kind='task' AND id=?", (key,))

    def repeats(self, days):
        for r in self.rows('rule'):
            for day in days:
                gap = (date.fromisoformat(day)-date.fromisoformat(r['day'])).days
                if gap <= 0:
                    continue
                cycle = r['repeat']
                if cycle=='month':
                    matches = day[-2:]==r['day'][-2:]
                elif cycle.startswith('c'):
                    cycle = cycle[1:]
                    matches = cycle[gap%len(cycle)]=='1'
                else:
                    matches = gap%int(cycle)==0
                key = r['id']+'_'+day
                if matches and not self.get('deleted:' + key) and not self.db.execute("SELECT 1 FROM cx_entries WHERE kind='task' AND id=?",(key,)).fetchone():
                    yield dict(r,id=key,day=day,status='plan',repeat='',due='',main=False)

    def generate(self, days):
        for item in self.repeats(days):
            self.save('task', item)

    def day_items(self, day):
        items = self.rows('task', day, day)
        if day >= self.current_day:
            items.extend(self.repeats([day]))
        return sorted(items, key=sort_key)

    def preview(self, fields):
        day = check_day(fields['day'])
        items = [t for t in self.day_items(day) if t['id'] != fields.get('id')]
        candidate = dict(TASK, **fields)
        check_time(candidate['at'])
        candidate['length'] = int(decimal(candidate['length'] or 0, 0, 1440))
        if candidate['travel'] != '':
            candidate['travel'] = int(decimal(candidate['travel'], 0, 1440))
        return dict(forecast(day, items + [candidate], self.settings),
                    conflict=conflict(candidate, items, self.settings))

    def template_preview(self, day, rows):
        existing = self.day_items(day)
        extra = missing_rows(rows, existing)
        added = [dict(TASK, **row, day=day) for row in extra]
        warning = ''
        for i, item in enumerate(added):
            warning = conflict(item, existing + added[:i], self.settings)
            if warning:
                break
        return dict(add=len(added), skipped=len(rows)-len(added), conflict=warning,
                    forecast=forecast(day, existing+added, self.settings))

    def save_template(self, name, rows):
        name = name.strip()
        if not name or len(name) > 60:
            raise ValueError('Укажите название шаблона до 60 символов.')
        if not rows:
            raise ValueError('Добавьте хотя бы один пункт.')
        cleaned = []
        for raw in rows:
            row = template_row(raw)
            row['title'] = row['title'].strip()
            if not row['title'] or len(row['title']) > 500:
                raise ValueError('Укажите название задачи до 500 символов.')
            check_time(row['at'])
            row['length'] = int(decimal(row['length'] or 0, 0, 1440))
            if row['block'] not in ('am', '', 'pm') or type(row['main']) is not bool:
                raise ValueError('Проверьте тип задачи.')
            cleaned.append(row)
        saved = self.get('templates', {})
        saved[name] = cleaned
        self.put('templates', saved)

    def apply_template(self, day, name):
        rows = templates(self.get('templates', {})).get(name)
        if rows is None:
            raise ValueError('Шаблон не найден.')
        extra = missing_rows(rows, self.day_items(day))
        for row in extra:
            self.task(dict(row, day=day))
        self.put('template:'+day, name)
        return len(extra)

    def log(self, f):
        old = self.one('log',f['id']) if f.get('id') else {}
        day = check_day(f['day'])
        seconds = duration(f['minutes'])
        if not seconds:
            raise ValueError('Укажите длительность.')
        now = day+'T12:00:00'
        e = dict(old, id=old.get('id',uuid4().hex), day=day, at=old.get('at',now),
                 start=old.get('start',now), seconds=seconds, density=decimal(f['density']),
                 kind=old.get('kind','manual'),note=f.get('note',''),
                 parts=redistribute(old.get('parts',{}),seconds) if old else {f.get('subject',''):seconds})
        self.put('undo',{'before':old,'key':e['id']})
        self.save('log',e)

    def undo(self):
        item = self.get('undo')
        if not item:
            raise ValueError('Нет правок для отмены.')
        if item['before']:
            self.save('log',item['before'])
        else:
            self.db.execute("DELETE FROM cx_entries WHERE kind='log' AND id=?",(item['key'],))
        self.put('undo',None)

    def statistics(self, lo, hi):
        logs = self.rows('log',lo,hi)
        days, subjects, modes = {}, {}, {}
        for e in logs:
            productive = e['kind'] in ('study','work','manual')
            e['score'] = e['seconds']/60*work_coefficient(e.get('density',3)) if productive else 0
            d = days.setdefault(e['day'],dict(seconds=0,ws=0))
            if productive:
                d['seconds'] += e['seconds']
                d['ws'] += e['score']
                for sub,secs in e['parts'].items():
                    subjects[sub] = subjects.get(sub,0)+secs
            modes[e['kind']] = modes.get(e['kind'],0)+e['seconds']
        return dict(logs=sorted(logs,key=lambda e:(e['day'],e['start']),reverse=True),days=days,
                    bySubject=subjects,modes=modes,ws=sum(d['ws'] for d in days.values()),
                    seconds=sum(d['seconds'] for d in days.values()))

    def plan(self, today, selected, period):
        self.current_day=today
        days = [shift(selected,n) for n in range(-2,5)]
        with self.db:
            self.generate(sorted(set([today,shift(today,1)]+[d for d in days if d>=today])))
        stats = self.statistics(shift(today,1-period),today)
        shown = self.statistics(days[0],days[-1])['days']
        tasks = self.rows('task',days[0],days[-1])
        def ordered(items):
            return sorted(items, key=sort_key)
        cards = []
        for day in days:
            d = date.fromisoformat(day)
            items = ordered([t for t in tasks if t['day']==day])
            highlights = sorted(items, key=lambda t: (t['status']!='plan', not (t['main'] or t['at']),
                                                        bool(t.get('block')) and not t['main']))[:5]
            cards.append(dict(day=day,weekday=WEEK[d.weekday()],title=f'{d.day} {MONTH[d.month-1]}',
                              items=items,highlights=highlights,forecast=forecast(day, items, self.settings),
                              **shown.get(day,dict(seconds=0,ws=0))))
        home = ordered(self.rows('task',today,today))
        due = [json.loads(row[0]) for row in self.db.execute("""SELECT payload FROM cx_entries INDEXED BY cx_open_deadlines WHERE kind='task'
                AND json_extract(payload,'$.due')!='' AND json_extract(payload,'$.status')='plan'
                ORDER BY json_extract(payload,'$.due')""")]
        overdue = [task for task in due if task['due'] < today]
        upcoming = [task for task in due if task['due'] >= today]
        carry = [] if self.get('dismissed')==today else [
            r for r in self.rows('task',shift(today,-1),shift(today,-1))
            if r['status']=='plan' and not r['repeat'] and '_' not in r['id'] and r['kind']=='task'
            and (not r.get('block') or r['main'] or r['due'])]
        agenda = [t for t in self.rows('task',today,shift(today,1)) if t['kind']!='task' and t['status']=='plan']
        for t in agenda:
            travel = travel_for(t, self.settings)
            t['start'] = datetime.fromisoformat(t['day']+'T'+t['at']).timestamp()
            t['leave'] = t['start'] - (travel*60 if t['kind']=='event' else 0)
            t['leaveDay'] = datetime.fromtimestamp(t['leave']).date().isoformat()
        agenda.sort(key=lambda item:(item['leave'],item['start']))
        return dict(today=today,selected=selected,cards=cards,current=cards[2],home=home,due=upcoming,overdue=overdue,
                    carry=carry,agenda=agenda,stats=stats,ws=stats['days'].get(today,{}).get('ws',0),
                    settings=self.settings,templates=templates(self.get('templates',{})),undo=bool(self.get('undo')),
                    applied=self.get('template:'+selected, ''),homeForecast=forecast(today, home, self.settings),
                    sets=self.rows('set',selected,selected),week=monday(selected),
                    diary=self.get('days'+selected,{}),weekly=self.get('weeks'+monday(selected),{}),
                    projects=[dict(id=t['id'],title=t['title']) for t in tasks if t['status']=='plan' and not t['parent']])
