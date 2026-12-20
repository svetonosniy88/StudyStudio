"""Calendar estimates and reusable daily routines."""
from collections import Counter
from datetime import date

LIMITS = dict(dayMinutes=480, dayMain=5, dayCount=12)
PROFILES = ('Будний день', 'Выходной', 'Загруженный день')
FIELDS = ('title', 'at', 'length', 'main', 'group', 'subject', 'block')


def minutes_for(item, settings):
    if item['length']:
        return int(item['length'])
    if item['kind'] != 'task' or item['at']:
        return 45
    return settings['minutes'] if item['main'] else 15


def travel_for(item, settings):
    if item['kind'] != 'event':
        return 0
    value = item['travel']
    return int(value) if value != '' else settings['places'].get(item['place'], settings['travel'])


def forecast(day, items, settings):
    """Count the full day's commitments, including those already completed."""
    retained = [t for t in items if t['status'] in ('plan', 'done')]
    explicit = estimated = road = remaining = main = 0
    breakdown = []
    for t in retained:
        mins, transit = minutes_for(t, settings), travel_for(t, settings)
        breakdown.append(dict(id=t['id'], title=t['title'], length=mins, travel=transit,
                              estimated=not t['length'], done=t['status']=='done', main=t['main']))
        if t['length']:
            explicit += mins
        else:
            estimated += mins
        road += transit
        main += int(t['main'])
        if t['status'] == 'plan':
            remaining += mins + transit
    total = explicit + estimated + road
    count = len(retained)
    fractions = [total / settings['dayMinutes'], main / settings['dayMain'], count / settings['dayCount']]
    peak = max(fractions)
    reason = ('Время', 'Основные задачи', 'Число дел')[fractions.index(peak)]
    level = 4 if peak > 1 else 3 if peak >= .8 else 2 if peak >= .5 else 1 if peak else 0
    profile = 2 if level >= 3 else int(date.fromisoformat(day).weekday() >= 5)
    return dict(total=total, main=main, count=count, explicit=explicit, estimated=estimated,
                travel=road, remaining=remaining, level=level, ratio=peak, reason=reason,
                label=('Свободно', 'Легко', 'Умеренно', 'Плотно', 'Перегруз')[level],
                suggested=PROFILES[profile],
                details=sorted(breakdown, key=lambda row: -(row['length']+row['travel'])))


def template_row(item):
    if isinstance(item, str):
        item = dict(title=item)
    defaults = dict(title='', at='', length=0, main=False, group='', subject='', block='')
    return {key: item.get(key, defaults[key]) for key in FIELDS}


def templates(saved):
    morning = [('Холодный душ', 5), ('Зарядка', 10), ('Гигиена', 10)]
    evening = [('Уборка', 15), ('Душ и гигиена', 15), ('Отбой до 22:00', 5)]

    def routine(am, pm):
        return [template_row(dict(title=title, length=minutes, block=block))
                for block, entries in [('am', am), ('pm', pm)] for title, minutes in entries]

    result = {
        PROFILES[0]: routine(morning, evening),
        PROFILES[1]: routine(morning, [('Уборка', 30), *evening[1:]]),
        PROFILES[2]: routine(morning, evening[1:]),
    }
    result.update({key: [template_row(row) for row in rows] for key, rows in saved.items()})
    return result


def missing_rows(rows, existing):
    """Match each task once, preserving real duplicates within a template."""
    def name(row):
        return ' '.join(row['title'].casefold().split())

    available = Counter(name(t) for t in existing if t['kind'] == 'task')
    result = []
    for row in rows:
        key = name(row)
        if available[key]:
            available[key] -= 1
        else:
            result.append(row)
    return result


def sort_key(t):
    # A clock time takes priority over an approximate part of day.
    block = t.get('block', '') if not t['at'] else ''
    return ({'am': -1, 'pm': 1}.get(block, 0), t['at'] or '99')


def conflict(candidate, items, settings):
    def interval(t):
        hours, minutes = map(int, t['at'].split(':'))
        start = hours * 60 + minutes
        return start, start + minutes_for(t, settings)

    if not candidate['at'] or candidate['status'] != 'plan':
        return ''
    start, end = interval(candidate)
    road = ''
    for item in items:
        if not item['at'] or item['status'] != 'plan':
            continue
        other_start, other_end = interval(item)
        if start < other_end and other_start < end:
            return 'Пересечение · ' + item['title']
        if item['place'] and item['place'] == candidate['place']:
            continue
        if start-travel_for(candidate, settings) < other_end and other_start-travel_for(item, settings) < end:
            road = 'Может не хватить времени на дорогу · ' + item['title']
    return road
