"""Learning commands and durable timer, independent of the HTML view."""
from datetime import datetime, timedelta
import json
import math
import random

from .session import Session
from . import accounting


class LearningService:
    def __init__(self, store, clock=None, now=None):
        self.store = store
        self.session = None
        self.subject = None
        self._clock_args = {}
        if clock is not None:
            self._clock_args['clock'] = clock
        if now is not None:
            self._clock_args['now'] = now
        active = store.active()
        if active:
            self.session = Session.restore(json.loads(active['payload']), **self._clock_args)
            self.subject = active['subject_id']
            if self.session.ended_at:
                store.save_session(self.subject, self.session.to_dict(), False, active['note'])
                self.session = None
            else:
                self.checkpoint()

    def checkpoint(self):
        if self.session:
            try:
                self.store.save_session(self.subject, self.session.to_dict(), not bool(self.session.ended_at))
            except Exception:
                self.session.running = False
                self.session._merge = False
                raise

    def effective(self):
        return max(0, self.session.active_seconds - accounting.duration(self.store.excluded(self.session.id))) if self.session else 0

    def timer_state(self):
        session = self.session
        return None if session is None else dict(id=session.id, subject=self.subject,
            elapsed=self.effective(), limit=session.planned_seconds, running=session.running,
            expired=self.effective() >= session.planned_seconds, ended=bool(session.ended_at))

    def tick(self):
        if not self.session or self.session.ended_at:
            return False
        if not self.session.running:
            self.session.tick()
            return False
        if self.effective() >= self.session.planned_seconds:
            # Undoing a correction may restore earlier time beyond the plan.
            # That history is retained; only newly accumulated overshoot is capped.
            self.session.running = False
            self.session._merge = False
            self.checkpoint()
            return True
        slept = self.session.tick()
        if self.effective() >= self.session.planned_seconds:
            # Stop exactly at the limit, including a late UI tick. No phantom overtime.
            overshoot = self.effective() - self.session.planned_seconds
            if overshoot > 0 and self.session.intervals:
                interval = self.session.intervals[-1]
                take = min(overshoot, interval['seconds'])
                fraction = take / interval['seconds']
                end, start = datetime.fromisoformat(interval['end']), datetime.fromisoformat(interval['start'])
                interval['end'] = (end - (end-start)*fraction).isoformat()
                interval['seconds'] -= take
                self.session.active_seconds -= take
                if interval['seconds'] <= 1e-7:
                    self.session.intervals.pop()
            self.session.running = False
            self.session._merge = False
            self.checkpoint()
            return True
        if slept:
            self.checkpoint()
        return slept

    def start(self, subject):
        if self.session:
            if self.subject != subject:
                raise ValueError('Завершите текущее занятие перед запуском другого предмета. Просматривать материалы можно свободно.')
            return
        if not self.store.db.execute('SELECT 1 FROM subjects WHERE id=?', (subject,)).fetchone():
            raise ValueError('Выберите дисциплину.')
        candidate = Session('university', 'learning:'+subject, 100, **self._clock_args)
        self.store.save_session(subject, candidate.to_dict(), True)
        self.session, self.subject = candidate, subject

    def pause(self, force=False):
        if not self.session or self.session.ended_at:
            return
        if self.session.running or force:
            self.tick()
            self.session.running = False
            self.session._merge = False
        else:
            if self.effective() >= self.session.planned_seconds:
                raise ValueError('Блок завершён. Подведите итоги или выберите +15 / +20 минут.')
            self.session.resume()
        self.checkpoint()

    def extend(self, minutes):
        if not self.session or self.session.ended_at or minutes not in (15, 20):
            raise ValueError('Можно продлить действующее занятие на 15 или 20 минут.')
        self.tick()
        self.session.extend(minutes)
        self.session.resume()
        self.checkpoint()

    def finish(self, note=''):
        if not self.session:
            raise ValueError('Нет текущего занятия.')
        self.tick()
        self.session.finish()
        # Keep the ended object on failure, so retry never adds time or creates another history row.
        self.store.save_session(self.subject, self.session.to_dict(), False, note, clear_finish=True)
        ident = self.session.id
        self.session = None
        self.subject = None
        return ident

    def correct(self, ident, seconds, reason):
        if not isinstance(seconds, (int, float)) or isinstance(seconds, bool) or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError('Введите положительное число минут.')
        if self.session and ident == self.session.id:
            self.tick()
            self.session.running = False
            self.session._merge = False
            self.checkpoint()
        return self.store.correct(ident, seconds, reason)

    def begin_training(self, subject, first, last):
        if type(first) is not int or type(last) is not int or first < 1 or last < first:
            raise ValueError('Укажите диапазон номеров билетов.')
        rows = self.store.db.execute('''SELECT m.id FROM materials m JOIN topics t ON t.id=m.topic_id
            WHERE t.subject_id=? AND m.kind='theory' AND m.number BETWEEN ? AND ? AND m.main<>''
            ORDER BY m.number''', (subject, first, last)).fetchall()
        ids = [row[0] for row in rows]
        if not ids:
            raise ValueError('В диапазоне пока нет билетов с полным ответом.')
        random.SystemRandom().shuffle(ids)
        self.start(subject)
        self.store.set_ui('training', {'subject': subject, 'ids': ids, 'index': 0})

    def check(self, data):
        self.store.save_check(data['requestId'], data['id'], data['grade'], data.get('note', ''),
                              self.session.id if self.session and not self.session.ended_at else None, data.get('training', False))

    def close(self):
        if self.session:
            self.tick()
            self.session.running = False
            self.session._merge = False
            self.checkpoint()

    def snapshot(self):
        return {**self.store.snapshot(), 'timer': self.timer_state()}
