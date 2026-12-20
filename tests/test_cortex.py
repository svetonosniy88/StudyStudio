from datetime import datetime
from hashlib import sha256
import sqlite3

import pytest

from cortex.clock import Focus, duration, redistribute, workday
from cortex.storage import Store, open_profile, shift, snapshot
from cortex.study import PILOT, PARENTS, exercises, export_text
from studyqueues.studio_store import StudioStore, work_coefficient


DAY = '2026-12-16'
NOW = datetime(2026,12,16,11,45)


@pytest.fixture()
def store(tmp_path):
    s = Store(tmp_path,DAY,True)
    yield s
    s.close()


def test_import_makes_independent_consistent_copy(tmp_path,monkeypatch):
    legacy = StudioStore(tmp_path/'studio')
    with legacy.db:
        legacy.put_pref('legacy','keep')
    original = legacy.path
    monkeypatch.setattr('cortex.storage.source_file',lambda:original)
    copied = open_profile(tmp_path/'profile',DAY)
    assert copied.pref('legacy')=='keep'
    with copied.db:
        copied.put_pref('legacy','changed')
    assert legacy.pref('legacy')=='keep'
    copied.close()
    legacy.close()
    before = sha256(original.read_bytes()).digest()
    with pytest.raises(ValueError):
        open_profile(original.parent,DAY)
    profile = open_profile(tmp_path/'profile',DAY)
    assert profile.pref('legacy')=='changed'
    profile.close()
    assert before==sha256(original.read_bytes()).digest()
    with pytest.raises(FileExistsError):
        snapshot(original,tmp_path/'profile'/'learning.sqlite3')


def test_malformed_snapshot_not_published(tmp_path):
    source = tmp_path/'not-sqlite'
    source.write_text('broken')
    with pytest.raises(sqlite3.DatabaseError):
        snapshot(source,tmp_path/'copy')
    assert not (tmp_path/'copy').exists()


def test_timer_by_subject_pause_grace_overtime():
    n = 0
    f = Focus(monotonic=lambda:n)
    def advance(seconds):
        nonlocal n
        for _ in range(seconds):
            n += 1
            f.tick()
    f.start(NOW,50)
    advance(20)
    f.choose('math')
    advance(2300)
    f.choose('')
    advance(100)
    f.pause()
    advance(900)
    assert f.elapsed==2420
    f.start(NOW,80)
    advance(230)
    assert f.state['parts']=={'':50,'math':2600}
    f.choose('prob')
    advance(400)
    f.choose('math')
    advance(15)
    assert f.elapsed==3065 and f.state['limit']==3000 and f.running
    f.correct(1800)
    assert sum(f.state['parts'].values())==1800
    assert f.state['parts']['prob']==pytest.approx(400*1800/3065,abs=1)
    assert f.record(3.5,NOW)['kind']=='study'
    f.reset(False)
    assert not f.running and not f.elapsed and not f.state['strict']


def test_workday_score_and_correction():
    assert workday(NOW.replace(hour=3,minute=59))=='2026-12-15'
    assert workday(NOW.replace(hour=4,minute=0))==DAY
    assert duration('33:40')==2020
    with pytest.raises(ValueError):
        duration('17:60')
    assert redistribute({},120)=={'':120}
    assert [work_coefficient(v) for v in [1,2,3,3.5,4,5]]==[.5,.8,1,1.2,1.4,2]


def test_stop_repetition_preserves_completed_days(store):
    with store.db:
        root=store.task(dict(title='Проверить почту',day=DAY,repeat='1',main=False))
    store.plan(DAY,DAY,7)
    with store.db:
        store.task(dict(id=root['id']+'_'+shift(DAY,1),status='done'))
        store.task(dict(id=root['id'],repeat=''))
    store.plan(DAY,DAY,7)
    assert [t['status'] for t in store.rows('task') if t['title']==root['title']]==['plan','done']


def test_daily_tasks_and_manual_retry(store):
    future = shift(DAY,6)
    with store.db:
        first=store.task(dict(day=DAY,title='Зачёт',due=future,at='19:30'))
        store.task(dict(id=first['id'],day=future,failed=True))
    old = next(t for t in store.rows('task',DAY,DAY) if t['title']=='Зачёт')
    assert old['status']=='failed' and not old['due']
    assert store.one('task',first['id'])['status']=='plan'
    with store.db:
        store.task(dict(id=first['id'],status='done'))
    assert store.one('task',old['id'])['status']=='failed'
    assert not any(t['id']==first['id'] for t in store.plan(DAY,DAY,7)['due'])


def test_seven_day_window_and_recurring_tasks(store):
    with store.db:
        store.task(dict(title='Уборка',day=DAY,repeat='c1100',main=False))
    result=store.plan(DAY,DAY,7)
    assert result['cards'][2]['day']==DAY
    assert result['cards'][0]['day']==shift(DAY,-2)
    assert result['cards'][-1]['day']==shift(DAY,4)
    store.plan(DAY,DAY,7)
    days=[t['day'] for t in store.rows('task') if t['title']=='Уборка']
    assert days==[DAY,shift(DAY,1),shift(DAY,4)]


