"""Build a private, offline Windows folder. Only explicitly listed code and assets
can enter the distribution. No database or user profile is ever packaged.
"""
from pathlib import Path
import shutil
import sys
import zipfile

import PySide6

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'local_data/cortex/CORTEX'
PY = Path(sys.base_prefix)
QT = Path(PySide6.__file__).parent
VERSION = f'{sys.version_info.major}{sys.version_info.minor}'


def copy(path, target):
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(path,target)


def collect(directory, target, patterns, exclude=()):
    for pattern in patterns.split():
        for path in directory.glob(pattern):
            rel = path.relative_to(directory)
            if set(exclude).intersection(rel.parts) or '__pycache__' in rel.parts:
                continue
            if path.is_file() and path.suffix not in ('.pyc','.pdb','.lib'):
                copy(path,target/rel)


def assemble():
    if sys.platform!='win32':
        raise RuntimeError('Сборка требует Windows.')
    OUT.mkdir(parents=True,exist_ok=False)
    runtime = OUT / 'runtime'
    collect(PY,runtime,'python.exe pythonw.exe python*.dll vcruntime*.dll LICENSE.txt DLLs/*.pyd DLLs/*.dll')
    collect(PY/'Lib',runtime/'Lib','**/*.py',('site-packages','test','idlelib','tkinter','ensurepip','venv','turtledemo'))
    (runtime/f'python{VERSION}._pth').write_text('..\n.\nLib\nDLLs\nLib/site-packages\n',encoding='ascii')
    packages=runtime/'Lib/site-packages'
    collect(QT.parent,packages,'shiboken6/*.dll shiboken6/*.pyd shiboken6/*.py shiboken6-*.dist-info/licenses/**/* pyside6*.dist-info/licenses/**/*')
    collect(QT,packages/'PySide6',
            '*.py pyside*.dll msvcp*.dll concrt*.dll vcruntime*.dll opengl32sw.dll '
            'QtCore.pyd QtWidgets.pyd QtGui.pyd QtQuick.pyd QtQml.pyd QtNetwork.pyd QtOpenGL.pyd QtTest.pyd '
            'Qt6Core.dll Qt6Gui.dll Qt6Widgets.dll Qt6Network.dll Qt6OpenGL.dll Qt6Svg.dll Qt6Test.dll '
            'Qt6Qml*.dll Qt6Quick.dll Qt6QuickTemplates2.dll Qt6QuickLayouts.dll Qt6QuickControls2*.dll '
            'Qt6QuickShapes.dll Qt6QuickEffects.dll Qt6QuickVectorImage*.dll '
            'plugins/platforms/qwindows.dll plugins/platforms/qoffscreen.dll plugins/imageformats/qsvg.dll '
            'plugins/imageformats/qjpeg.dll plugins/imageformats/qgif.dll plugins/imageformats/qwebp.dll '
            'plugins/iconengines/*.dll qml/QtQml/**/* qml/QtQuick/* qml/QtQuick/Window/**/* '
            'qml/QtQuick/Templates/**/* qml/QtQuick/Layouts/**/* qml/QtQuick/Controls/* '
            'qml/QtQuick/Controls/Basic/**/* qml/QtQuick/Controls/impl/**/*')
    refresh_code()


def refresh_code():
    collect(ROOT,OUT,'LICENSE THIRD_PARTY_NOTICES.md cortex/*.py cortex/ui/*.qml cortex/ui/*.js cortex/ui/*.svg '
            'cortex/data/*.py cortex/assets/demo.json cortex/assets/vendor/*.txt '
            'cortex/assets/vendor/*.js cortex/assets/vendor/katex/*.js cortex/assets/vendor/manifest.json')
    for name in ('StartCortex.cmd','StartCortexDemo.cmd','ImportCortex.cmd'):
        script=(ROOT/name).read_text('utf8').replace('.venv\\Scripts','runtime')
        (OUT/name).write_text(script,encoding='ascii')


def pack():
    if not (OUT/'StartCortex.cmd').is_file():
        raise FileNotFoundError('Сначала выполните сборку.')
    if (OUT/'studyqueues').exists():
        raise RuntimeError('Соберите CORTEX в новой папке без файлов прежней версии.')
    refresh_code()
    copy(ROOT/'docs/CORTEX_GUIDE.md',OUT/'CORTEX_GUIDE.md')
    archive = OUT.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for path in sorted(OUT.rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts:
                if path.suffix in ('.sqlite3','.db','.sqlite','.log'):
                    raise ValueError('Неожиданные данные в папке сборки.')
                z.write(path,path.relative_to(OUT.parent))
    print(archive,archive.stat().st_size)


if __name__=='__main__':
    if '--pack' in sys.argv:
        pack()
    else:
        assemble()
