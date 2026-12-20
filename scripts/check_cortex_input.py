"""Exercise the actual radial menu and input controls without a personal profile."""
import tempfile
from pathlib import Path

import shiboken6
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QCursor, QInputMethodEvent
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest

from check_cortex import app, Bridge, errors, now, open_profile, today, window


def run(path):
    store = open_profile(path, today, demo=True)
    bridge = Bridge(store, lambda: now)
    engine = window(bridge, True, False)
    w = engine.rootObjects()[0]

    def key(k, modifier=Qt.NoModifier):
        QTest.keyClick(w, k, modifier)
        QTest.qWait(15)

    def get(name):
        item = w.findChild(QQuickItem, name)
        assert item is not None, name
        return item

    def resume_math():
        # GridView delegates are visual children, not QObject children of the window.
        pending = [w.contentItem()]
        while pending:
            item = pending.pop()
            if item.objectName() == 'resume-math' and item.isVisible():
                assert item.property('label') == 'Продолжить' and item.property('filled')
                center = item.mapToScene(item.boundingRect().center()).toPoint()
                QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, center)
                QTest.qWait(100)
                return
            pending.extend(item.childItems())
        raise AssertionError('No visible resume button')

    def focused(name):
        assert w.activeFocusItem() == get(name), (name, w.activeFocusItem().objectName())

    def insert(text):
        event = QInputMethodEvent()
        event.setCommitString(text)
        app.sendEvent(w.activeFocusItem(), event)
        QTest.qWait(15)

    def hold():
        QTest.mouseMove(w, QPoint(w.width()-25, 10))
        QTest.keyPress(w, Qt.Key_K, Qt.ControlModifier)
        QTest.qWait(30)
        assert w.property('wheelOpen')
        assert QCursor.pos() == w.mapToGlobal(QPoint(w.width()//2, w.height()//2))
        assert get('commandWheel').property('sector') == -1

    def release():
        QTest.keyRelease(w, Qt.Key_K, Qt.ControlModifier)
        QTest.qWait(40)
        assert not w.property('wheelOpen')

    try:
        for width in (1920, 1600):
            w.resize(width, width*9//16)
            QTest.qWait(200)
            hold()
            release()
            assert not w.property('dialog')
        hold()
        QTest.mouseMove(w, QPoint(800, 230))
        key(Qt.Key_Escape)
        release()
        assert not w.property('dialog')
        hold()
        QTest.mouseMove(w, QPoint(800, 230))
        app.sendEvent(w, QEvent(QEvent.WindowDeactivate))
        release()
        assert not w.property('dialog')
        hold()
        QTest.mouseMove(w, QPoint(800, 230))
        QTest.qWait(30)
        assert get('commandWheel').property('sector') == 0
        release()
        assert w.property('dialog') == 'Задача'
        focused('taskTitle')
        key(Qt.Key_K, Qt.ControlModifier)
        assert not w.property('wheelOpen')
        key(Qt.Key_Down)
        focused('taskKind')
        key(Qt.Key_Space)
        key(Qt.Key_Down)
        key(Qt.Key_Return)
        focused('taskKind')
        assert get('taskKind').property('currentIndex') == 1
        key(Qt.Key_Down)
        focused('taskDay')
        key(Qt.Key_End)
        key(Qt.Key_Left)
        focused('taskDay')
        key(Qt.Key_Right)
        focused('taskDay')
        key(Qt.Key_Right)
        focused('taskAt')
        insert('13:00')
        key(Qt.Key_Left, Qt.ShiftModifier)
        assert get('taskAt').property('selectedText') == '0'
        key(Qt.Key_Home)
        key(Qt.Key_Left)
        focused('taskDay')
        assert get('taskDay').property('cursorPosition') == 10
        key(Qt.Key_Right)
        focused('taskAt')
        assert get('taskAt').property('cursorPosition') == 0
        key(Qt.Key_End)
        key(Qt.Key_Right)
        focused('taskLen')
        assert '45' in get('taskLen').property('placeholderText')
        insert('30')
        assert get('taskLen').property('modifiedByUser')
        key(Qt.Key_Escape)
        hold()
        QTest.mouseMove(w, QPoint(610, 260))
        QTest.qWait(30)
        release()
        assert get('taskDue').property('text') == today
        get('taskDay').setProperty('text', '2026-12-18')
        assert get('taskDue').property('text') == '2026-12-18'
        get('taskDue').forceActiveFocus()
        key(Qt.Key_A, Qt.ControlModifier)
        insert('2026-12-25')
        get('taskDay').setProperty('text', '2026-12-20')
        assert get('taskDue').property('text') == '2026-12-25'
        key(Qt.Key_Escape)
        hold()
        QTest.mouseMove(w, QPoint(800, 665))
        QTest.qWait(30)
        release()
        assert w.property('page') == 2 and w.property('journalTab') == 'День'
        assert bridge.data['selected'] == today
        QTest.qWait(300)
        get('bedtime').forceActiveFocus()
        key(Qt.Key_Up)
        note = w.activeFocusItem()
        assert note.property('formField') == 'memo'
        insert('Первая строка\nВторая строка')
        key(Qt.Key_Up)
        assert w.activeFocusItem() == note
        key(Qt.Key_Down)
        assert w.activeFocusItem() == note
        key(Qt.Key_Down)
        focused('bedtime')
        key(Qt.Key_Right)
        focused('wake')
        key(Qt.Key_Right)
        focused('sleep')
        insert('4,5')
        key(Qt.Key_Right)
        focused('progress')
        insert('3.75')
        QTest.qWait(400)
        assert store.get('days'+today)['sleep'] == '4,5'
        assert store.get('days'+today)['progress'] == '3.75'
        key(Qt.Key_5, Qt.ControlModifier)
        chart = get('activityChart')
        points = chart.property('samples').toVariant()
        assert len(points) == 7 and [p['mean'] for p in points[:2]] == [None, None]
        for i in range(2, len(points)):
            assert points[i]['mean'] == sum(p['value'] for p in points[i-2:i+1])/3
        get('chartMinutes').clicked.emit()
        assert chart.property('minutes')
        for period in (1, 7, 30, 90):
            assert bridge.act('period', {'days':period})
            QTest.qWait(410)
            assert chart.parentItem().width() == chart.parentItem().parentItem().width()
            assert chart.property('count') == period
        QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, QPoint(600, 360))
        QTest.qWait(100)
        assert w.property('page') == 2 and w.property('journalTab') == 'День'
        assert bridge.data['selected'] != today
        key(Qt.Key_1, Qt.ControlModifier)
        key(Qt.Key_Down, Qt.ControlModifier)
        assert w.property('page') == 2 and w.property('journalTab') == 'День'
        assert bridge.data['selected'] == today
        hold()
        QTest.mouseMove(w, QPoint(585, 665))
        QTest.qWait(30)
        release()
        assert w.property('page') == 3
        key(Qt.Key_1, Qt.ControlModifier)
        for running in (True, False):
            hold()
            QTest.mouseMove(w, QPoint(1000, 450))
            QTest.qWait(30)
            release()
            assert bridge.clock['running'] is running
        key(Qt.Key_2, Qt.ControlModifier)
        QTest.qWait(350)
        resume_math()
        assert w.property('ticket') == 'demo-limit'
        w.setProperty('ticket', 'demo-limits-practice')
        key(Qt.Key_Escape)
        key(Qt.Key_Escape)
        QTest.qWait(300)
        resume_math()
        assert w.property('ticket') == 'demo-limits-practice'
        assert not errors, errors[:3]
    finally:
        bridge.close()
        shiboken6.delete(engine)
        store.close()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        run(Path(directory))
    print('CORTEX input journey passed')
