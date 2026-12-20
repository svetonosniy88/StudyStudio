"""A focus session has one elapsed time, partitioned by subject, never by task."""
from datetime import timedelta
import math
import time
from uuid import uuid4

from cortex.data.studio_store import work_coefficient


def workday(now):
    return (now - timedelta(hours=4)).date().isoformat()


def redistribute(parts, seconds):
    """Preserve proportions and exact integral total, including the rounding residual."""
    total = sum(parts.values())
    if not total:
        return {'': seconds}
    result = {}
    seen = allocated = 0
    for subject, value in parts.items():
        seen += value
        rounded = round(seen * seconds / total)
        result[subject] = rounded - allocated
        allocated = rounded
    return result


class Focus:
    def __init__(self, state=None, monotonic=time.monotonic):
        self.time = monotonic
        self.last = monotonic()
        self.running = False
        self.selected = ''
        self.state = state or dict(strict=True, parts={}, subject='', grace=0,
                                   start='', limit=0, notified=False, tasks=[])
        if self.state['subject'] and not self.state['grace']:
            self.state['grace'] = 300

    @property
    def elapsed(self):
        return sum(self.state['parts'].values())

    def credit(self, count):
        self.state['worked'] = self.state.get('worked',0) + count
        parts = self.state['parts']
        key = self.state['subject']
        parts[key] = parts.get(key, 0) + count

    def tick(self):
        if not self.running:
            return False
        delta = int(self.time() - self.last)
        if delta > 15:  # suspend / prolonged loss of the GUI event loop
            self.running = False
            return True
        if delta < 1:
            return False
        self.last += delta
        s = self.state
        if s['grace']:
            amount = min(s['grace'], delta)
            self.credit(amount)
            s['grace'] -= amount
            delta -= amount
            if not s['grace']:
                s['subject'] = ''
        if delta:
            self.credit(delta)
        return True

    def choose(self, subject):
        self.tick()
        s = self.state
        if subject:
            s.update(subject=subject, grace=0)
        elif self.selected and s['subject']:
            s['grace'] = 300
        self.selected = subject

    def start(self, now, minutes):
        if not self.state['start']:
            self.state.update(start=now.isoformat(), day=workday(now), limit=minutes*60)
        if not self.running:
            self.last = self.time()
            self.running = True

    def pause(self):
        self.tick()
        self.running = False

    def correct(self, seconds):
        if not self.state['start'] or not 0 <= seconds <= 86400*30:
            raise ValueError('Укажите отработанное время в минутах и секундах.')
        self.tick()
        parts = self.state['parts']
        self.state['parts'] = redistribute(parts, seconds) if self.elapsed else {self.state['subject']: seconds}
        self.state['notified'] = seconds >= self.state['limit']

    def record(self, density, now):
        work_coefficient(density)
        s = self.state
        return dict(id=uuid4().hex, day=s['day'], at=now.isoformat(), start=s['start'],
                    kind='study' if s['strict'] else 'work', seconds=self.elapsed, parts=s['parts'],
                    density=density, tasks=s['tasks'], note='')

    def reset(self, strict):
        selected = self.selected
        reminders = {k:self.state[k] for k in ('worked','workDay','remindAt') if k in self.state}
        self.__init__(monotonic=self.time)
        self.state.update(reminders)
        self.state['strict'] = strict
        self.choose(selected)


def duration(text):
    minutes, sep, seconds = str(text).strip().partition(':')
    if not minutes.isdigit() or (sep and (not seconds.isdigit() or int(seconds) >= 60)):
        raise ValueError('Введите минуты или время в формате ММ:СС.')
    value = int(minutes)*60 + int(seconds or 0)
    if value > 86400*30:
        raise ValueError('Слишком большая длительность.')
    return value


def decimal(value, low=1, high=5):
    try:
        n = float(str(value).replace(',', '.'))
    except ValueError:
        n = math.nan
    if not low <= n <= high:
        raise ValueError(f'Требуется число от {low} до {high}.')
    return n
