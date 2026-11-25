from datetime import datetime, timedelta
import json
import sqlite3

import pytest

from studyqueues.studio_store import StudioStore, local_day, work_coefficient
from studyqueues.studio_service import StudioService
from studyqueues.studio_backup import prepare_restore


def journal():
    return {'days': {'2026-11-21': {'sleep': 4, 'progress': '3', 'bedtime': '23:40', 'wake': '07:30',
        'text': '**Размышления**', 'tasks': [
            {'id': 'first', 'title': 'Задача', 'done': True, 'templateId': 'template-first'},
            {'id': 'line', 'kind': 'separator'},
        ]}}, 'weeks': {'2026-11-16': {'text': 'Неделя'}},
        'template': [{'id': 'template-first', 'title': 'Задача', 'done': False}, {'id': 'template-line', 'kind': 'separator'}]}


def manual():
    return {'id': 'manual-one', 'kind': 'manual', 'at': '2026-11-21T12:00:00+03:00',
            'journalDate': '2026-11-21', 'seconds': 1800, 'density': 3.7, 'label': 'Вождение'}


def test_journal_and_manual_session_survive_reload_and_backup(tmp_path):
    store=StudioStore(tmp_path/'source')
    store.save_changes({'journal':journal(), 'sessions':[manual()], 'diaryDrafts':{'day:2026-11-21':'Не закончено'}})
    store.backup(tmp_path/'copy.sqlite3')
    store.close()
    store=StudioStore(tmp_path/'source')
    assert store.state()['journal']==journal()
    assert store.state()['diaryDrafts']['day:2026-11-21']=='Не закончено'
    assert store.state()['tasks']==[]
    event=store.history()[0]
    assert event['workScore']==pytest.approx(38.4)
    assert event['journalDate']=='2026-11-21'
    store.close()
    staged=tmp_path/'staged';staged.mkdir()
    assert prepare_restore(tmp_path/'copy.sqlite3',staged)['sessions']==1
    restored=StudioStore(staged)
    assert restored.state()['journal']==journal()
    assert restored.history()[0]['workScore']==pytest.approx(38.4)
    restored.close()


def test_migrate_v2_keeps_running_session_and_existing_data(tmp_path):
    store=StudioStore(tmp_path)
    store.save_changes({'tasks':[{'id':'existing','title':'До обновления','done':False}]})
    service=StudioService(store)
    service.command('start',{'kind':'work'})
    service.close()
    session_id=service.timers()['work']['id']
    with store.db:
        store.db.execute('DROP TABLE studio_diary_days')
        store.db.execute('DROP TABLE studio_diary_weeks')
        store.db.execute('PRAGMA user_version=2')
    store.close()
    upgraded=StudioStore(tmp_path)
    assert upgraded.state()['tasks'][0]['id']=='existing'
    assert upgraded.state()['journal']=={'days':{},'weeks':{},'template':[]}
    assert StudioService(upgraded).timers()['work']['id']==session_id
    with sqlite3.connect(tmp_path/'before-studio-v3.sqlite3') as copy:
        assert copy.execute('PRAGMA user_version').fetchone()[0]==2
        assert copy.execute('SELECT id FROM studio_tasks').fetchone()[0]=='existing'
    upgraded.close()


@pytest.mark.parametrize('field,value', [('progress',3.7),('sleep',True),('wake','24:10'),('bedtime','1:00')])
def test_invalid_day_cannot_partially_save_other_domains(tmp_path,field,value):
    store=StudioStore(tmp_path);value_journal=journal();value_journal['days']['2026-11-21'][field]=value
    with pytest.raises(ValueError):
        store.save_changes({'journal':value_journal, 'tasks':[{'id':'a','title':'Не сохранять','done':False}]})
    assert store.state()['tasks']==[]
    assert not store.state()['journal']['days']
    store.close()


