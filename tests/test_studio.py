from datetime import datetime, timedelta, timezone
import json

import pytest

from studyqueues.learning_store import LearningStore
from studyqueues.studio_store import StudioStore
from studyqueues.studio_service import StudioService


class Clock:
    seconds=0
    def clock(self):return self.seconds
    def now(self):return datetime(2026,11,14,tzinfo=timezone.utc)+timedelta(seconds=self.seconds)
    def advance(self,n=1):self.seconds+=n


def test_migration_preserves_existing_learning_database(tmp_path):
    old=LearningStore(tmp_path)
    package=json.loads((__import__('pathlib').Path(__file__).parents[1]/'studyqueues/learning_web/demo.json').read_text(encoding='utf-8'))
    old.import_package(package)
    old.set_status('demo-limit',2,True)
    old.save_check('check1','demo-limit','wrong','Не вспомнил условие')
    before=old.snapshot();old.close()
    store=StudioStore(tmp_path)
    assert store.snapshot()['materials']==before['materials']
    assert store.state()['attempts'][0]['note']=='Не вспомнил условие'
    assert (tmp_path/'before-studio-v2.sqlite3').exists()
    store.close()
    # The old learning entry must not silently downgrade the schema.
    old=LearningStore(tmp_path)
    assert old.db.execute('PRAGMA user_version').fetchone()[0]==2
    old.close()


def test_work_segments_pause_parallel_meditation_and_restore(tmp_path):
    store=StudioStore(tmp_path);clock=Clock()
    store.save_changes({'tasks':[{'id':'a','title':'A','done':False},{'id':'b','title':'B','done':False}],'selectedTask':'a'})
    service=StudioService(store,clock.clock,clock.now)
    service.command('start',{'kind':'work'})
    clock.advance(3);service.tick()
    store.save_changes({'selectedTask':'b'});service.select_task()
    clock.advance(2);service.tick()
    service.command('start',{'kind':'meditation'})
    assert service.clocks['work'][0].running
    clock.advance(2);service.tick();service.close()
    restored=StudioService(store,clock.clock,clock.now)
    assert not restored.clocks['work'][0].running
    assert not restored.clocks['meditation'][0].running
    clock.advance(300)
    assert restored.timers()['work']['elapsed']==7
    result=restored.command('finish',{'kind':'work'})
    assert [(p['task'],p['seconds']) for p in result['segments']]==[('a',3),('b',4)]
    assert restored.command('finish',{'kind':'work'}) is None
    assert len(store.history())==1
    store.close()


def test_validation_does_not_partially_write(tmp_path):
    store=StudioStore(tmp_path)
    with pytest.raises(ValueError):
        store.save_changes({'tasks':[{'id':'a','title':'Good','done':False}],'marks':{'missing':{'level':2,'secured':True}}})
    assert store.state()['tasks']==[]
    store.close()


def test_saving_draft_skips_history(tmp_path):
    store = StudioStore(tmp_path)
    clock = Clock()
    service = StudioService(store, clock.clock, clock.now)
    service.command('start', {'kind': 'study', 'attrs': {'subject': 'math'}})
    clock.advance(5)
    event = service.command('finish', {'kind': 'study'})
    store.correct(event['id'], 2, 'Перерыв')
    assert store.history()[0]['seconds'] == store.history(event_id=event['id'])[0]['seconds'] == 3

    queries = []
    store.db.set_trace_callback(queries.append)
    store.save_changes({'formDrafts': {'work': {'title': 'Мой черновик'}}})
    store.db.set_trace_callback(None)
    assert all('sessions' not in query and 'studio_journal' not in query for query in queries)
    store.close()


def test_limit_correction_history_delete_and_undo(tmp_path):
    store=StudioStore(tmp_path);clock=Clock();service=StudioService(store,clock.clock,clock.now)
    service.command('start',{'kind':'study','attrs':{'subject':'math'}})
    clock.advance(3);service.tick()
    service.command('correct',{'kind':'study','seconds':5999})
    clock.advance(2);service.tick()
    assert service.timers()['study']['elapsed']==6000
    assert service.timers()['study']['since'] is None
    service.command('extend',{'kind':'study','minutes':15})
    assert service.timers()['study']['since'] is not None
    event=service.command('finish',{'kind':'study'})
    store.save_changes({'sessions':[]})
    assert store.history()==[]
    store.save_changes({'sessions':[event]})
    assert store.history()[0]['seconds']==6000
    assert store.db.execute('SELECT COUNT(*) FROM sessions').fetchone()[0]==1
    store.close()


def test_sleep_and_mode_switch(tmp_path):
    store=StudioStore(tmp_path);clock=Clock();service=StudioService(store,clock.clock,clock.now)
    service.command('start',{'kind':'work'})
    clock.advance(20);service.tick()
    assert service.timers()['work']['elapsed']==0
    assert service.timers()['work']['since'] is None
    service.command('start',{'kind':'work'})
    with pytest.raises(ValueError):service.command('start',{'kind':'study','attrs':{'subject':'math'}})
    service.command('start',{'kind':'study','switch':True,'attrs':{'subject':'math'}})
    assert service.timers()['work']['since'] is None
    assert service.timers()['study']['since'] is not None
    store.close()


def test_restore_validates_copy_and_keeps_original_profile(tmp_path):
    from types import SimpleNamespace
    from studyqueues.studio_backup import prepare_restore, replace_database
    source=StudioStore(tmp_path/'source')
    source.save_changes({'tasks':[{'id':'restored','title':'Из копии','done':False}]})
    source.backup(tmp_path/'copy.sqlite3');source.close()
    current=StudioStore(tmp_path/'current')
    current.save_changes({'tasks':[{'id':'current','title':'До замены','done':False}]})
    window=SimpleNamespace(store=current,service=StudioService(current))
    staged=tmp_path/'staged';staged.mkdir()
    assert prepare_restore(tmp_path/'copy.sqlite3',staged)['tasks']==1
    before=replace_database(window,staged)
    assert before.is_file()
    assert window.store.state()['tasks'][0]['id']=='restored'
    with __import__('sqlite3').connect(before) as backup:
        assert backup.execute('SELECT id FROM studio_tasks').fetchone()[0]=='current'
    window.store.close()
