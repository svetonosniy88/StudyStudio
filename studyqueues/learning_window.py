"""One native Qt window, local HTML view, explicit and restricted SQLite commands."""
import json
from pathlib import Path
import sqlite3

from PySide6.QtCore import QObject, Signal, Slot, QTimer, QUrl, Qt, QSaveFile, QIODevice
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QMainWindow, QFileDialog, QMessageBox
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineUrlRequestInterceptor
from PySide6.QtWebChannel import QWebChannel

from .learning_store import LearningStore, encoded
from .learning_service import LearningService

WEB_ROOT = Path(__file__).with_name('learning_web').resolve()


class LocalRequests(QWebEngineUrlRequestInterceptor):
    def __init__(self, parent=None, web_root=WEB_ROOT):
        super().__init__(parent)
        self.web_root = web_root.resolve()
        self.app_icon = Path(__file__).with_name('app.png').resolve()

    def interceptRequest(self, request):
        url = request.requestUrl()
        allowed = url.scheme() in ('qrc', 'data', 'blob')
        if url.isLocalFile():
            try:
                path = Path(url.toLocalFile()).resolve()
                allowed = path.is_relative_to(self.web_root) or path == self.app_icon
            except (OSError, ValueError):
                allowed = False
        request.block(not allowed)


class LearningPage(QWebEnginePage):
    def __init__(self, profile, parent, web_root=WEB_ROOT):
        super().__init__(profile, parent)
        self.errors = []
        self.web_root = web_root.resolve()

    def acceptNavigationRequest(self, url, kind, main_frame):
        return url.isLocalFile() and Path(url.toLocalFile()).resolve() == self.web_root / 'index.html'

    def javaScriptConsoleMessage(self, level, message, line, source):
        if level == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
            self.errors.append(f'{source}:{line}: {message}')


class LearningBridge(QObject):
    clockChanged = Signal(str)

    def __init__(self, window):
        super().__init__(window)
        self.window = window

    @Slot(str, str, result=str)
    def command(self, name, payload):
        try:
            if len(payload) > 300000:
                raise ValueError('Слишком большой запрос.')
            data = json.loads(payload)
            if not isinstance(data, dict):
                raise ValueError('Некорректный запрос.')
            service, store = self.window.service, self.window.store
            result = None
            if name == 'state':
                pass
            elif name == 'status':
                store.set_status(data['id'], data['status'], data['secured'], service.session.id if service.session else None)
            elif name == 'check':
                service.check(data)
            elif name == 'ui':
                store.set_ui(data['key'], data['value'])
                return encoded({'ok': True})
            elif name == 'start':
                service.start(data['subject'])
            elif name == 'pause':
                service.pause(force=data.get('force', False) is True)
            elif name == 'extend':
                service.extend(data['minutes'])
            elif name == 'finish':
                result = service.finish(str(data.get('note', ''))[:20000])
            elif name == 'correct':
                result = service.correct(data['id'], data['seconds'], data.get('reason', 'Забыл поставить на паузу'))
            elif name == 'undoCorrection':
                store.undo_correction(data['id'])
            elif name == 'training':
                service.begin_training(data['subject'], data['first'], data['last'])
            elif name == 'endTraining':
                store.set_ui('training', None)
            elif name == 'import':
                path, _ = QFileDialog.getOpenFileName(self.window, 'Добавить учебный пакет', '', 'Учебный пакет (*.json)')
                if path:
                    source = Path(path)
                    if source.stat().st_size > 20_000_000:
                        raise ValueError('Пакет больше 20 МБ. Разделите его на несколько частей.')
                    result = store.import_package(json.loads(source.read_text(encoding='utf-8-sig')))
            elif name == 'export':
                path, _ = QFileDialog.getSaveFileName(self.window, 'Экспорт учебной истории', 'StudyQueues-learning.json', 'JSON (*.json)')
                if path:
                    output = QSaveFile(path)
                    if not output.open(QIODevice.WriteOnly):
                        raise OSError(output.errorString())
                    payload = encoded(store.export()).encode('utf-8')
                    if output.write(payload) != len(payload):
                        output.cancelWriting()
                        raise OSError(output.errorString())
                    if not output.commit():
                        raise OSError(output.errorString())
                    result = 'Учебная история экспортирована.'
            elif name == 'backup':
                path, _ = QFileDialog.getSaveFileName(self.window, 'Резервная копия учебной базы', 'learning-backup.sqlite3', 'SQLite (*.sqlite3)')
                if path:
                    if Path(path).resolve() == store.path.resolve():
                        raise ValueError('Для резервной копии выберите другой файл.')
                    store.backup(path)
                    result = 'Резервная копия сохранена.'
            else:
                raise ValueError('Неизвестное действие.')
            self.window.last_error = None
            return encoded({'ok': True, 'data': service.snapshot(), 'result': result})
        except (ValueError, KeyError, TypeError, IndexError, OSError, sqlite3.Error) as error:
            self.window.last_error = str(error)
            return encoded({'ok': False, 'error': f'Не удалось сохранить действие: {error}'})