def test_overdue_deadlines_do_not_displace_upcoming_ones(store):
    with store.db:
        older = store.task(dict(title='Старый срок', day=DAY, due=shift(DAY,-3)))
        recent = store.task(dict(title='Вчерашний срок', day=DAY, due=shift(DAY,-1)))
        today = store.task(dict(title='Сдать сегодня', day=DAY, due=DAY))
        store.task(dict(title='Закрытый срок', day=DAY, due=shift(DAY,-2), status='done'))
    plan = store.plan(DAY,DAY,7)

    assert [task['id'] for task in plan['overdue']] == [older['id'],recent['id']]
    assert [task['due'] for task in plan['due'][:4]] == [DAY,shift(DAY,1),shift(DAY,3),shift(DAY,5)]
    assert plan['due'][0]['id'] == today['id']
    assert store.one('task',recent['id'])['status'] == 'plan'


def test_worklog_edit_undo_and_transfer(store,tmp_path):
    original=store.statistics(DAY,DAY)['ws']
    with store.db:
        store.log(dict(day=DAY,minutes='20',density='4,5',subject='prob'))
    assert store.statistics(DAY,DAY)['ws']==pytest.approx(original+34)
    with store.db:
        store.undo()
    assert store.statistics(DAY,DAY)['ws']==original
    snap=tmp_path/'export.sqlite3'
    store.backup(snap)
    restored=open_profile(tmp_path/'restored',DAY,source=snap)
    assert store.rows('task')==restored.rows('task')
    assert restored.statistics(DAY,DAY)==store.statistics(DAY,DAY)
    restored.close()


def test_project_rollup(store):
    with store.db:
        parent=store.task(dict(day=DAY,title='Проект'))
        child=store.task(dict(day=DAY,title='Этап',parent=parent['id']))
        store.task(dict(id=child['id'],status='done'))
        assert store.one('task',parent['id'])['status']=='done'
        store.task(dict(id=child['id'],status='plan'))
        assert store.one('task',parent['id'])['status']=='plan'


def test_contact_times_and_invalid_task(store):
    plan=store.plan(DAY,DAY,7)
    assert len(plan['agenda'])==3
    for event in plan['agenda']:
        assert event['start']-event['leave']==(0 if event['kind']=='online' else 3600)
    with pytest.raises(ValueError):
        store.task(dict(day=DAY,title='Ошибка',at='24:01'))
    with pytest.raises(ValueError):
        store.task(dict(day=DAY,title='Ошибка',repeat='0'))


def test_edit_parents_and_restore(store, tmp_path):
    key = 'demo-bolzano'
    ticket = store.material(key)
    assert store.parents(ticket) == ['demo-limit']
    with pytest.raises(ValueError, match='Циклическая'):
        store.edit_material(dict(store.material('demo-limit'), parents=[key]))
    with pytest.raises(ValueError):
        store.edit_material(dict(ticket, parents=['demo-limits-practice']))
    with store.db:
        store.edit_material(dict(ticket, parents=[], main='Ручная правка'))
        store.set_status(key, 2, True)
    snap = tmp_path/'edited.sqlite3'
    store.backup(snap)
    restored = open_profile(tmp_path/'restored', DAY, source=snap)
    try:
        item = restored.material(key)
        assert restored.parents(item) == []
        assert item['main'] == 'Ручная правка'
        assert item['status'] == 2 and item['secured']
    finally:
        restored.close()


def test_study_import_skips_user_history(store, tmp_path):
    key = 'demo-limits-practice'
    store.set_status('demo-limit', 2, True)
    with store.db:
        store.put('draft:note'+key, 'Личное')
        store.edit_material(dict(store.material(key), parents=['demo-bolzano']))
    clean = Store(tmp_path/'new', DAY)
    try:
        before = clean.rows('task')
        with clean.db:
            clean.import_catalogue(store.path)
        assert clean.parents(clean.material(key)) == ['demo-bolzano']
        assert clean.material('demo-limit')['status'] == 0
        assert clean.get('draft:note'+key) is None
        assert clean.rows('task') == before
        with pytest.raises(ValueError, match='пустой профиль'):
            clean.import_catalogue(store.path)
    finally:
        clean.close()


def test_study_task_template_and_code(store):
    intro = 'Числа от 1 до 10.\n\n'
    one = '**1.** Напиши код.\n```text\n2. Это вывод программы.\n```'
    two = '**2. Сумма.** Найди сумму.'
    text = intro + one + '\n\n' + two
    assert exercises(text) == [intro + one, intro + two]
    assert exercises('1. А\n3. Б') == ['1. А\n3. Б']
    item = dict(store.material('demo-limits-practice'), main=text,
                explanation='Ответ ![График](data:image/png;base64,QUJD)')
    full = export_text(item, 'Матанализ')
    assert one in full and two in full and 'График' in full and 'base64' not in full
    task = export_text(item, 'Матанализ', 1)
    assert intro + two in task and one not in task and 'Ответ' not in task
    assert task.endswith('Моё решение:\n\n')
    with pytest.raises(ValueError):
        export_text(item, 'Матанализ', -1)


def test_study_pilot_coverage_and_graph():
    assert len(PILOT) == 40
    assert PILOT.keys() <= PARENTS.keys()
    for key, (task, answer) in PILOT.items():
        assert task.strip() and answer.strip()
        pending = PARENTS[key].copy()
        visited = set()
        while pending:
            parent = pending.pop()
            assert parent != key
            if parent not in visited:
                visited.add(parent)
                pending.extend(PARENTS.get(parent, []))
