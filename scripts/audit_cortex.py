"""Repeatable offline Cortex checks. Use only disposable profiles and the course catalogue."""
import json
import platform
import sqlite3
import sys
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from check_cortex import (app, out, today, now, QTest, Qt, QPoint, QQuickItem,
                          Bridge, window, errors, shiboken6)
from cortex.bridge import CATALOGUE
from cortex.storage import Store, TASK, shift
from PySide6 import __version__ as qt_version


def measure(action, repeats=11):
    first = perf_counter()
    action()
    initial = round((perf_counter()-first)*1000, 3)
    samples = []
    for _ in range(repeats):
        start = perf_counter()
        action()
        samples.append(round((perf_counter()-start)*1000, 3))
    return dict(initial=initial, median=median(samples), samples=samples)


def bench(s):
    with s.db:
        s.import_catalogue(CATALOGUE)
        ids = [r[0] for r in s.db.execute("SELECT id FROM materials WHERE topic_id!='cx-review' ORDER BY id")]
        for i in range(1095):
            day = shift(today,-i)
            for j in range(20):
                s.save('task',dict(TASK,id=f't{i}-{j}',title=f'Задание {j} по математике',subject='math',
                                   day=day, status='done' if i else 'plan',due=day if not j else ''))
            for j in range(8):
                s.save('log',dict(id=f'l{i}-{j}',day=day,start=day+'T12:00:00',kind='study',density=3,
                                   note='Предел',seconds=900,parts={'math':900}))
        s.db.executemany('INSERT INTO checks(id,material_id,at,grade,note) VALUES (?,?,?,?,?)',
            [(str(n),ids[n%len(ids)],shift(today,-(n//20)),'partial','') for n in range(15000)])
    b = Bridge(s,lambda:now)
    try:
        sub = next(t for t in b.library['items'] if t['id']==ids[0])
        result = dict(python=platform.python_version(),qt=qt_version,sqlite=sqlite3.sqlite_version,materials=len(ids))
        for key,fn in [
            ('catalogue',b.load_catalogue),
            ('week',lambda:s.plan(today,today,7)),
            ('quarter',lambda:s.plan(today,today,90)),
            ('empty',lambda:b.query('search',dict(text=''))),
            ('rare',lambda:b.query('search',dict(text='нет совпадений'))),
            ('ticket',lambda:b.query('ticket',dict(id=sub['id'])))]:
            result[key]=measure(fn)
            print(key,result[key]['initial'],result[key]['median'],flush=True)
        result['emptyCount']=len(b.query('search',dict(text='')))
        result['queries']=[r[3] for r in s.db.execute('EXPLAIN QUERY PLAN SELECT grade FROM checks WHERE material_id=? ORDER BY at DESC LIMIT 1',(sub['id'],))]
        return result
    finally:
        b.close()


def visual(s,folder):
    with s.db:
        s.put('days'+today,dict(bedtime='22:10',wake='06:45',sleep='4',progress='3'))
        s.put('draft:day'+today,'Закончил доказательство. Завтра повторить без конспекта.')
        s.task(dict(title='Консультация онлайн',kind='online',at='13:00',day=today,main=False,length=30))
        s.task(dict(title='Отчёт по курсовой',day=shift(today,-1),due=shift(today,-1)))
        s.log(dict(day=today,minutes='37',density=3,subject='math',note='Ряды Фурье'))
    b = Bridge(s,lambda:now)
    engine=window(b,True,False)
    w=engine.rootObjects()[0]
    def shot(name):
        w.setProperty('notice','')
        QTest.mouseMove(w,QPoint(700,72))
        QTest.qWait(420)
        assert w.grabWindow().save(str(folder/(name+'.png')))
    def click(x,y):
        QTest.mouseClick(w,Qt.LeftButton,Qt.NoModifier,QPoint(x,y))
        QTest.qWait(120)
    def go(page):
        w.setProperty('page',page)
        QTest.qWait(320)
    try:
        w.resize(1536,864)
        shot('today')
        w.setProperty('journalTab','День')
        go(2)
        shot('day')
        go(4)
        shot('stats')
        go(5)
        shot('settings')
        go(0)
        w.resize(1280,720)
        shot('small')
        w.resize(1920,1080)
        shot('wide')
        w.resize(1536,864)
        go(1)
        shot('subjects')
        go(2)
        w.setProperty('journalTab','Тренировка')
        QTest.qWait(120)
        assert b.act('set',{'training':'Тренировка','name':'Приседания','weight':20,'reps':10,'style':'strength'})
        shot('set')
        assert not errors,errors[:3]
    finally:
        b.close()
        shiboken6.delete(engine)


def verify(s,folder):
    """Drive real fields and the native close event, including a blocked writer."""
    b=Bridge(s,lambda:now)
    engine=window(b,True,False)
    w=engine.rootObjects()[0]
    def item(name):
        return w.findChild(QQuickItem,name)
    def edit(name,key):
        field=item(name)
        field.forceActiveFocus()
        QTest.keyClick(w,Qt.Key_A,Qt.ControlModifier)
        QTest.keyClick(w,key)
        QTest.qWait(300)
    def find(parent,name):
        if parent.objectName()==name:
            return parent
        for child in parent.childItems():
            result=find(child,name)
            if result is not None:
                return result
    try:
        w.resize(1536,864)
        w.setProperty('journalTab','День')
        w.setProperty('page',2)
        QTest.qWait(500)
        edit('bedtime',Qt.Key_2)
        edit('sleep',Qt.Key_5)
        assert s.get('days'+today)['sleep']=='5'
        assert s.get('draft:metrics:'+today)['bedtime']=='2'
        assert w.grabWindow().save(str(folder/'draft.png'))
        for day,expected in [(shift(today,1),''),(today,'2')]:
            assert b.act('select',dict(day=day))
            QTest.qWait(230)
            assert item('bedtime').property('text')==expected
        edit('bedtime',Qt.Key_Backspace)
        assert not s.get('draft:metrics:'+today)
        w.setProperty('journalTab','Тренировка')
        assert b.act('set',dict(training='Тренировка',name='Приседания',weight=20,reps=10,style='strength'))
        QTest.qWait(400)
        for expected in [1,0]:
            btn=find(w.contentItem(),'removeSet')
            point=btn.mapToScene(btn.boundingRect().center()).toPoint()
            QTest.mouseClick(w,Qt.LeftButton,Qt.NoModifier,point)
            QTest.qWait(200)
            assert len(s.rows('set'))==expected
            if expected:
                assert btn.property('confirm')
                assert w.grabWindow().save(str(folder/'confirm.png'))
        with s.db:
            for i in range(72):
                s.task(dict(day=today,title=f'Проверка {i:02d}'))
        w.setProperty('dialog','Найти задачу')
        QTest.qWait(300)
        assert item('taskMatches').property('count')==60
        item('nextTasks').clicked.emit()
        QTest.qWait(180)
        assert 12<=item('taskMatches').property('count')<60
        edit('taskQuery',Qt.Key_7)
        QTest.keyClick(w,Qt.Key_1)
        QTest.qWait(220)
        assert item('taskMatches').property('count')==1
        w.setProperty('dialog','')
        s.db.execute('PRAGMA busy_timeout=10')
        lock=sqlite3.connect(s.path)
        try:
            lock.execute('BEGIN IMMEDIATE')
            b.write('day'+today,'Черновик')
            assert not w.close() and w.isVisible() and b.pending
        finally:
            lock.close()
        assert w.close() and b.closed
        assert s.get('draft:day'+today)=='Черновик'
        assert not errors,errors[:3]
    finally:
        b.close()
        shiboken6.delete(engine)


def catalogue(s,folder):
    with s.db:
        s.import_catalogue(CATALOGUE)
    b=Bridge(s,lambda:now)
    engine=window(b,True,False)
    w=engine.rootObjects()[0]
    try:
        w.resize(1536,864)
        w.setProperty('subject','math')
        w.setProperty('page',1)
        QTest.qWait(450)
        QTest.mouseClick(w,Qt.LeftButton,Qt.NoModifier,QPoint(230,212))
        QTest.keyClick(w,Qt.Key_1)
        QTest.qWait(350)
        assert w.grabWindow().save(str(folder/'search.png'))
        results=w.findChild(QQuickItem,'catalogueResults')
        if results:
            assert results.property('count')==2
            for _ in range(4):
                QTest.keyClick(w,Qt.Key_9)
            QTest.qWait(180)
            assert results.property('count')==0
            w.findChild(QQuickItem,'resetFilters').clicked.emit()
            QTest.qWait(150)
            assert results.property('count')>2
            w.findChild(QQuickItem,'catalogueFilter').setProperty('currentIndex',1)
            QTest.keyClick(w,Qt.Key_1)
            QTest.keyClick(w,Qt.Key_5)
            QTest.qWait(170)
            assert results.property('count')==1
            QTest.keyClick(w,Qt.Key_Return)
            assert w.property('ticket')=='ma-archive-theory-15'
        else:
            w.setProperty('ticket','ma-archive-theory-15')
        QTest.qWait(490)
        assert w.grabWindow().save(str(folder/'reader.png'))
        assert not errors,errors[:3]
    finally:
        b.close()
        shiboken6.delete(engine)


if __name__=='__main__':
    folder=out/'audit'/(sys.argv[1] if len(sys.argv)>1 else 'current')
    folder.mkdir(exist_ok=True,parents=True)
    for step in sys.argv[2:] or ['bench','visual','catalogue']:
        with TemporaryDirectory(dir=folder) as d:
            store=Store(d,today,step=='visual')
            try:
                if step=='bench':
                    (folder/'metrics.json').write_text(json.dumps(bench(store),ensure_ascii=False,indent=2),encoding='utf8')
                elif step=='visual':
                    visual(store,folder)
                elif step=='verify':
                    verify(store,folder)
                elif step=='catalogue':
                    catalogue(store,folder)
                else:
                    raise ValueError(step)
            finally:
                store.close()
        print(step,'OK',flush=True)
