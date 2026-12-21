from contextlib import closing
from datetime import datetime

import pytest
from PySide6.QtCore import QCoreApplication

from cortex.annotations import annotate
from cortex.bridge import Bridge
from cortex.planning import fitting, timeline
from cortex.storage import Store, TASK, DEFAULTS

DAY = "2026-12-16"


@pytest.fixture
def app(tmp_path):
    qt = QCoreApplication.instance() or QCoreApplication([])
    with closing(Store(tmp_path, DAY, True)) as store:
        bridge = Bridge(store, lambda: datetime(2026, 12, 16, 12, 30))
        bridge.ticker.stop()
        yield bridge
        assert bridge.close() and qt


def test_sweep_atomic(app):
    items = app.data['home']
    ids = [t['id'] for t in items if t['status'] == 'plan'][:3]
    assert not app.act('sweep', dict(ids=ids+['missing'], status='done'))
    assert all(app.store.one('task', key)['status'] == 'plan' for key in ids)
    for status in ('done', 'plan'):
        assert app.act('sweep', dict(ids=ids+ids, status=status))
        assert all(app.store.one('task', key)['status'] == status for key in ids)


def test_schedule_projection_keeps_time_local():
    items = [dict(TASK, kind='event', at='10:30', travel=35, length=60),
             dict(TASK, kind='online', at='11:00', length=60),
             dict(TASK, kind='event', at='13:00', travel=60, status='skip')]
    view = timeline(items, 9*60+15, DEFAULTS)
    assert view['nextLeave'] == 40 and view['nextStart'] == 75
    assert view['gaps'] == [dict(start=555,end=590), dict(start=720,end=1440)]
    assert view['free'] == 755
    assert timeline(items,600,DEFAULTS)['nextLeave'] == -1
    assert timeline([],1439,DEFAULTS)['free'] == 1


def test_fit_estimates_and_fixed_appointments():
    items = [dict(TASK, length=21),dict(TASK, main=False),dict(TASK, length=20),
             dict(TASK, at='14:00',length=5),dict(TASK, length=3,status='done')]
    assert [(t['minutes'],t['estimated']) for t in fitting(items,20,DEFAULTS)] == [(15,True),(20,False)]
    assert not fitting(items,0,DEFAULTS)


def test_linked_task_and_annotation_are_atomic_and_survive_moves(app):
    anchor = dict(ticket='demo-limit', tab=0, exercise=0, source=False, offset=6,
                  quote='число', prefix='Пусть ', suffix=' a', note='Почему единственный?')
    task = dict(day=DAY, title='', block='pm', anchor=anchor, newBookmark=True)
    assert not app.act('task',task)
    assert not app.query('marks',{'id':'demo-limit'})
    task.update(title='Вернуться к доказательству')
    assert app.act('task',task)
    saved = app.store.search_tasks(task['title'])[0]
    mark, = app.query('marks',{'id':'demo-limit'})
    assert saved['anchor']==mark and saved['block']=='pm'
    assert app.act('task',dict(id=saved['id'],day='2026-12-18'))
    assert app.act('removeBookmark',mark)
    assert app.store.one('task',saved['id'])['anchor']==mark


def test_marks_return_after_reopening_profile(tmp_path):
    qt = QCoreApplication.instance() or QCoreApplication([])
    with closing(Store(tmp_path, DAY, True)) as store:
        b = Bridge(store, lambda: datetime(2026, 12, 16, 12, 30))
        anchor = dict(ticket='demo-limit', tab=1, exercise=0, source=False, offset=9,
                      quote='окрестность', prefix='узкую ', suffix=' точки', note='Повторить')
        assert b.act('task', dict(day=DAY,title='Вечерний разбор',anchor=anchor,newBookmark=True))
        assert b.close()
    with closing(Store(tmp_path, DAY)) as store:
        task, = store.search_tasks('Вечерний разбор')
        assert store.get('marks:demo-limit') == [task['anchor']]
        assert qt


def test_departure_pauses_only_at_the_actual_time(app):
    app.now = lambda: datetime(2026,12,16,12,25)
    assert app.act('toggle',{})
    app.tick()
    assert app.clock['running']
    app.now = lambda: datetime(2026,12,16,12,30)
    app.tick()
    assert not app.clock['running']


def test_confidence_is_optional_and_never_changes_grade(app):
    for grade, flag in [('wrong',True),('correct',True),('wrong',False)]:
        assert app.act('grade',dict(id='demo-limit',grade=grade,note='текст',confident=flag))
    checks = app.query('ticket',{'id':'demo-limit'})['checks']
    assert [c['grade'] for c in checks if c['confident']] == ['wrong']
    assert all(c['note']=='текст' for c in checks)


def test_term_markup_is_not_nested():
    html = '<pre>дисперсия</pre><a href="x">дисперсия</a>По неравенству треугольника'
    result = annotate(html)
    assert result.count('term:') == 1 and 'term:triangle' in result
    assert annotate(result)==result


def test_remove_generated_item_does_not_recreate(app):
    assert app.act('task',dict(day=DAY,title='Зарядка',repeat='1'))
    task = app.store.search_tasks('Зарядка','2026-12-17')[0]
    assert app.act('deleteTask',{'id':task['id']})
    assert not app.store.one('task',task['id'],missing_ok=True)
