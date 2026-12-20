"""Optional Qt integration test against the local Study Studio catalogue."""
from collections import Counter
import tempfile

from check_cortex import app, Bridge, errors, out, today, window
import shiboken6
from PySide6.QtCore import Qt, QPoint
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest

from cortex.storage import Store
from cortex.study import PILOT


def find(item, prop):
    if item.metaObject().indexOfProperty(prop) >= 0:
        return item
    for child in item.childItems():
        result = find(child, prop)
        if result is not None:
            return result


def run(directory):
    store = Store(directory, today)
    b = Bridge(store)
    e = window(b, True, False)
    w = e.rootObjects()[0]
    w.resize(1536, 864)

    def click(x, y):
        QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, QPoint(x, y))
        QTest.qWait(100)

    def reader():
        return find(w.contentItem(), 'sourceMode')

    def push(name):
        button = w.findChild(QQuickItem, name)
        assert button and button.isVisible() and button.isEnabled(), name
        button.clicked.emit()
        QTest.qWait(140)

    def shot(name):
        w.setProperty('notice', '')
        QTest.qWait(220)
        assert w.grabWindow().save(str(out / (name + '.png')))

    def open_ticket(subject, key):
        w.setProperty('subject', subject)
        w.setProperty('ticket', key)
        QTest.qWait(55)
        assert reader() and w.property('ticket') == key

    try:
        w.setProperty('page', 1)
        QTest.qWait(400)
        assert b.library['canImport']
        click(560, 574)
        if not b.library['items']:
            shot('StudyEmpty')
            raise AssertionError('The catalogue button was not activated')
        QTest.qWait(200)
        rows = [t for t in b.library['items'] if t['pilot']]
        assert {t['id'] for t in rows} == set(PILOT)
        assert Counter(t['sub'] for t in rows) == dict(math=10, prob=10, sdia=10, yasp=10)
        for row in rows:
            key = row['id']
            open_ticket(row['sub'], key)
            ticket = b.query('ticket', dict(id=key))
            assert ticket['main'] and ticket['explanation'] and ticket['parents'], key
            assert reader().property('warning'), key
            reader().setProperty('tab', 1)
            QTest.qWait(40)
            assert reader().property('challenge')
            w.findChild(QQuickItem, 'copyChallenge').clicked.emit()
            text = app.clipboard().text()
            question, answer = PILOT[key]
            assert question in text and answer not in text and text.endswith('Моё решение:\n\n')
            w.findChild(QQuickItem, 'toggleSolution').clicked.emit()
            QTest.qWait(65)
            assert reader().property('solution')
            if key == 'sda-archive-theory-23':
                shot('StudyExercise')
            w.findChild(QQuickItem, 'copyMaterial').clicked.emit()
            text = app.clipboard().text()
            assert question in text and answer in text and 'data:image' not in text
            model = reader().property('modelIndex')
            if model >= 0:
                reader().setProperty('tab', 2)
                QTest.qWait(110)
                if model == 7:
                    click(438, 762)
                    click(438, 762)
                    assert find(w.contentItem(), 'visited').property('step') == 2
                if model == 8:
                    click(224, 550)
                    assert find(w.contentItem(), 'trace').property('step') == 4
                if model in (5, 6, 7, 8):
                    shot('Study' + str(model))
            reader().setProperty('tab', 0)
        print('40 pilot tickets checked')
        click(135, 117)
        click(135, 117)
        w.setProperty('subject', 'math')
        QTest.qWait(100)
        w.findChild(QQuickItem, 'catalogueFilter').setProperty('currentIndex', 3)
        QTest.qWait(100)
        click(350, 298)
        assert w.property('ticket') == 'ma-archive-theory-05'
        click(1236, 117)
        assert w.property('ticket') == 'ma-archive-theory-07'
        click(1060, 194)
        click(1085, 230)
        prompt = w.findChild(QQuickItem, 'editChallenge')
        assert prompt.property('text') == PILOT['ma-archive-theory-07'][0]
        prompt.setProperty('text', 'New question')
        w.findChild(QQuickItem, 'saveMaterial').clicked.emit()
        QTest.qWait(100)
        w.findChild(QQuickItem, 'copyMaterial').clicked.emit()
        assert 'New question' in app.clipboard().text()
        click(135, 117)
        assert w.findChild(QQuickItem, 'catalogueFilter').property('currentIndex') == 3
        click(977, 117)
        assert w.property('ticket') in PILOT
        assert len(w.property('seriesQueue').toVariant()) == 10
        trainer = w.property('ticket')
        reply = w.findChild(QQuickItem, 'reviewReply')
        reply.setProperty('text', 'Проверю сходимость ряда')
        assert b.act('toggle', {})
        b.focus.state['worked'] = store.settings['warmupMinutes']*60
        b.tick()
        assert w.property('suggest')
        shot('StudyReminder')
        click(715,37)
        assert w.property('quickBreak') and not b.clock['running']
        click(41,291)
        assert w.property('page') == 1
        push('startWarmup')
        assert b.clock['rest'] == 'exercise'
        shot('StudyBreak')
        b.rest['routine']['since'] -= 91
        b.tick()
        QTest.qWait(150)
        assert not w.property('quickBreak') and not b.clock['running']
        assert b.clock['worked']==0
        assert w.property('ticket') == trainer and reply.property('text') == 'Проверю сходимость ряда'
        click(135,117)
        click(977,117)
        assert w.property('dialog') == 'Новая серия'
        QTest.keyClick(w,Qt.Key_Escape)
        QTest.qWait(90)
        push('resumeRound')
        assert w.property('ticket') == trainer
        assert w.findChild(QQuickItem, 'reviewReply').property('text') == 'Проверю сходимость ряда'
        print('warmup overlay and suspended round checked')
        click(135, 117)
        click(135, 117)
        print('catalogue filters, trainer and exercise editor checked')
        open_ticket('math', 'ma-archive-theory-15')
        scroll = w.findChild(QQuickItem, 'readingScroll')
        scroll.setProperty('contentY', 175)
        click(1020, 240)
        assert w.property('dialog') == 'Повторить перед чтением'
        click(538, 287)
        assert w.property('ticket') in ('cx-trig', 'cx-integral')
        click(1443, 252)
        click(135, 117)
        assert w.property('ticket') == 'ma-archive-theory-15'
        assert abs(scroll.property('contentY') - 175) < 2
        for parent in store.parents(store.material(w.property('ticket'))):
            assert b.act('mark', dict(id=parent, status=2, secured=False))
        QTest.qWait(90)
        assert not reader().property('warning')
        click(1060, 194)
        click(1085, 230)
        shot('StudyEditor')
        assert w.property('dialog') == 'Редактирование'
        edit = w.findChild(QQuickItem, 'editBody')
        old = store.material(w.property('ticket'))
        assert edit.property('text') == old['main']
        edit.setProperty('text', 'Edited **Markdown**')
        w.findChild(QQuickItem, 'saveMaterial').clicked.emit()
        QTest.qWait(120)
        assert not w.property('dialog')
        w.findChild(QQuickItem, 'copyMaterial').clicked.emit()
        assert 'Edited **Markdown**' in app.clipboard().text()
        assert old['explanation'][:100] in app.clipboard().text()
        assert 'base64' not in app.clipboard().text()
        print('editor and clipboard checked')
        click(135, 117)
        click(135, 117)
        w.setProperty('subject', 'sdia')
        assert b.act('choose',dict(id='sdia'))
        QTest.qWait(140)
        click(1400, 118)
        seen = set()
        for i in range(5):
            assert reader().property('examTask')
            key = w.property('ticket')
            seen.add(key)
            if not i:
                first = reader().property('statement')
                first_index = reader().property('questionIndex')
                w.findChild(QQuickItem,'reviewReply').setProperty('text','Сначала проверю пустой список.')
                w.findChild(QQuickItem, 'copyMaterial').clicked.emit()
                assert first in app.clipboard().text()
                assert app.clipboard().text().endswith('Моё решение:\n\n')
            click(1257, 605)
            if not i:
                w.findChild(QQuickItem,'reviewNote').setProperty('text','Уточнить граничный случай.')
            click(1210, 580 if i else 635)
        assert len(seen) == 5 and not w.property('ticket')
        assert w.property('resultsSubject') == 'sdia'
        report = store.get('report:sdia')
        assert report['answers'][0]['reply'] == 'Сначала проверю пустой список.'
        assert report['answers'][0]['note'] == 'Уточнить граничный случай.'
        shot('StudyReport')
        push('filterMisses')
        push('reviewMaterial')
        assert reader().property('exercise') == first_index + 1 and reader().property('statement') == first
        click(135,117)
        assert w.property('onlyMisses')
        click(135,117)
        push('openReport')
        push('repeatMisses')
        assert reader().property('statement') == first
        assert not w.findChild(QQuickItem, 'reviewReply').property('text')
        assert len(w.property('seriesQueue').toVariant()) == 1
        click(1257, 605)
        click(1210, 580)
        assert not any(row['retry'] for row in b.library['items'])
        assert not w.findChild(QQuickItem,'repeatMisses').isEnabled()
        print('SDiA exam and retry checked')
        assert not errors, errors[:3]
    finally:
        b.close()
        shiboken6.delete(e)
        store.close()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(dir=out) as directory:
        run(directory)
    print('CORTEX catalogue journey passed')
