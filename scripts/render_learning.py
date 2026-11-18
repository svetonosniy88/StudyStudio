"""Capture one settled learning state in Qt's outer event loop (no system cursor)."""
import argparse
from datetime import datetime,timedelta
import os
from pathlib import Path
import sys
from uuid import uuid4

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu --disable-gpu-compositing --log-level=3')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from studyqueues.learning_window import LearningWindow
from scripts.check_learning_ui import js,wait,async_js


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--screen',choices=('home','material','check','expired','code'),default='home')
    parser.add_argument('--width',type=int,default=1280)
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    app=QApplication([])
    app.setQuitOnLastWindowClosed(False)
    profile=args.output.parent/('render-profile-'+uuid4().hex)
    window=LearningWindow(profile,demo=True)
    window.resize(args.width,800 if args.width<600 else 900)
    window.show()
    wait(lambda:js(window,'window.learningReady') is True)
    if args.screen!='home':
        js(window,"SQ.open('demo-reference')" if args.screen=='code' else "SQ.open('demo-limit')")
    if args.screen=='check':
        js(window,"(SQ.quick('demo-limit'),SQ.reveal(),SQ.grade('partial'))")
        js(window,"(document.getElementById('checkNote').value='Нужно точнее сформулировать порядок кванторов',SQ.checkDraft())")
    if args.screen=='expired':
        window.service.start('math')
        record=window.service.session
        record.pause();record.active_seconds=6000
        record.intervals=[{'start':record.started_at,'end':(datetime.fromisoformat(record.started_at)+timedelta(seconds=6000)).isoformat(),'seconds':6000}]
        window.service.checkpoint()
        async_js(window,"await SQ.request('state')")
    result=[0]
    def capture():
        if not window.grab().save(str(args.output)):result[0]=1
        if window.page.errors:
            print(window.page.errors);result[0]=1
        window.close()
        QTimer.singleShot(250,app.quit)
    QTimer.singleShot(2000,capture)
    app.exec()
    return result[0]


if __name__=='__main__':
    raise SystemExit(main())
