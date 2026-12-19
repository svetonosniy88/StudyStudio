"""Exercise the actual QML window with disposable data and a fixed calendar."""
import os
from pathlib import Path
import sys
import tempfile
from datetime import datetime, timedelta

os.environ.update(QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software',QML_DISABLE_DISK_CACHE='1',QT_SCALE_FACTOR='1')
ROOT = Path(__file__).resolve().parents[1]
if not sys.flags.isolated:
    sys.path.insert(0,str(ROOT))

import shiboken6
from PySide6.QtCore import Qt, QPoint, qInstallMessageHandler
from PySide6.QtWidgets import QApplication
from PySide6.QtQuick import QQuickItem
from PySide6.QtGui import QInputMethodEvent
from PySide6.QtTest import QTest

from cortex.__main__ import Bridge, open_profile, fonts, window

out = ROOT/'local_data/cortex'
out.mkdir(parents=True,exist_ok=True)
errors = []


def messages(kind, context, text):
    if '.qml:' in text or 'failed to load' in text.lower():
        errors.append(text)
        print(text[:400])


qInstallMessageHandler(messages)
app = QApplication([])
fonts()
today = '2026-12-16'
now = datetime(2026,12,16,11,47,28)


def run(directory):
    global now
    store = open_profile(directory,today,demo=True)
    b = Bridge(store,lambda:now)
    e = window(b,True,True)
    w = e.rootObjects()[0]
    w.resize(1536,864)

    def shot(name):
        QTest.mouseMove(w,QPoint(945,66))
        QTest.qWait(385)
        assert w.grabWindow().save(str(out/(name+'.png')))

    def click(x,y):
        QTest.mouseClick(w,Qt.LeftButton,Qt.NoModifier,QPoint(x,y))
        QTest.qWait(85)

    def key(k,ctrl=False):
        QTest.keyClick(w,k,Qt.ControlModifier if ctrl else Qt.NoModifier)
        QTest.qWait(85)

    def go(n):
        key(getattr(Qt,'Key_'+str(n)),True)
        assert w.property('page')==n-1

    try:
        QTest.qWait(1050)
        assert not w.property('boot')
        shot('Today')
        key(Qt.Key_N,True)
        shot('Task')
        event=QInputMethodEvent()
        event.setCommitString('Завершить отчёт по практике')
        app.sendEvent(w.activeFocusItem(),event)
        key(Qt.Key_Return)
        assert not w.property('dialog')
        assert b.data['home'][-1]['title']=='Завершить отчёт по практике'
        click(149,575)
        assert b.data['home'][4]['status']=='done'
        click(194,404)
        assert b.clock['running']
        assert b.act('correct',{'value':'37:00'})
        shot('Active')
        click(552,397)
        assert w.property('dialog')=='Завершить занятие'
        key(Qt.Key_Return)
        assert b.clock['running'] and not b.clock['strict'] and b.clock['seconds']<3
        assert b.data['ws']>=123
        assert b.act('free',dict(day=today,main=False,title='Практикум'))
        go(2)
        shot('Work')
        click(211,342)
        assert w.property('subject')=='math'
        click(340,300)
        assert w.property('ticket')=='demo-limit'
        shot('Reader')
        click(804,119)
        shot('Lab')
        click(1395,113)
        click(1257,605)
        shot('Checking')
        click(1230,635)
        assert store.db.execute("SELECT COUNT(*) FROM checks WHERE grade='wrong'").fetchone()[0]==1
        key(Qt.Key_Escape)
        click(1188,119)
        assert w.property('ticket')=='demo-limit'
        go(3)
        shot('Journal')
        click(241,117)
        shot('Hours')
        click(344,119)
        click(1000,345)
        event=QInputMethodEvent()
        event.setCommitString('Закончил доказательство. Завтра повторить без конспекта.')
        app.sendEvent(w.activeFocusItem(),event)
        QTest.qWait(260)
        assert store.get('draft:day'+today,'').startswith('Закончил')
        shot('Day')
        click(436,120)
        shot('Week')
        click(544,116)
        for name,value in [('exercise','Жим лёжа'),('weight','60'),('reps','10')]:
            item=w.findChild(QQuickItem,name)
            assert item is not None
            item.setProperty('text',value)
        click(331,587)
        assert b.data['sets'][-1]['reps']==10
        shot('Workout')
        go(4)
        click(290,324)
        click(652,777)
        assert b.clock['rest']=='walk' and not b.clock['running']
        seconds=b.clock['seconds']
        now+=timedelta(minutes=14)
        click(615,770)
        assert not b.clock['rest'] and b.clock['seconds']==seconds
        click(305,245)
        click(636,757)
        assert b.clock['rest']=='meditation'
        shot('Break')
        now+=timedelta(minutes=11)
        b.tick()
        assert not b.clock['rest']
        w.setProperty('notice','')
        go(5)
        shot('Stats')
        go(6)
        shot('Settings')
        go(1)
        key(Qt.Key_K,True)
        shot('Palette')
        key(Qt.Key_Escape)
        key(Qt.Key_Space,True)
        assert b.clock['running']
        now=now.replace(hour=12,minute=30,second=0)
        b.tick()
        assert not b.clock['running']
        assert b.act('correct',{'value':'12:14'})
        key(Qt.Key_Space,True)
        assert b.clock['running']
        w.resize(1280,720)
        shot('Small')
        w.resize(1920,1080)
        shot('Wide')
    finally:
        b.close()
        shiboken6.delete(e)
        store.close()
    store=open_profile(directory,today)
    b=Bridge(store,lambda:now)
    try:
        assert b.clock['active'] and not b.clock['running'] and b.clock['seconds']>=734
        assert store.get('draft:day'+today).startswith('Закончил')
        assert b.data['sets'][-1]['reps']==10
        assert b.data['linked'][0]['title']=='Практикум'
        assert b.act('finish',{'density':'3,5'})
        assert not b.data['linked']
        assert b.data['home'][-1]['status']=='plan'
        assert not errors,errors[:3]
    finally:
        b.close()
        store.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=out) as directory:
        run(directory)
    print('CORTEX journey passed')
