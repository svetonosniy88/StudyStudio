"""Regression cases for the desktop audit. No writes to a live profile."""
from contextlib import closing
from datetime import datetime, timedelta
import sqlite3

import pytest
from PySide6.QtCore import QCoreApplication

from cortex.bridge import Bridge
from cortex.storage import Store, backup_profile, open_profile, shift


DAY = '2026-12-16'
NOW = datetime.fromisoformat(DAY+'T11:47:28')


@pytest.fixture
def store(tmp_path):
    with closing(Store(tmp_path/'profile',DAY)) as s:
        yield s


@pytest.fixture
def bridge(store):
    app = QCoreApplication.instance() or QCoreApplication([])
    b = Bridge(store,lambda:NOW)
    b.ticker.stop()
    b.focus.time = lambda:0
    yield b
    assert b.close()
    assert app


def test_departure_before_earlier_online_meeting(store):
    with store.db:
        store.task(dict(day=DAY,title='Онлайн',kind='online',at='13:00'))
        store.task(dict(day=DAY,title='Защита',kind='event',at='13:30',travel=60))
        store.task(dict(day=shift(DAY,1),title='Поезд',kind='event',at='00:15',travel=50))
    agenda = store.plan(DAY,DAY,7)['agenda']
    assert [e['title'] for e in agenda] == ['Защита','Онлайн','Поезд']
    assert [e['leaveDay'] for e in agenda] == [DAY]*3


def test_search_pages_subject_and_reindex(store):
    with store.db:
        for i in range(135):
            store.task(dict(day=DAY,title=f'Отчёт {i}',subject='math',note='Сдача'))
    rows = [r for offset in (0,60,120) for r in store.search_tasks('ОТЧЕТ',offset=offset)]
    assert len({r['id'] for r in rows})==len(rows)==135
    assert store.search_tasks('сдача',lo=shift(DAY,1))==[]
    name = store.db.execute("SELECT name FROM subjects WHERE id='math'").fetchone()[0]
    assert len(store.search_tasks(name))==60
    with store.db:
        store.task(dict(id=rows[1]['id'],title='Защита'))
    assert store.search_tasks('защита')[0]['id']==rows[1]['id']
    with pytest.raises(ValueError),store.db:
        store.task(dict(id=rows[1]['id'],title='Сбой'))
        raise ValueError()
    assert not store.search_tasks('сбой')
    assert len(store.search_tasks('защита'))==1


def test_existing_profile_backfills_search(tmp_path):
    with closing(Store(tmp_path,DAY)) as s, s.db:
        t=s.task(dict(day=DAY,title='Чертёж'))
        s.db.execute('DELETE FROM cx_task_search')
    with closing(Store(tmp_path,DAY)) as s:
        assert s.search_tasks('чертеж')==[t]


def test_repeat_edit_keeps_manual_copy_and_removes_stale_link(bridge,store):
    with store.db:
        root=store.task(dict(day=DAY,title='Рутина',repeat='1'))
        store.generate([shift(DAY,1),shift(DAY,2)])
        first,second=[root['id']+'_'+shift(DAY,n) for n in (1,2)]
        store.task(dict(id=first,title='Исключение'))
    assert bridge.act('attach',dict(id=second))
    assert bridge.act('task',dict(id=root['id'],repeat=''))
    assert store.one('task',first)['title']=='Исключение'
    assert store.search_tasks('рутина',lo=shift(DAY,1))==[]
    assert not bridge.clock['tasks'] and not bridge.data['linked']


def test_project_rollup_after_relink(store):
    with store.db:
        a,b=[store.task(dict(day=DAY,title=k)) for k in ('Проект А','Проект Б')]
        for p in (a,b):
            store.task(dict(day=DAY,title='Готово',status='done',parent=p['id']))
        child=store.task(dict(day=DAY,title='Работа',parent=a['id']))
        store.task(dict(id=child['id'],parent=b['id']))
    assert [store.one('task',p['id'])['status'] for p in (a,b)]==['done','plan']


def test_database_busy_keeps_draft_and_rejects_close(bridge,store):
    store.db.execute('PRAGMA busy_timeout=10')
    with closing(sqlite3.connect(store.path)) as other:
        other.execute('BEGIN IMMEDIATE')
        assert not bridge.act('toggle',{})
        assert not bridge.focus.running and not bridge.focus.state['start']
        bridge.write('day'+DAY,'Есть правки')
        assert not bridge.close()
        assert bridge.saving=='error' and bridge.pending and not bridge.closed
    assert bridge.close()
    assert store.get('draft:day'+DAY)=='Есть правки'