def test_session_edit_delete_undo_and_invalid_density(tmp_path):
    store=StudioStore(tmp_path)
    store.save_changes({'sessions':[manual()]})
    event=store.history()[0]
    event.update(seconds=600,density=4.2,journalDate='2026-11-20')
    store.save_changes({'sessions':[event]})
    assert store.history()[0]['workScore']==pytest.approx(15.2)
    store.save_changes({'sessions':[]})
    assert not store.history()
    store.save_changes({'sessions':[event]})
    assert store.history()[0]['density']==4.2
    assert store.db.execute('SELECT COUNT(*) FROM studio_activity').fetchone()[0]==1
    event['density']=6
    with pytest.raises(ValueError):store.save_changes({'sessions':[event]})
    assert store.history()[0]['density']==4.2
    with pytest.raises(ValueError):
        store.save_changes({'sessions':[{**manual(),'id':'forged','kind':'study'}]})
    assert len(store.history())==1
    store.close()


def test_midnight_start_day_pause_and_completed_tasks_summary(tmp_path):
    start=datetime.now().astimezone().replace(hour=23,minute=59,second=50,microsecond=0)
    class Clock:
        seconds=0
        def now(self):return start+timedelta(seconds=self.seconds)
        def clock(self):return self.seconds
    clock=Clock();store=StudioStore(tmp_path)
    tasks=[{'id':'old','title':'Ранее','done':True},{'id':'new','title':'Сегодня','done':False}]
    store.save_changes({'tasks':tasks,'selectedTask':'new'})
    service=StudioService(store,clock.clock,clock.now)
    service.command('start',{'kind':'work'})
    clock.seconds+=6;service.tick();service.command('pause',{'kind':'work'})
    clock.seconds+=60;service.command('start',{'kind':'work'})
    tasks[1]['done']=True;store.save_changes({'tasks':tasks})
    clock.seconds+=6;event=service.command('finish',{'kind':'work'})
    assert event['journalDate']==local_day(start.isoformat())
    assert local_day(event['at'])!=event['journalDate']
    assert event['seconds']==12
    assert event['density']==3 and event['workScore']==pytest.approx(.2)
    assert event['completedTasks']==1
    store.save_changes({'sessions':[{**event,'density':4}]})
    assert store.history()[0]['completedTasks']==1
    service.command('start',{'kind':'meditation'});clock.seconds+=2
    meditation=service.command('finish',{'kind':'meditation'})
    assert 'density' not in meditation and 'workScore' not in meditation
    store.close()


def test_study_summary_counts_only_own_checks_and_marked_materials(tmp_path):
    from pathlib import Path
    store=StudioStore(tmp_path)
    store.import_package(json.loads((Path(__file__).parents[1]/'studyqueues/learning_web/demo.json').read_text(encoding='utf-8')))
    service=StudioService(store)
    service.command('start',{'kind':'study','attrs':{'subject':'math'}})
    store.save_changes({'marks':{'demo-limit':{'level':1,'secured':False}},'attempts':[
        {'id':'my-check','at':datetime.now().astimezone().isoformat(),'material':'demo-limit','grade':0,'note':''}]})
    event=service.command('finish',{'kind':'study'})
    assert event['checks']==1 and event['markedMaterials']==1
    store.save_changes({'sessions':[{**event,'density':3.7}]})
    assert store.history()[0]['checks']==1
    store.close()


def test_save_cannot_hide_a_session_the_browser_has_not_received(tmp_path):
    store=StudioStore(tmp_path)
    store.save_changes({'sessions':[manual()]})
    # Another clock has completed since the browser last received its snapshot.
    service=StudioService(store)
    service.command('start',{'kind':'meditation'})
    meditation=service.command('finish',{'kind':'meditation'})
    store.save_changes({'sessions':[]},known_sessions=['manual-one'])
    assert [event['id'] for event in store.history()]==[meditation['id']]
    store.close()


@pytest.mark.parametrize('density,coefficient',[(1,.5),(2,.8),(3,1),(3.7,1.28),(4,1.4),(5,2)])
def test_work_score_scale(density,coefficient):
    assert work_coefficient(density)==pytest.approx(coefficient)
