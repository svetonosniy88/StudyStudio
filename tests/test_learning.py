from datetime import datetime, timedelta, timezone
import copy
import json
import sqlite3
from pathlib import Path

import pytest

from studyqueues.learning_store import LearningStore
from studyqueues.learning_service import LearningService


DEMO = Path(__file__).resolve().parents[1] / 'studyqueues/learning_web/demo.json'


@pytest.fixture
def store(tmp_path):
    instance = LearningStore(tmp_path)
    instance.import_package(json.loads(DEMO.read_text(encoding='utf-8')))
    yield instance
    instance.close()


class Clock:
    def __init__(self):
        self.value = 0
        self.base = datetime(2026, 11, 10, 23, 45, tzinfo=timezone(timedelta(hours=3)))

    def mono(self):
        return self.value

    def now(self):
        return self.base + timedelta(seconds=self.value)

    def advance(self, service, seconds):
        for _ in range(int(seconds)):
            self.value += 1
            service.tick()


def service_for(store):
    clock = Clock()
    return LearningService(store, clock.mono, clock.now), clock


def test_new_learning_profile_does_not_touch_legacy_files(tmp_path):
    for name in ('workspace.sqlite3', 'active_session.json', 'settings.json'):
        (tmp_path/name).write_bytes(b'existing legacy content')
    before = {p:p.read_bytes() for p in tmp_path.iterdir()}
    store = LearningStore(tmp_path)
    assert len(store.snapshot()['subjects']) == 4
    assert not store.snapshot()['materials']
    assert not store.active()
    store.close()
    assert all(p.read_bytes()==value for p,value in before.items())


def test_import_atomic_idempotent_and_preserves_user_mastery(store):
    data = json.loads(DEMO.read_text(encoding='utf-8'))
    store.set_status('demo-limit', 2, True)
    before = store.snapshot()
    assert store.import_package(data) == 0
    assert store.snapshot() == before
    bad = copy.deepcopy(data)
    bad['materials'][-1]['requires'] = ['not-a-ticket']
    bad['topics'][0]['id'] = 'new-topic'
    with pytest.raises(ValueError):
        store.import_package(bad)
    assert store.snapshot() == before
    assert store.db.execute('PRAGMA foreign_key_check').fetchall() == []


def test_manual_status_never_follows_checks_and_errors_remain(store):
    store.set_status('demo-limit', 2, True)
    store.save_check('check-1', 'demo-limit', 'wrong', 'Перепутал кванторы')
    store.save_check('check-2', 'demo-limit', 'correct', '')
    assert store.material('demo-limit')['status'] == 2
    assert store.material('demo-limit')['secured'] == 1
    assert len(store.snapshot()['checks']) == 2
    assert store.snapshot()['checks'][1]['note'] == 'Перепутал кванторы'
    store.set_status('demo-limit', 0, False)
    assert len(store.snapshot()['checks']) == 2
    assert len(store.export()['events']) == 2


def test_check_idempotence_and_atomic_draft_clear(store):
    store.set_ui('check_draft', {'id':'demo-limit', 'note':'исправить'})
    store.save_check('same', 'demo-limit', 'partial', 'ошибка')
    store.save_check('same', 'demo-limit', 'partial', 'ошибка')
    assert len(store.snapshot()['checks']) == 1
    assert store.ui('check_draft') is None
    with pytest.raises(ValueError):
        store.save_check('same', 'demo-limit', 'wrong', 'другое')
    with pytest.raises(ValueError):
        store.save_check('practice', 'demo-limits-practice', 'wrong', '')


def test_timer_stops_at_limit_and_explicit_extension(store):
    service, clock = service_for(store)
    service.start('math')
    clock.advance(service, 5999)
    clock.value += 1.9
    service.tick()
    assert service.effective() == pytest.approx(6000)
    assert not service.session.running
    assert service.timer_state()['expired']
    clock.value += 500
    service.tick()
    assert service.effective() == 6000
    with pytest.raises(ValueError):
        service.pause()
    service.extend(15)
    assert service.session.running and service.session.planned_seconds == 6900
    clock.advance(service, 30)
    assert service.effective() == 6030


def test_pause_close_restore_and_early_finish(store):
    service, clock = service_for(store)
    service.start('prob')
    ident = service.session.id
    clock.advance(service, 85)
    service.pause()
    clock.value += 400
    service.tick()
    assert service.effective() == 85
    service.close()
    restored = LearningService(store, clock.mono, clock.now)
    assert restored.session.id == ident
    assert not restored.session.running
    clock.value += 999
    restored.tick()
    assert restored.effective() == 85
    assert restored.finish('Закончил раньше') == ident
    assert store.active() is None
    assert LearningService(store).session is None
    assert store.snapshot()['sessions'][0]['note'] == 'Закончил раньше'


