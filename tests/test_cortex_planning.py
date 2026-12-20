from datetime import date

import pytest

from cortex.planning import forecast, missing_rows, templates
from cortex.storage import DEFAULTS, Store, TASK, shift

MONDAY = '2026-12-21'
SATURDAY = '2026-12-26'


@pytest.fixture
def store(tmp_path):
    db = Store(tmp_path, MONDAY)
    yield db
    db.close()


def test_forecast_accounts_for_estimates_transit_and_closed_tasks():
    rows = [dict(TASK, length=80, status='done'), dict(TASK, main=False),
            dict(TASK, kind='online', at='10:00'), dict(TASK, kind='event', place='А', length=40, at='12:00'),
            dict(TASK, kind='event', travel=0, at='16:00'), dict(TASK, status='skip', length=90),
            dict(TASK, status='failed'), dict(TASK, status='moved')]
    result = forecast(MONDAY, rows, dict(DEFAULTS, places={'А': 25}))
    assert result['main'] == 4 and result['count'] == 5
    assert result['travel'] == 25 and result['explicit'] == 120
    assert result['estimated'] == 105 and result['total'] == 250
    assert result['remaining'] == 170
    assert result['level'] == 3 and result['reason'] == 'Основные задачи'


def test_profile_and_thresholds():
    assert date.fromisoformat(SATURDAY).weekday() == 5
    assert forecast(MONDAY, [], DEFAULTS)['suggested'] == 'Будний день'
    assert forecast(SATURDAY, [], DEFAULTS)['suggested'] == 'Выходной'
    settings = dict(DEFAULTS, dayMinutes=100)
    for minutes, expected in [(49, 1), (50, 2), (79, 2), (80, 3), (100, 3), (101, 4)]:
        result = forecast(SATURDAY, [dict(TASK, length=minutes)], settings)
        assert result['level'] == expected
        if expected >= 3:
            assert result['suggested'] == 'Загруженный день'
    many = forecast(MONDAY, [dict(TASK, main=False, length=1)]*13, DEFAULTS)
    assert many['level'] == 4 and many['reason'] == 'Число дел'


def test_preview_considers_future_repeats_without_materializing(store):
    with store.db:
        store.task(dict(day=MONDAY, title='Пары', kind='event', at='10:00', repeat='1', length=90))
    far = shift(MONDAY, 50)
    candidate = dict(day=far, at='09:30', title='Задача')
    preview = store.preview(candidate)
    assert preview['conflict'] == 'Пересечение · Пары'
    assert preview['total'] == 90 + 60 + 45
    assert 'дорогу' in store.preview(dict(candidate, at='08:45'))['conflict']
    assert not store.preview(dict(candidate, at='08:15'))['conflict']
    assert store.rows('task', far, far) == []
    with store.db:
        task = store.task(candidate)
    assert store.plan(MONDAY, far, 7)['current']['forecast']['total'] == preview['total']
    assert store.preview(dict(task, length=10))['total'] == 160


def test_templates_preserve_work_and_prioritize_agenda(store):
    with store.db:
        store.task(dict(day=MONDAY, title='  холодный    ДУШ ', status='done', main=False, length=5, block='am'))
        main = store.task(dict(day=MONDAY, title='Доклад', length=60))
        for i in range(4):
            store.task(dict(day=MONDAY, title=f'Пункт {i}', main=False, block='am'))
        preview = store.template_preview(MONDAY, templates({})['Будний день'])
        assert preview['add'] == 5 and preview['skipped'] == 1
        assert store.apply_template(MONDAY, 'Будний день') == 5
        assert store.apply_template(MONDAY, 'Будний день') == 0
    plan = store.plan(MONDAY, MONDAY, 7)
    for field in ('total', 'estimated', 'count', 'main', 'remaining', 'level'):
        assert plan['current']['forecast'][field] == preview['forecast'][field]
    assert plan['current']['forecast']['details'][0]['id'] == main['id']
    assert plan['current']['items'][0]['status'] == 'done'
    assert plan['current']['items'][-1]['title'] == 'Отбой до 22:00'
    assert plan['current']['highlights'][0]['id'] == main['id']
    assert plan['applied'] == 'Будний день'
    tomorrow = shift(MONDAY, 1)
    assert store.plan(tomorrow, tomorrow, 7)['carry'] == [main]


def test_old_templates_and_custom_schedule(store):
    with store.db:
        store.put('templates', {'Старый': ['Зарядка', 'Зарядка']})
        store.task(dict(day=SATURDAY, title='Зарядка', status='skip'))
        assert store.apply_template(SATURDAY, 'Старый') == 1
        assert store.apply_template(SATURDAY, 'Старый') == 0
        store.save_template('Код', [dict(title='Практика', length='75', at='10:00', main=True,
                                          subject='sdia', due=MONDAY, repeat='1', note='Разово')])
        assert store.apply_template(SATURDAY, 'Код') == 1
    saved = store.day_items(SATURDAY)[0]
    assert saved['title'] == 'Практика' and saved['main'] and saved['length'] == 75
    assert saved['at'] == '10:00' and saved['subject'] == 'sdia'
    assert not saved['note'] and not saved['repeat'] and not saved['due']
    assert missing_rows([saved], [dict(saved, kind='event')]) == [saved]
    assert store.template_preview(SATURDAY, [dict(title='Выход', at='11:00')])['conflict']
    with pytest.raises(ValueError):
        store.save_template('Ошибка', [dict(title='Выход', at='24:00')])
    assert 'Ошибка' not in store.get('templates')