class LearningWindow(QMainWindow):
    def __init__(self, directory, demo=False):
        super().__init__()
        self.store = LearningStore(directory)
        if demo and not self.store.ui('demo_seeded'):
            # The package contains teaching examples, never the owner's tasks or progress.
            package = json.loads((WEB_ROOT / 'demo.json').read_text(encoding='utf-8'))
            self.store.import_package(package)
            with self.store.db:
                self.store.db.execute('INSERT OR REPLACE INTO ui VALUES (?,?)', ('demo_seeded', 'true'))
        self.service = LearningService(self.store)
        self.setWindowTitle('StudyQueues 2.0 · Учебное пространство')
        self.resize(1280, 900)
        self.setMinimumSize(390, 560)
        self.last_error = None
        self.ready = False
        self._closing = False
        self._collecting = False
        self.ticks = 0
        self.view = QWebEngineView(self)
        self.profile = QWebEngineProfile(self)  # Off-the-record: SQLite owns durable data.
        self.interceptor = LocalRequests(self.profile)
        self.profile.setUrlRequestInterceptor(self.interceptor)
        self.profile.downloadRequested.connect(lambda download: download.cancel())
        self.page = LearningPage(self.profile, self.view)
        self.page.setBackgroundColor(QColor('#090e1b'))
        self.view.setPage(self.page)
        self.view.setContextMenuPolicy(Qt.NoContextMenu)
        self.channel = QWebChannel(self.page)
        self.bridge = LearningBridge(self)
        self.channel.registerObject('backend', self.bridge)
        self.page.setWebChannel(self.channel)
        self.view.loadFinished.connect(self._loaded)
        self.setCentralWidget(self.view)
        self.view.setUrl(QUrl.fromLocalFile(str(WEB_ROOT / 'index.html')))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(250)

    def _loaded(self, success):
        if not success:
            self.last_error = 'Не удалось открыть локальный учебный интерфейс.'

    def _tick(self):
        try:
            changed = self.service.tick()
            self.ticks += 1
            if self.service.session and (changed or self.ticks % 20 == 0):
                self.service.checkpoint()
            self.bridge.clockChanged.emit(encoded(self.service.timer_state()))
        except (ValueError, OSError, sqlite3.Error) as error:
            if self.service.session:
                self.service.session.running = False
            message = str(error)
            if self.last_error != message:
                self.last_error = message
                self.bridge.clockChanged.emit(encoded({'error': message}))

    def closeEvent(self, event):
        if self._closing:
            return super().closeEvent(event)
        event.ignore()
        if self._collecting:
            return
        self._collecting = True
        self.page.runJavaScript('JSON.stringify(window.SQ ? SQ.collectDrafts() : null)', self._finish_close)

    def _finish_close(self, drafts):
        try:
            if isinstance(drafts, str):
                drafts = json.loads(drafts)
            if isinstance(drafts, dict):
                for key, value in drafts.items():
                    self.store.set_ui(key, value)
            self.service.close()
        except (ValueError, OSError, sqlite3.Error) as error:
            self._collecting = False
            self.last_error = str(error)
            QMessageBox.warning(self, 'Занятие не сохранено', f'Окно осталось открытым. Повторите закрытие после устранения ошибки.\n{error}')
            return
        self._closing = True
        self.timer.stop()
        self.store.close()
        self.close()
