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

    def click_label(label):
        def find(item):
            if item.isVisible() and item.isEnabled():
                if item.property('label') == label:
                    return item
                for child in item.childItems():
                    result = find(child)
                    if result is not None:
                        return result
        item = find(w.contentItem())
        assert item is not None, label
        center = item.mapToScene(item.boundingRect().center()).toPoint()
        click(center.x(),center.y())

    def key(k,ctrl=False):
        QTest.keyClick(w,k,Qt.ControlModifier if ctrl else Qt.NoModifier)
        QTest.qWait(85)

    def go(n):
        key(getattr(Qt,'Key_'+str(n)),True)
        assert w.property('page')==n-1

    try:
        QTest.qWait(1050)
        assert not w.property('boot')
        earliest_due = min([today] + [task['due'] for task in b.data['overdue']])
        missed = (datetime.fromisoformat(earliest_due).date()-timedelta(days=1)).isoformat()
        upcoming = b.data['due']
        assert b.act('task',{'title':'Пропущенный срок','day':missed,'due':missed,'main':False})
        assert b.data['due']==upcoming
        assert b.data['overdue'][0]['title']=='Пропущенный срок'
        click(1200,822)
        assert w.property('dialog')=='Просроченные сроки'
        click(600,270)
        assert w.property('dialog')=='Задача'
        assert w.property('params')['title']=='Пропущенный срок'
        key(Qt.Key_Escape)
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
        click(685,119)
        shot('Lab')
        click(1395,113)
        click_label('Сверить ответ')
        shot('Checking')
        click_label('Ошибка')
        assert store.db.execute("SELECT COUNT(*) FROM checks WHERE grade='wrong'").fetchone()[0]==1
        key(Qt.Key_Escape)
        click(1188,119)
        assert w.property('ticket')=='demo-limit'
        go(3)
        shot('Journal')
        click(241,117)
        shot('Hours')
        click_label('День')
        click(1000,345)
        event=QInputMethodEvent()
        event.setCommitString('Закончил доказательство. Завтра повторить без конспекта.')
        app.sendEvent(w.activeFocusItem(),event)
        QTest.qWait(260)
        assert store.get('draft:day'+today,'').startswith('Закончил')
        shot('Day')
        click(222,256)
        assert w.property('dialog')=='Нагрузка дня'
        shot('Load')
        key(Qt.Key_Escape)
        click(489,207)
        assert w.property('dialog')=='Шаблоны'
        shot('Templates')
        assert b.data['current']['forecast']['suggested']=='Загруженный день'
        click(783,186)
        shot('TemplateEditor')
        click(1030,278)
        w.findChild(QQuickItem,'saveTemplate').clicked.emit()
        QTest.qWait(130)
        assert b.data['templates']['Загруженный день'][0]['main']
        before = len(b.data['home'])
        w.findChild(QQuickItem,'applyTemplate').clicked.emit()
        QTest.qWait(130)
        assert len(b.data['home'])==before+5 and b.data['applied']=='Загруженный день'
        click(489,207)
        assert not w.findChild(QQuickItem,'applyTemplate').isEnabled()
        key(Qt.Key_Escape)
        click_label('Неделя')
        shot('Week')
        click_label('Тренировка')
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
        assert w.property('page') == 2 and w.property('journalTab') == 'Тренировка'
        go(4)
        click(305,245)
        click(636,757)
        assert b.clock['rest']=='meditation'
        shot('Break')
        now+=timedelta(minutes=11)
        b.tick()
        assert not b.clock['rest']
        w.setProperty('notice','')
        QTest.qWait(280)
        assert w.property('page') == 2
        go(4)
        click(290,430)
        shot('Warmup')
        click(1380,236)
        editor = w.findChild(QQuickItem,'warmupList')
        assert editor is not None
        editor.setProperty('text','Разминка плеч | 20\nПриседания | 45\nПотягивания')
        QTest.qWait(100)
        click(636,757)
        assert b.clock['warmup']['left']==20 and b.clock['warmup']['auto']
        go(1)
        now+=timedelta(seconds=38)
        b.tick()
        assert b.clock['warmup']['index']==1
        click(1030,37)
        assert w.property('page')==3
        shot('WarmupLive')
        click(828,763)
        now+=timedelta(seconds=120)
        b.tick()
        assert b.clock['warmup']['paused'] and b.clock['warmup']['left']==27
        click(827,763)
        now+=timedelta(seconds=70)
        b.tick()
        assert not b.clock['rest'] and not b.clock['running']
        entries = [v for v in store.rows('log',today,today) if v['kind']=='exercise']
        assert len(entries)==1 and entries[0]['seconds']==95
        w.setProperty('notice','')
        QTest.qWait(280)
        assert w.property('page') == 2
        go(4)
        click(290,430)
        click(1350,143)
        click(636,757)
        assert b.clock['rest']=='exercise' and not b.clock['warmup']['auto']
        now+=timedelta(seconds=31)
        b.tick()
        assert b.clock['warmup']['paused'] and not b.clock['warmup']['left']
        shot('WarmupManual')
        click(1080,763)
        assert b.clock['warmup']['left']==45
        click(600,763)
        assert b.clock['warmup']['index']==0
        click(1320,763)
        assert not b.clock['rest'] and b.clock['seconds']==seconds
        go(5)
        shot('Stats')
        go(6)
        shot('Settings')
        go(1)
        QTest.keyPress(w,Qt.Key_K,Qt.ControlModifier)
        assert w.property('wheelOpen')
        shot('RadialMenu')
        key(Qt.Key_Escape)
        QTest.keyRelease(w,Qt.Key_K,Qt.ControlModifier)
        assert not w.property('wheelOpen') and not w.property('dialog')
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
