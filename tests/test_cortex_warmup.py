from datetime import datetime, timedelta

import pytest
from PySide6.QtCore import QCoreApplication

from cortex import warmup
from cortex.bridge import Bridge
from cortex.storage import Store


def test_existing_list_and_custom_times():
    assert warmup.parse(' A \n \nБ | 15\r\n A') == [
        dict(title='A',seconds=30), dict(title='Б',seconds=15), dict(title='A',seconds=30)]


@pytest.mark.parametrize('text',['', ' | 30', 'Test | 0', 'Test | 3601', 'Test | 1.5'])
def test_invalid_list(text):
    with pytest.raises(ValueError):
        warmup.parse(text)


def test_manual_wait_and_early_finish():
    state = warmup.begin(warmup.parse('A|10\nB|25'), False, 0)
    assert warmup.advance(state,100) is None
    assert state['index']==0 and state['elapsed']==10
    assert not warmup.control(state,'next',101)
    assert not warmup.control(state,'pause',107)
    assert warmup.view(state,250)['left']==19
    assert warmup.control(state,'next',250)
    assert state['elapsed']==16


def test_late_tick_skips_elapsed_steps_only_once():
    state = warmup.begin(warmup.parse('A|5\nB|5\nC|5'), True, 100)
    assert warmup.advance(state,111) is None
    assert state['index']==2 and warmup.view(state,111)['left']==4
    assert warmup.advance(state,700)==115
    assert state['elapsed']==15
    assert warmup.advance(state,701) is None


def test_restart_and_late_command(tmp_path):
    app = QCoreApplication.instance() or QCoreApplication([])
    day = '2026-12-16'
    now = datetime.fromisoformat(day+'T11:45:00')
    store = Store(tmp_path,day,True)
    bridge = Bridge(store,lambda:now)
    try:
        assert bridge.act('toggle',{})
        bridge.write('exercises','First | 0')
        assert not bridge.act('rest',dict(kind='exercise'))
        assert bridge.clock['running']
        bridge.write('exercises','First | 15\nSecond | 10')
        assert bridge.act('rest',dict(kind='exercise'))
        assert not bridge.clock['running']
        now+=timedelta(seconds=7)
    finally:
        bridge.close()
        store.close()
    now+=timedelta(hours=1)
    store = Store(tmp_path,day,False)
    bridge = Bridge(store,lambda:now)
    try:
        assert bridge.clock['warmup']['paused'] and bridge.clock['warmup']['left']==8
        assert bridge.act('warmup',dict(command='resume',index=0))
        now+=timedelta(seconds=8)
        assert bridge.act('warmup',dict(command='next',index=0))
        assert bridge.clock['warmup']['index']==1 and bridge.clock['warmup']['left']==10
        now+=timedelta(seconds=20)
        bridge.tick()
        bridge.tick()
        assert not bridge.clock['rest'] and not bridge.clock['running']
        logs = [v for v in store.statistics(day,day)['logs'] if v['kind']=='exercise']
        assert len(logs)==1 and logs[0]['seconds']==25 and logs[0]['score']==0
        assert logs[0]['at']==(now-timedelta(seconds=10)).isoformat()
        assert store.get('rest') is None
    finally:
        bridge.close()
        store.close()


def test_reminders_track_only_work_and_survive_switches(tmp_path):
    app = QCoreApplication.instance() or QCoreApplication([])
    day = '2026-12-16'
    now = datetime.fromisoformat(day+'T15:00:00')
    store = Store(tmp_path,day,True)
    bridge = Bridge(store,lambda:now)
    clock = 0
    bridge.focus.time = lambda:clock

    def work(seconds):
        nonlocal clock
        while seconds:
            delta = min(seconds,10)
            clock += delta
            seconds -= delta
            bridge.tick()

    def interval(n):
        return bridge.act('settings',dict(store.settings,places='',warmupMinutes=n))

    try:
        assert interval(1)
        assert not interval('1.5')
        assert bridge.act('toggle',{})
        work(35)
        assert bridge.act('finish',dict(density=3))
        clock += 400
        assert bridge.act('toggle',{})
        assert bridge.act('correct',{'value':'45:00'})
        work(24)
        assert bridge.clock['worked']==59 and not bridge.clock['suggest']
        work(1)
        assert bridge.clock['suggest'] and bridge.clock['running']
        assert bridge.act('reminder',dict(action='later'))
        assert bridge.act('toggle',{})
        clock+=2400
        assert bridge.act('toggle',{})
        work(299)
        assert not bridge.clock['suggest']
        work(1)
        assert bridge.clock['suggest']
        assert bridge.act('reminder',dict(action='skip'))
        assert not bridge.clock['suggest'] and bridge.clock['running']
        work(60)
        assert bridge.act('reminder',dict(action='accept'))
        assert not bridge.clock['running'] and not bridge.clock['rest']
        assert bridge.act('rest',dict(kind='exercise'))
        assert bridge.act('return',{})
        assert bridge.clock['worked']==0 and not bridge.clock['running']
        assert bridge.act('toggle',{})
        work(49)
        now+=timedelta(days=1)
        bridge.tick()
        assert bridge.clock['worked']==0
        assert interval(0)
        work(99)
        assert not bridge.clock['suggest']
    finally:
        bridge.close()
        store.close()