def test_correction_preserves_raw_intervals_checks_and_status(store):
    service, clock = service_for(store)
    service.start('math')
    ident = service.session.id
    clock.advance(service, 120)
    store.set_status('demo-limit', 1, False, ident)
    store.save_check('one', 'demo-limit', 'partial', 'Нужна ограниченность', ident)
    original = service.session.to_dict()
    service.correct(ident, 60, 'Перерыв')
    assert not service.session.running
    assert service.effective() == 60
    assert service.session.intervals == original['intervals']
    assert store.material('demo-limit')['status'] == 1
    assert store.snapshot()['checks'][0]['note'] == 'Нужна ограниченность'
    correction = store.snapshot()['corrections'][0]['id']
    store.undo_correction(correction)
    assert service.effective() == 120
    with pytest.raises(ValueError):
        store.undo_correction(correction)
    with pytest.raises(ValueError):
        service.correct(ident, 121, '')


def test_subject_navigation_does_not_change_attribution(store):
    service, clock = service_for(store)
    service.start('math')
    ident = service.session.id
    store.set_ui('navigation', {'view':'catalog','subject':'prob'})
    store.set_status('demo-total', 1, False, ident)
    store.save_check('prob', 'demo-total', 'wrong', '', ident)
    assert store.snapshot()['checks'][0]['session_id'] is None
    assert not store.snapshot()['sessions'][0]['events']
    with pytest.raises(ValueError, match='Завершите'):
        service.start('prob')
    assert service.subject == 'math' and service.session.id == ident


def test_training_range_random_no_duplicates_and_transactional_advance(store):
    service, _ = service_for(store)
    service.begin_training('math', 1, 2)
    queue = store.ui('training')
    assert set(queue['ids']) == {'demo-limit', 'demo-bolzano'}
    assert len(queue['ids']) == len(set(queue['ids']))
    ident = service.session.id
    first = queue['ids'][0]
    service.check({'requestId':'first','id':first,'grade':'correct','training':True})
    assert store.ui('training')['index'] == 1
    service.check({'requestId':'first','id':first,'grade':'correct','training':True})
    assert store.ui('training')['index'] == 1
    assert service.session.id == ident
    with pytest.raises(ValueError):
        service.begin_training('math', 500, 600)


def test_failed_write_keeps_current_session_and_draft(store, monkeypatch):
    service, clock = service_for(store)
    original = store.save_session
    def failure(*args, **kwargs):
        raise sqlite3.OperationalError('database is locked')
    monkeypatch.setattr(store, 'save_session', failure)
    with pytest.raises(sqlite3.Error):
        service.start('math')
    assert service.session is None
    monkeypatch.setattr(store, 'save_session', original)
    service.start('math')
    clock.advance(service, 35)
    monkeypatch.setattr(store, 'save_session', failure)
    with pytest.raises(sqlite3.Error):
        service.finish('note')
    assert service.session.ended_at and not service.session.running
    monkeypatch.setattr(store, 'save_session', original)
    service.finish('note')
    assert service.session is None and store.active() is None
    assert len(store.snapshot()['sessions']) == 1


def test_backup_includes_wal_and_does_not_change_source(store,tmp_path):
    store.set_status('demo-limit',1,True)
    path=tmp_path/'backup.sqlite3'
    store.backup(path)
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT status,secured FROM materials WHERE id='demo-limit'").fetchone()==(1,1)
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'


def test_outline_can_gain_text_without_rewriting_existing_material_or_progress(store):
    package={'format':'studyqueues-learning-1','topics':[], 'materials':[
        {'id':'outline','topic_id':'demo-sequences','kind':'theory','number':3,'title':'Новый билет','question':'Вопрос'}]}
    store.import_package(package)
    store.set_status('outline',1,True)
    package['materials'][0]['main']='Полный ответ с $x^2$'
    store.import_package(package)
    assert store.material('outline')['main']=='Полный ответ с $x^2$'
    assert store.material('outline')['status']==1
    package['materials'][0]['main']='Перезаписанный текст'
    store.import_package(package)
    assert store.material('outline')['main']=='Полный ответ с $x^2$'


def test_late_close_callback_cannot_restore_already_saved_check_draft(store):
    draft={'id':'demo-limit','requestId':'saved','note':'Текст'}
    store.set_ui('check_draft',draft)
    store.save_check('saved','demo-limit','partial','Текст')
    store.set_ui('check_draft',draft)
    assert store.ui('check_draft') is None


def test_undoing_time_correction_does_not_erase_original_intervals(store):
    service,clock=service_for(store)
    service.start('math')
    clock.advance(service,5900)
    correction=service.correct(service.session.id,300,'перерыв')
    service.pause()
    clock.advance(service,400)
    assert service.effective()==6000 and not service.session.running
    before=copy.deepcopy(service.session.intervals)
    store.undo_correction(correction)
    service.tick()
    assert service.effective()==6300
    assert service.session.intervals==before


def test_forced_pause_does_not_resume_already_paused_timer(store):
    service,clock=service_for(store)
    service.start('math')
    clock.advance(service,30)
    service.pause(force=True)
    service.pause(force=True)
    clock.advance(service,50)
    assert service.effective()==30 and not service.session.running
