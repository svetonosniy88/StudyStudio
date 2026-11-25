"""Independent learning data. Existing workspace / Markdown profiles are never migrated here."""
from datetime import datetime
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from . import accounting


SUBJECTS = (
    ('math', 'Математический анализ', 'Матанализ', '#8abaff', '∑', '2027-01-12'),
    ('prob', 'Теория вероятностей', 'Тервер', '#78d8af', '%', '2027-01-16'),
    ('yasp', 'Языки и системы программирования', 'ЯСП', '#bb9df9', '</>', None),
    ('sdia', 'Структуры данных и алгоритмы', 'СДиА', '#f4c68e', '⋈', None),
)
GRADES = ('correct', 'partial', 'wrong', 'forgot')


def stamp():
    return datetime.now().astimezone().isoformat()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


class LearningStore:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / 'learning.sqlite3'
        self.db = sqlite3.connect(self.path, timeout=.25)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        version = self.db.execute('PRAGMA user_version').fetchone()[0]
        if version not in (0, 1, 2, 3):
            self.db.close()
            raise ValueError('Версия учебной базы новее приложения. Файл не изменён.')
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS subjects(id TEXT PRIMARY KEY, name TEXT NOT NULL,
                short TEXT NOT NULL, color TEXT NOT NULL, symbol TEXT NOT NULL, exam_date TEXT,
                program_complete INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS topics(id TEXT PRIMARY KEY, subject_id TEXT NOT NULL REFERENCES subjects(id),
                title TEXT NOT NULL, position INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS materials(id TEXT PRIMARY KEY, topic_id TEXT NOT NULL REFERENCES topics(id),
                kind TEXT NOT NULL CHECK(kind IN ('theory','practice')), number INTEGER NOT NULL,
                title TEXT NOT NULL, question TEXT NOT NULL, main TEXT NOT NULL, explanation TEXT NOT NULL,
                status INTEGER NOT NULL DEFAULT 0 CHECK(status BETWEEN 0 AND 2),
                secured INTEGER NOT NULL DEFAULT 0 CHECK(secured IN (0,1)), source TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS dependencies(practice_id TEXT NOT NULL REFERENCES materials(id),
                theory_id TEXT NOT NULL REFERENCES materials(id), PRIMARY KEY(practice_id,theory_id));
            CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, subject_id TEXT NOT NULL REFERENCES subjects(id),
                payload TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '');
            CREATE UNIQUE INDEX IF NOT EXISTS one_active ON sessions(active) WHERE active=1;
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, material_id TEXT NOT NULL REFERENCES materials(id),
                session_id TEXT REFERENCES sessions(id), kind TEXT NOT NULL, before_value TEXT NOT NULL,
                after_value TEXT NOT NULL, at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS checks(id TEXT PRIMARY KEY, material_id TEXT NOT NULL REFERENCES materials(id),
                session_id TEXT REFERENCES sessions(id), grade TEXT NOT NULL CHECK(grade IN ('correct','partial','wrong','forgot')),
                note TEXT NOT NULL, at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS corrections(id TEXT PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions(id),
                ranges TEXT NOT NULL, reason TEXT NOT NULL, at TEXT NOT NULL, undone INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS ui(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        ''')
        if version == 0:
            self.db.execute('PRAGMA user_version=1')
        with self.db:
            self.db.executemany('INSERT OR IGNORE INTO subjects(id,name,short,color,symbol,exam_date) VALUES (?,?,?,?,?,?)', SUBJECTS)

    def close(self):
        self.db.close()

    def material(self, ident):
        row = self.db.execute('''SELECT m.*, t.subject_id, t.title AS topic_title FROM materials m
            JOIN topics t ON t.id=m.topic_id WHERE m.id=?''', (ident,)).fetchone()
        if row is None:
            raise ValueError('Материал не найден. Обновите каталог.')
        return dict(row)

    def _session_subject(self, session_id, subject):
        if session_id:
            row = self.db.execute('SELECT subject_id,active FROM sessions WHERE id=?', (session_id,)).fetchone()
            # Browsing a different subject must not contaminate the current session's summary.
            if not row or row['subject_id'] != subject or not row['active']:
                return None
        return session_id

    def set_status(self, ident, status, secured, session_id=None):
        if type(status) is not int or status not in (0, 1, 2) or type(secured) is not bool:
            raise ValueError('Некорректный уровень освоения.')
        material = self.material(ident)
        session_id = self._session_subject(session_id, material['subject_id'])
        before = [material['status'], bool(material['secured'])]
        after = [status, secured]
        if before == after:
            return
        with self.db:
            self.db.execute('UPDATE materials SET status=?,secured=? WHERE id=?', (status, int(secured), ident))
            self.db.execute('INSERT INTO events(material_id,session_id,kind,before_value,after_value,at) VALUES (?,?,?,?,?,?)',
                            (ident, session_id, 'mastery', encoded(before), encoded(after), stamp()))

    def save_check(self, request_id, ident, grade, note, session_id=None, training=False):
        if not isinstance(request_id, str) or not request_id or len(request_id) > 100:
            raise ValueError('Проверке нужен уникальный ID.')
        if grade not in GRADES or not isinstance(note, str) or len(note) > 20000:
            raise ValueError('Некорректная оценка или слишком длинная заметка.')
        material = self.material(ident)
        if material['kind'] != 'theory':
            raise ValueError('Карточная проверка относится к целому теоретическому билету.')
        session_id = self._session_subject(session_id, material['subject_id'])
        existing = self.db.execute('SELECT * FROM checks WHERE id=?', (request_id,)).fetchone()
        if existing:
            if (existing['material_id'], existing['grade'], existing['note']) != (ident, grade, note.strip()):
                raise ValueError('Этот ID уже использован другой проверкой.')
            return request_id
        with self.db:
            self.db.execute('INSERT INTO checks VALUES (?,?,?,?,?,?)',
                            (request_id, ident, session_id, grade, note.strip(), stamp()))
            # Commit the result and clear its draft in the same transaction.
            self.db.execute("DELETE FROM ui WHERE key='check_draft'")
            if training:
                queue = self.ui('training')
                if not queue or queue['ids'][queue['index']] != ident:
                    raise ValueError('Карточка тренажёра уже изменилась.')
                queue['index'] += 1
                self.db.execute('INSERT OR REPLACE INTO ui VALUES (?,?)', ('training', encoded(queue)))
        return request_id

    def save_session(self, subject_id, record, active, note='', clear_finish=False):
        if not self.db.execute('SELECT 1 FROM subjects WHERE id=?', (subject_id,)).fetchone():
            raise ValueError('Выберите дисциплину.')
        with self.db:
            existing = self.db.execute('SELECT subject_id FROM sessions WHERE id=?', (record['id'],)).fetchone()
            if existing and existing['subject_id'] != subject_id:
                raise ValueError('Нельзя менять предмет учёта действующего занятия.')
            self.db.execute('''INSERT INTO sessions(id,subject_id,payload,active,note) VALUES (?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,active=excluded.active,note=excluded.note''',
                (record['id'], subject_id, encoded(record), int(active), note))
            if clear_finish:
                self.db.execute("DELETE FROM ui WHERE key='finish_draft'")

    def active(self):
        row = self.db.execute('SELECT * FROM sessions WHERE active=1').fetchone()
        return dict(row) if row else None

    def excluded(self, session_id):
        return accounting.union([piece for row in self.db.execute(
            'SELECT ranges FROM corrections WHERE session_id=? AND undone=0', (session_id,)) for piece in json.loads(row[0])])

    def correct(self, session_id, seconds, reason):
        row = self.db.execute('SELECT payload FROM sessions WHERE id=?', (session_id,)).fetchone()
        if not row:
            raise ValueError('Занятие не найдено.')
        record = json.loads(row[0])
        ranges = accounting.remove_latest(record['active_seconds'], seconds, self.excluded(session_id))
        ident = uuid4().hex
        with self.db:
            self.db.execute('INSERT INTO corrections VALUES (?,?,?,?,?,0)',
                            (ident, session_id, encoded(ranges), str(reason).strip()[:2000], stamp()))
        return ident

    def undo_correction(self, ident):
        with self.db:
            if self.db.execute('UPDATE corrections SET undone=1 WHERE id=? AND undone=0', (ident,)).rowcount != 1:
                raise ValueError('Поправка уже отменена или не найдена.')

    def set_ui(self, key, value):
        if key not in ('navigation', 'check_draft', 'training', 'finish_draft', 'theme'):
            raise ValueError('Неизвестная настройка интерфейса.')
        if key == 'check_draft' and isinstance(value, dict) and self.db.execute(
                'SELECT 1 FROM checks WHERE id=?', (value.get('requestId'),)).fetchone():
            value = None  # A close callback may race the acknowledged save.
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO ui VALUES (?,?)', (key, encoded(value)))

    def ui(self, key, default=None):
        row = self.db.execute('SELECT value FROM ui WHERE key=?', (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def snapshot(self):
        subjects = [dict(row) for row in self.db.execute('SELECT * FROM subjects ORDER BY rowid')]
        topics = [dict(row) for row in self.db.execute('SELECT * FROM topics ORDER BY position,rowid')]
        materials = [dict(row) for row in self.db.execute('SELECT * FROM materials ORDER BY number,rowid')]
        checks = [dict(row) for row in self.db.execute('SELECT * FROM checks ORDER BY at DESC,rowid DESC')]
        sessions = []
        for row in self.db.execute('SELECT * FROM sessions ORDER BY rowid DESC'):
            value = dict(row)
            value['record'] = accounting.adjusted_record(json.loads(value.pop('payload')), self.excluded(row['id']))
            value['events'] = [dict(e) for e in self.db.execute('SELECT * FROM events WHERE session_id=? ORDER BY id', (row['id'],))]
            value['checks'] = [c for c in checks if c['session_id'] == row['id']]
            sessions.append(value)
        return dict(subjects=subjects, topics=topics, materials=materials, checks=checks, sessions=sessions,
                    dependencies=[dict(r) for r in self.db.execute('SELECT * FROM dependencies')],
                    corrections=[dict(r) for r in self.db.execute('SELECT * FROM corrections ORDER BY rowid DESC')],
                    navigation=self.ui('navigation', {}), checkDraft=self.ui('check_draft'),
                    training=self.ui('training'), theme=self.ui('theme', 'dark'), finishDraft=self.ui('finish_draft', ''))

    def import_package(self, package):
        """Validate the entire batch before inserting; stable IDs make repeats harmless."""
        if not isinstance(package, dict) or package.get('format') != 'studyqueues-learning-1':
            raise ValueError('Ожидается пакет формата studyqueues-learning-1.')
        topics, materials = package.get('topics'), package.get('materials')
        if not isinstance(topics, list) or not isinstance(materials, list) or len(materials) > 5000 or len(topics) > 1000:
            raise ValueError('Некорректный или слишком большой пакет.')
        def text(value, limit=500000, empty=False):
            if not isinstance(value, str) or len(value) > limit or (not empty and not value.strip()):
                raise ValueError('В пакете есть пустое или слишком длинное поле.')
            return value
        def ident(value):
            value = text(value, 100)
            if any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in value):
                raise ValueError('ID должен содержать только латинские буквы, цифры, _ и -.')
            return value
        subject_ids = {row[0] for row in self.db.execute('SELECT id FROM subjects')}
        topic_map = {r['id']: r['subject_id'] for r in self.db.execute('SELECT * FROM topics')}
        material_map = {r['id']: (r['topic_id'], r['kind']) for r in self.db.execute('SELECT * FROM materials')}
        existing_materials = set(material_map)
        topic_rows, material_rows, dependencies = [], [], []
        batch_topics, batch_materials = set(), set()
        for row in topics:
            key, subject = ident(row['id']), row['subject_id']
            if key in batch_topics or subject not in subject_ids or (key in topic_map and topic_map[key] != subject):
                raise ValueError('Повтор ID темы или несовместимая дисциплина.')
            position = row.get('position', len(topic_rows))
            if type(position) is not int or position < 0:
                raise ValueError('Порядок темы должен быть неотрицательным целым числом.')
            topic_rows.append((key, subject, text(row['title'], 500), position))
            topic_map[key] = subject
            batch_topics.add(key)
        for row in materials:
            key, topic, kind = ident(row['id']), row['topic_id'], row['kind']
            if key in batch_materials or topic not in topic_map or kind not in ('theory', 'practice'):
                raise ValueError('Некорректный материал, тема или повтор ID.')
            if key in material_map and material_map[key] != (topic, kind):
                raise ValueError('Нельзя переносить существующий ID в другую тему / тип.')
            number = row['number']
            if type(number) is not int or number < 1:
                raise ValueError('Номер материала должен быть положительным целым числом.')
            material_rows.append((key, topic, kind, number, text(row['title'], 500),
                                  text(row['question'], 20000), text(row.get('main', ''), empty=True),
                                  text(row.get('explanation', ''), empty=True), text(row.get('source', ''), 2000, True)))
            requires = row.get('requires', [])
            if not isinstance(requires, list) or (kind == 'theory' and requires):
                raise ValueError('Связи с теорией указываются списком только для практики.')
            dependencies.extend((key, ident(target)) for target in requires)
            material_map[key] = (topic, kind)
            batch_materials.add(key)
        for practice, theory in dependencies:
            if theory not in material_map or material_map[theory][1] != 'theory':
                raise ValueError('Связанный теоретический билет не найден.')
        with self.db:
            topic_count = self.db.total_changes
            self.db.executemany('INSERT OR IGNORE INTO topics VALUES (?,?,?,?)', topic_rows)
            self.db.executemany('''INSERT OR IGNORE INTO materials(id,topic_id,kind,number,title,question,main,explanation,source)
                VALUES (?,?,?,?,?,?,?,?,?)''', material_rows)
            # Full outlines may arrive before their texts. Fill only empty content, never overwrite a user's text.
            for row in material_rows:
                for field, index in (('main', 6), ('explanation', 7), ('source', 8)):
                    if row[index]:
                        self.db.execute(f"UPDATE materials SET {field}=? WHERE id=? AND {field}=''", (row[index], row[0]))
            # Reimport does not rewrite content, mastery, or links of existing materials.
            self.db.executemany('INSERT OR IGNORE INTO dependencies VALUES (?,?)',
                                [(a, b) for a, b in dependencies if a not in existing_materials])
            changes = self.db.total_changes - topic_count
        return changes

    def backup(self, path):
        with closing(sqlite3.connect(path)) as target:
            self.db.backup(target)

    def export(self):
        data = self.snapshot()
        return {'format': 'studyqueues-learning-history-1', 'exported_at': stamp(), **data,
                'events': [dict(r) for r in self.db.execute('SELECT * FROM events ORDER BY id')]}
