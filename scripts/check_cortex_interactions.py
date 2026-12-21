"""Offscreen checks for the new controls against a disposable profile."""
from pathlib import Path
from tempfile import TemporaryDirectory

import shiboken6
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QInputMethodEvent
from PySide6.QtTest import QTest

from check_cortex import Bridge, app, errors, now, open_profile, out, today, window


def run(path):
    store = open_profile(path, today, demo=True)
    bridge = Bridge(store, lambda: now)
    engine = window(bridge, True, False)
    w = engine.rootObjects()[0]
    w.resize(1600,900)

    def find(name):
        pending = [w.contentItem()]
        while pending:
            item = pending.pop()
            if item.isVisible() and (item.objectName()==name or item.property('label')==name):
                return item
            pending.extend(item.childItems())
        raise AssertionError(name)

    def point(item, x=None, y=None):
        return item.mapToScene(QPointF(x if x is not None else item.width()/2,
                                      y if y is not None else item.height()/2)).toPoint()

    def click(name):
        QTest.mouseClick(w,Qt.LeftButton,Qt.NoModifier,point(find(name)))
        QTest.qWait(100)

    def key(k, mod=Qt.ControlModifier):
        QTest.keyClick(w,k,mod)
        QTest.qWait(270)

    def drag(name, x, y, dest_x, dest_y):
        item = find(name)
        origin = point(item,x,y)
        end = point(item,dest_x,dest_y)
        QTest.mousePress(w,Qt.LeftButton,Qt.NoModifier,origin)
        QTest.mouseMove(w,end)
        QTest.qWait(40)
        QTest.mouseRelease(w,Qt.LeftButton,Qt.NoModifier,end)
        QTest.qWait(120)

    def shot(name):
        QTest.qWait(200)
        assert w.grabWindow().save(str(out/(name+'.png')))

    try:
        assert app
        QTest.qWait(450)
        assert bridge.act('task',dict(title='Проверить условие',day=today,length=12))
        click('timeAvailable')
        assert find('fitList').property('count')==1
        shot('Available')
        key(Qt.Key_Escape,Qt.NoModifier)
        key(Qt.Key_Down)
        target_task=bridge.data['current']['items'][0]
        action=find('actions-'+target_task['id'])
        QTest.mouseClick(w,Qt.RightButton,Qt.NoModifier,point(action))
        QTest.qWait(200)
        click('action-Копировать')
        assert w.property('copiedTask').toVariant()['title']==target_task['title']
        ids=[item['id'] for item in bridge.data['current']['items'][:3]]
        drag('journalSweep',10,20,12,121)
        assert all(store.one('task',i)['status']=='done' for i in ids)
        drag('journalSweep',10,20,12,121)
        assert all(store.one('task',i)['status']=='plan' for i in ids)
        click('Ход дня')
        drag('previewTime',430,30,634,35)
        assert bridge.clock['epoch']==int(now.timestamp())
        shot('Preview')
        QTest.mouseClick(w,Qt.BackButton)
        QTest.qWait(250)
        assert w.property('journalTab')=='День'
        key(Qt.Key_Right,Qt.AltModifier)
        assert w.property('journalTab')=='Ход дня'
        key(Qt.Key_N)
        title=find('taskTitle')
        event=QInputMethodEvent()
        event.setCommitString('Новая')
        app.sendEvent(title,event)
        assert title.property('text')=='Новая'
        key(Qt.Key_Z)
        assert not title.property('text')
        key(Qt.Key_Y)
        assert title.property('text')=='Новая'
        key(Qt.Key_Z)
        key(Qt.Key_Z,Qt.ControlModifier | Qt.ShiftModifier)
        assert title.property('text')=='Новая'
        find('taskAt').setProperty('text','20:15')
        key(Qt.Key_Left,Qt.AltModifier)
        assert not w.property('dialog')
        QTest.mouseClick(w,Qt.ForwardButton)
        QTest.qWait(100)
        assert find('taskAt').property('text')=='20:15'
        key(Qt.Key_Escape,Qt.NoModifier)
        key(Qt.Key_2)
        w.setProperty('subject','math')
        QTest.qWait(100)
        drag('ticketSweep',15,30,15,107)
        click('Тренажёр')
        assert len(bridge.query('round',dict(subject='math'))['cards'])==2
        key(Qt.Key_Escape,Qt.NoModifier)
        click('Выбрано 2   ×')
        w.openTicket('demo-limit')
        QTest.qWait(400)
        body=find('ticketBody')
        text=body.property('plain')
        assert len(body.property('chapters'))==3
        pos=text.index('неравенству треугольника')
        rect=body.positionToRectangle(pos+2)
        scroll=find('readingScroll')
        scroll.setProperty('contentY',min(scroll.property('contentHeight')-scroll.height(),rect.y()))
        QTest.qWait(80)
        target=point(body,rect.x()+2,rect.center().y())
        previous=body.height()
        QTest.mousePress(w,Qt.LeftButton,Qt.NoModifier,target)
        QTest.qWait(400)
        assert find('termHint').property('value')
        assert body.height()==previous
        shot('Term')
        QTest.mouseRelease(w,Qt.LeftButton,Qt.NoModifier,target)
        QTest.qWait(90)
        body.select(pos,pos+11)
        click('markSelection')
        find('markNote').setProperty('text','Проверить неравенство')
        click('В план на вечер')
        assert find('taskTitle').property('text').endswith('Проверить неравенство')
        shot('PlanFragment')
        click('Сохранить')
        task,=store.search_tasks('Проверить неравенство')
        assert task['block']=='pm' and task['anchor']['quote']=='неравенству'
        key(Qt.Key_Down)
        # Link on the actual row, including when the new task is below the fold.
        view=find('journalSweep').property('view')
        view.setProperty('contentY',max(0,view.property('contentHeight')-view.height()))
        QTest.qWait(100)
        click('source-'+task['id'])
        QTest.qWait(400)
        assert find('ticketBody').property('selectedText')=='неравенству'
        shot('Bookmark')
        # Relocate a quote after inserting unrelated prose above it.
        material=store.material('demo-limit')
        assert bridge.act('editMaterial',dict(material,parents=[],main='Новый абзац.\n\n'+material['main']))
        w.setProperty('revision',w.property('revision')+1)
        w.returnTo(task['anchor'])
        QTest.qWait(150)
        assert find('ticketBody').property('selectedText')=='неравенству'
        assert find('ticketBody').property('selectionStart')>pos
        key(Qt.Key_Left,Qt.AltModifier)
        assert w.property('page')==2
        key(Qt.Key_Right,Qt.AltModifier)
        assert w.property('ticket')=='demo-limit'
        click('Самопроверка')
        click('confidence')
        click('Сверить ответ')
        click('Ошибка')
        assert bridge.query('ticket',dict(id='demo-limit'))['checks'][0]['confident']
        click('К чтению')
        click('Модель')
        before=find('labParameter').property('label')
        drag('labParameter',15,18,140,18)
        assert before!=find('labParameter').property('label')
        shot('Scrub')
        assert not errors,errors[:4]
    finally:
        bridge.close()
        shiboken6.delete(engine)
        store.close()


if __name__=='__main__':
    with TemporaryDirectory() as directory:
        run(Path(directory))
    print('CORTEX interactions passed')
