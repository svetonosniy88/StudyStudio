"""Exercise the real offline HTML/Qt bridge on an isolated profile, without moving the cursor."""
import argparse
import json
import os
from pathlib import Path
import sys
import sqlite3
from time import monotonic
from uuid import uuid4

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtCore import QEventLoop,QTimer
from PySide6.QtWidgets import QFileDialog
from studyqueues.learning_window import LearningWindow


def wait(predicate, seconds=15):
    end=monotonic()+seconds
    while monotonic()<end:
        QApplication.processEvents()
        if predicate():return
        QTest.qWait(20)
    raise AssertionError('Timed out waiting for browser / Qt: '+str(predicate))


def js(window, expression):
    values=[]
    window.page.runJavaScript('JSON.stringify('+expression+')', values.append)
    wait(lambda: bool(values))
    return json.loads(values[0]) if values[0] else None


def async_js(window, code):
    window.page.runJavaScript('window.probe=null; window.probeError=null; (async()=>{try{'+code+';window.probe=true;}catch(error){window.probeError=String(error);window.probe=false;}})()')
    wait(lambda: js(window,'window.probe') is not None)
    assert js(window,'window.probe') is True,js(window,'window.probeError')


def capture(window,path):
    assert window.grab().save(str(path))


def journey(args,app):
    profile=args.output/('profile-'+uuid4().hex)
    window=LearningWindow(profile,demo=True)
    window.resize(1280,900)
    window.show()
    wait(lambda: js(window,'window.learningReady') is True)
    assert not window.page.errors,window.page.errors
    assert len(window.store.snapshot()['materials'])==11
    assert window.service.session is None
    js(window,"(document.getElementById('feedback').textContent='',true)")
    yield 800
    capture(window,args.output/'home.png')
    handle=int(window.winId())
    js(window,"SQ.catalog('math')")
    js(window,"SQ.expand('demo-sequences')")
    js(window,"(document.getElementById('feedback').textContent='',true)")
    yield 800
    capture(window,args.output/'catalog.png')
    js(window,"SQ.open('demo-limit')")
    assert js(window,"document.querySelectorAll('.katex').length")>0
    assert window.service.session is None  # Reading never starts the timer.
    assert js(window,"document.querySelectorAll('.katex-error').length")==0
    js(window,"(document.getElementById('feedback').textContent='',true)")
    yield 800
    capture(window,args.output/'material.png')
    async_js(window,'await SQ.status(2,true)')
    assert window.store.material('demo-limit')['status']==2
    locked=sqlite3.connect(window.store.path,timeout=.1)
    locked.execute('BEGIN IMMEDIATE')
    async_js(window,'await SQ.status(0,false)')
    assert window.store.material('demo-limit')['status']==2
    assert js(window,"document.querySelector('.mastery select').value")=='2'
    locked.rollback();locked.close()
    js(window,"SQ.quick('demo-limit')")
    js(window,'SQ.reveal()')
    js(window,"SQ.grade('wrong')")
    js(window,"(document.getElementById('checkNote').value='Не учёл квантор для всех', SQ.checkDraft())")
    js(window,"(document.getElementById('feedback').textContent='',true)")
    yield 800
    capture(window,args.output/'check.png')
    async_js(window,'await SQ.saveCheck()')
    assert window.store.snapshot()['checks'][0]['note']=='Не учёл квантор для всех'
    assert window.store.material('demo-limit')['status']==2
    assert window.store.material('demo-limit')['secured']==1
    js(window,"SQ.open('demo-reference')")
    assert js(window,"document.querySelectorAll('pre .hljs-type').length")>0
    js(window,"(document.getElementById('feedback').textContent='',true)")
    yield 800
    capture(window,args.output/'code.png')
    async_js(window,"await SQ.start('math')")
    ident=window.service.session.id
    assert int(window.winId())==handle
    js(window,"SQ.catalog('prob')")
    assert window.service.subject=='math'
    async_js(window,"await SQ.start('prob')")
    assert window.service.session.id==ident
    assert window.last_error and 'Завершите' in window.last_error
    # Put a deterministic monotonic interval into the demo object; never edit system time.
    window.service.session.pause()
    record=window.service.session
    from datetime import datetime,timedelta
    end=datetime.fromisoformat(record.started_at)+timedelta(seconds=125)
    record.active_seconds=125
    record.intervals=[{'start':record.started_at,'end':end.isoformat(),'seconds':125}]
    window.service.checkpoint()
    async_js(window,"await SQ.correction('"+ident+"')")
    js(window,"(document.getElementById('correctionMinutes').value='1',SQ.previewCorrection())")
    js(window,"(document.getElementById('feedback').textContent='',true)")
    yield 800
    capture(window,args.output/'correction.png')
    async_js(window,'await SQ.applyCorrection()')
    assert window.service.effective()==65
    js(window,'SQ.closeModal()')
    async_js(window,'await SQ.finishPrompt()')
    js(window,"(document.getElementById('finishNote').value='Разобрал определение',SQ.finishDraft())")
    async_js(window,'await SQ.finish()')
    assert window.service.session is None
    assert window.store.active() is None
    js(window,"(document.getElementById('feedback').textContent='',true)")
    yield 800
    capture(window,args.output/'summary.png')
    js(window,'SQ.closeModal()')
    js(window,"SQ.page('history')")
    js(window,"(document.getElementById('feedback').textContent='',true)")
    yield 800
    capture(window,args.output/'history.png')
    export_path=args.output/'history.json'
    original_dialog=QFileDialog.getSaveFileName
    QFileDialog.getSaveFileName=lambda *a,**k:(str(export_path),'JSON (*.json)')
    async_js(window,"await SQ.request('export')")
    QFileDialog.getSaveFileName=original_dialog
    exported=json.loads(export_path.read_text(encoding='utf-8'))
    assert exported['format']=='studyqueues-learning-history-1'
    assert exported['checks'][0]['note']=='Не учёл квантор для всех'
    # Full text, source HTML, external images and commands must remain inert.
    rendered=js(window,"prose('<script>window.injected=true</script> ![remote](https://example.com/x)')")
    assert '<script>' not in rendered and '<img' not in rendered
    assert not js(window,'window.injected')
    window.resize(390,800)
    yield 500
    wait(lambda:js(window,'innerWidth')==window.view.width())
    js(window,"SQ.open('demo-limit')")
    QTest.qWait(500)
    assert js(window,'document.documentElement.scrollWidth<=window.innerWidth')
    assert js(window,"[...document.querySelectorAll('.reader-footer button')].every(b=>b.getBoundingClientRect().right<=innerWidth&&b.getBoundingClientRect().left>=0)")
    js(window,"(document.getElementById('feedback').textContent='',true)")
    yield 800
    capture(window,args.output/'narrow.png')
    assert js(window,"[...document.querySelectorAll('.reader-footer button')].every(b=>b.getBoundingClientRect().bottom<=innerHeight+1)"),js(window,"({viewport:innerHeight,buttons:[...document.querySelectorAll('.reader-footer button')].map(b=>b.getBoundingClientRect().bottom)})")
    async_js(window,"await SQ.start('math')")
    record=window.service.session
    record.pause()
    record.active_seconds=6000
    end=datetime.fromisoformat(record.started_at)+timedelta(seconds=6000)
    record.intervals=[{'start':record.started_at,'end':end.isoformat(),'seconds':6000}]
    window.service.checkpoint()
    async_js(window,"await SQ.request('state')")
    assert js(window,'modal.type')=='expired'
    js(window,"(document.getElementById('feedback').textContent='',true)")
    yield 800
    capture(window,args.output/'expired-narrow.png')
    async_js(window,'await SQ.extend(15)')
    assert window.service.session.planned_seconds==6900
    async_js(window,'await SQ.pause()')
    active_id=window.service.session.id
    # Raw database boundary is tested separately; here close with a real unsaved textarea.
    js(window,"(SQ.quick('demo-limit'),SQ.reveal(),SQ.grade('partial'))")
    js(window,"document.getElementById('checkNote').value='Черновик перед закрытием'")
    window.close()
    wait(lambda:window._closing)
    assert not window.page.errors,window.page.errors
    restored=LearningWindow(profile,demo=True)
    restored.show()
    wait(lambda:js(restored,'window.learningReady') is True)
    assert restored.store.ui('check_draft')['note']=='Черновик перед закрытием'
    assert js(restored,"document.getElementById('checkNote').value")=='Черновик перед закрытием'
    assert restored.service.session.id==active_id
    assert not restored.service.session.running
    assert not restored.page.errors,restored.page.errors
    restored.close()
    wait(lambda:restored._closing)
    (args.output/'result.json').write_text(json.dumps({'ok':True,'scale':os.environ.get('QT_SCALE_FACTOR','1'),'checks':'offline render, math, code, bridge, manual mastery, check/error, subject isolation, correction, finish, narrow layout, draft restore','js_errors':window.page.errors},ensure_ascii=False,indent=2),encoding='utf-8')
    print('Learning UI verified; screenshots:',args.output)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    app=QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    steps=journey(args,app)
    result=[0]
    def advance():
        try:
            delay=next(steps)
        except StopIteration:
            app.quit()
            return
        except BaseException:
            import traceback
            traceback.print_exc()
            result[0]=1
            for widget in app.topLevelWidgets():
                widget.close()
            QTimer.singleShot(300,app.quit)
            return
        QTimer.singleShot(delay,advance)
    QTimer.singleShot(0,advance)
    app.exec()
    return result[0]


if __name__=='__main__':
    raise SystemExit(main())