def fail_session_write(store,monkeypatch):
    put=store.put
    def fail(key,value):
        if key=='rest':
            raise sqlite3.OperationalError('write failed')
        put(key,value)
    monkeypatch.setattr(store,'put',fail)


def test_interrupted_finish_does_not_duplicate_log(bridge,store,monkeypatch):
    assert bridge.act('toggle',{})
    for seconds in (4,7):
        bridge.focus.time=lambda:seconds
        bridge.tick()
    assert sum(store.get('focus')['parts'].values())==7
    with monkeypatch.context() as m:
        fail_session_write(store,m)
        assert not bridge.act('finish',{'density':3})
    assert bridge.focus.elapsed==7 and bridge.focus.running and not store.rows('log')
    assert bridge.act('finish',{'density':3})
    assert [e['seconds'] for e in store.rows('log')]==[7]


def test_failed_checkpoint_keeps_elapsed_time_on_pause(bridge,store,monkeypatch):
    assert bridge.act('toggle',{})
    bridge.focus.time=lambda:8
    with monkeypatch.context() as m:
        fail_session_write(store,m)
        bridge.tick()
    assert bridge.focus.elapsed==8 and not bridge.focus.running
    assert bridge.close()
    assert sum(store.get('focus')['parts'].values())==8


def test_expired_meditation_can_retry(bridge,store,monkeypatch):
    assert bridge.act('rest',dict(minutes=1,kind='meditation'))
    bridge.now=lambda:NOW+timedelta(seconds=65)
    with monkeypatch.context() as m:
        fail_session_write(store,m)
        bridge.tick()
    assert bridge.rest and not store.rows('log')
    bridge.tick()
    assert bridge.rest is None and [e['seconds'] for e in store.rows('log')]==[60]


def test_backup_includes_partial_fields_and_last_valid_time(bridge,store,tmp_path):
    bridge.metrics(DAY,dict(bedtime='22:10',sleep='4'))
    bridge.flush()
    bridge.metrics(DAY,dict(bedtime='2',sleep='5'))
    assert bridge.act('backup',{})
    target,=(store.directory/'backups').glob('*.sqlite3')
    with pytest.raises(FileExistsError):
        backup_profile(store,target)
    with closing(open_profile(tmp_path/'restore',DAY,source=target)) as restored:
        record=restored.get('days'+DAY)
        assert record['bedtime']=='22:10' and record['sleep']=='5'
        assert restored.get('draft:metrics:'+DAY)['bedtime']=='2'
    bridge.metrics(DAY,dict(bedtime='23:30',sleep='5'))
    bridge.flush()
    assert not store.get('draft:metrics:'+DAY)


def test_invalid_snapshot_not_published(store,monkeypatch,tmp_path):
    monkeypatch.setattr(store,'backup',lambda path:path.write_bytes(b'not a database'))
    target=tmp_path/'failed.sqlite3'
    with pytest.raises(sqlite3.DatabaseError):
        backup_profile(store,target)
    assert not target.exists()


def test_fractional_diary_grades_and_incomplete_draft(bridge, store):
    bridge.metrics(DAY, dict(sleep='4,5', progress='3.25'))
    bridge.flush()
    record = store.get('days'+DAY)
    assert (record['sleep'], record['progress']) == ('4,5', '3.25')
    bridge.metrics(DAY, dict(sleep='5.1', progress='4,'))
    bridge.flush()
    assert store.get('days'+DAY) == record
    assert store.get('draft:metrics:'+DAY)['progress'] == '4,'


def test_editor_estimate_uses_current_settings(bridge, store):
    store.settings.update(minutes=33, places={'Вуз': 47})
    def estimate(**fields):
        return bridge.query('estimate', fields)

    assert estimate(main=True)['length'] == 33
    assert estimate(main=False)['length'] == 15
    assert estimate(at='12:15')['length'] == 45
    assert estimate(kind='event', place='Вуз') == dict(length=45, travel=47)
    assert estimate(kind='online', place='Вуз')['travel'] == 0
