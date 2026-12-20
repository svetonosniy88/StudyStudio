import argparse
from datetime import datetime
import os
from pathlib import Path
import sys
import shiboken6
import tempfile

from PySide6.QtCore import QLockFile, QUrl, QStandardPaths
from PySide6.QtGui import QFontDatabase, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtWidgets import QApplication, QMessageBox, QFileDialog

from .bridge import Bridge
from .wheel import WheelKeys
from .clock import workday
from .storage import open_profile

UI = Path(__file__).parent / 'ui'


def window(bridge, windowed=False, splash=True):
    engine = QQmlApplicationEngine()
    ctx = engine.rootContext()
    ctx.setContextProperty('cx',bridge)
    ctx.setContextProperty('windowed',windowed)
    ctx.setContextProperty('showBoot',splash and bridge.store.settings['splash'])
    engine.wheel_keys = WheelKeys(engine)
    ctx.setContextProperty('wheelKeys', engine.wheel_keys)
    engine.load(QUrl.fromLocalFile(str(UI / 'Main.qml')))
    if not engine.rootObjects():
        raise RuntimeError('Не удалось загрузить интерфейс.')
    engine.rootObjects()[0].installEventFilter(engine.wheel_keys)
    return engine


def fonts():
    if os.name=='nt':
        for name in ('segoeui.ttf segoeuib.ttf seguisb.ttf segmdl2.ttf arial.ttf arialbd.ttf arialbi.ttf '
                     'ARIALNB.TTF ARIALN.TTF consola.ttf consolab.ttf msgothic.ttc cambria.ttc').split():
            QFontDatabase.addApplicationFont(str(Path(os.environ['WINDIR'])/'Fonts'/name))


def main():
    parser = argparse.ArgumentParser(description='CORTEX')
    parser.add_argument('--demo',action='store_true')
    parser.add_argument('--windowed',action='store_true')
    parser.add_argument('--data-dir',type=Path)
    parser.add_argument('--import-db',type=Path)
    parser.add_argument('--choose-snapshot',action='store_true')
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    app.setApplicationName('CORTEX')
    app.setWindowIcon(QIcon(str(UI/'cortex.svg')))
    fonts()
    if args.choose_snapshot:
        name,_ = QFileDialog.getOpenFileName(None,'Открыть копию CORTEX или Study Studio','','SQLite (*.sqlite3)')
        if not name:
            return 0
        args.import_db=Path(name)
    temp = tempfile.TemporaryDirectory() if args.demo else None
    local = Path(QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation))
    path = Path(temp.name) if temp else (args.data_dir or local/'CORTEX')
    try:
        path.mkdir(parents=True,exist_ok=True)
        lock = QLockFile(str(path/'.cortex.lock'))
        if not lock.tryLock(0):
            raise RuntimeError('Этот профиль уже открыт.')
        store = open_profile(path,workday(datetime.now()),args.import_db,args.demo)
        bridge = Bridge(store)
        engine = window(bridge,args.windowed)
        result = app.exec()
        if not bridge.close():
            raise RuntimeError('Не удалось сохранить профиль при выходе.')
        shiboken6.delete(engine)
        store.close()
        lock.unlock()
        return result
    except Exception as e:
        QMessageBox.critical(None,'CORTEX',str(e))
        return 1


if __name__ == '__main__':
    sys.exit(main())
