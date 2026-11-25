"""Native host for the accepted multi-module interface."""
import json
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory

from PySide6.QtCore import QEvent, QObject, Signal, Slot, QTimer, QUrl, Qt, QSaveFile, QIODevice
from PySide6.QtGui import QColor, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QMainWindow, QFileDialog, QMessageBox, QWidget
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineProfile
from PySide6.QtWebChannel import QWebChannel

from .learning_window import LocalRequests, LearningPage
from .learning_store import encoded
from .studio_store import StudioStore, ident, text, DOMAINS
from .studio_service import StudioService
from .studio_backup import prepare_restore, replace_database

WEB_ROOT=Path(__file__).with_name('studio_web').resolve()
INLINE_IMAGE = re.compile(r'!\[([^\]\n]*)\]\(data:image/[\w.+-]+;base64,[\w+/=\s]+\)', re.IGNORECASE)


def material_clipboard_text(material):
    labels = ('Ответ', 'Объяснение') if material['kind'] == 'theory' else ('Задания', 'Теория и примеры')
    sections = [f"# {material['title']}"]
    for label, field in zip(labels, ('main', 'explanation')):
        body = material[field].strip()
        if body:
            body = INLINE_IMAGE.sub(lambda match: f'[Иллюстрация: {match[1]}]' if match[1] else '[Иллюстрация]', body)
            sections.append(f'## {label}\n\n{body}')
    return '\n\n'.join(sections)


class StudioBridge(QObject):
    clocksChanged=Signal(str)
    fullscreenChanged=Signal(bool)

    def __init__(self, window):
        super().__init__(window)
        self.window=window

    @Slot(str, str, result=str)
    def command(self,name,payload):
        w=self.window;store=w.store
        try:
            if len(payload)>12_000_000:raise ValueError('Слишком большой запрос.')
            data=json.loads(payload)
            if not isinstance(data,dict):raise ValueError('Некорректный запрос.')
            result=None
            if name=='bootstrap':
                if w.demo and not store.pref('initialized',store.pref('demo_seeded',False)):
                    package=data['catalogue']
                    package['format']='studyqueues-learning-1'
                    store.import_package(package)
                    state=data['state'];events=state.pop('sessions',[])
                    allowed=set(DOMAINS)|{'marks','attempts','selectedTask','workoutId','meditationMinutes','analytics'}
                    store.save_changes({k:v for k,v in state.items() if k in allowed})
                    with store.db:
                        for event in events:
                            store.db.execute('INSERT OR IGNORE INTO studio_activity VALUES (?,?,?,0)',(event['id'],event['kind'],encoded({'event':event})))
                        store.put_pref('demo_seeded',True)
                with store.db:store.put_pref('initialized',True)
                result=w.snapshot()
            elif name=='state':result=w.snapshot()
            elif name=='history':result=store.history()
            elif name=='toggle-fullscreen':
                w.toggle_fullscreen()
            elif name=='copy-material':
                material=store.material(ident(data['id']))
                QGuiApplication.clipboard().setText(material_clipboard_text(material))
            elif name=='copy-text':
                QGuiApplication.clipboard().setText(text(data['text'],12_000_000))
            elif name=='save':
                if data['revision']!=store.pref('revision',0):raise ValueError('Данные изменились. Сохраните черновик и перезапустите окно.')
                revision=store.save_changes(data['changes'],data.get('knownSessions'))
                result={'revision':revision}
                if {'tasks','selectedTask'} & data['changes'].keys():
                    w.service.select_task()
                    result['timers']=w.service.timers()
            elif name=='timer':
                had_meditation = 'meditation' in w.service.clocks
                event=w.service.command(data['action'],data)
                w.update_clock_polling()
                result={'event':event,'timers':w.service.timers()}
                if event is not None or (had_meditation and 'meditation' not in w.service.clocks):
                    result['sessions']=store.history()
            elif name=='catalogue':
                self.edit_catalogue(data)
                result={'catalogue':store.catalogue(),'marks':store.state()['marks']}
            elif name=='import-materials':
                path,_=QFileDialog.getOpenFileName(w,'Учебные материалы','','JSON (*.json)')
                if path:
                    source=Path(path)
                    if source.stat().st_size>20_000_000:raise ValueError('Пакет больше 20 МБ.')
                    store.import_package(json.loads(source.read_text(encoding='utf-8-sig')))
                result={'catalogue':store.catalogue(),'marks':store.state()['marks']}
            elif name=='export-text':
                filename=Path(text(data['filename'],200)).name
                path,_=QFileDialog.getSaveFileName(w,'Сохранить файл',filename,'Markdown (*.md);;JSON (*.json)')
                if path:self.write_file(path,text(data['text'],12_000_000))
                result=bool(path)
            elif name=='backup':
                path,_=QFileDialog.getSaveFileName(w,'Резервная копия','StudyQueues.sqlite3','SQLite (*.sqlite3)')
                if path:
                    if Path(path).resolve()==store.path.resolve():raise ValueError('Выберите другой файл.')
                    w.service.checkpoint();store.backup(path)
                result=bool(path)
            elif name=='restore':
                path,_=QFileDialog.getOpenFileName(w,'Восстановить резервную копию','','SQLite (*.sqlite3)')
                if path:
                    if Path(path).resolve()==store.path.resolve():raise ValueError('Выберите резервную копию, а не открытую базу.')
                    with TemporaryDirectory(prefix='restore-',dir=store.directory) as staged:
                        counts=prepare_restore(path,staged)
                        message=(f"В копии: {counts['materials']} материалов, {counts['sessions']} занятий, "
                                 f"{counts['tasks']} задач, {counts['workouts']} тренировок.\n\n"
                                 'Заменить текущий профиль? Перед заменой будет сохранена его резервная копия. Таймеры восстановятся на паузе.')
                        if QMessageBox.question(w,'Восстановление',message,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:
                            replace_database(w,staged)
                            result=True
            elif name=='close-ready':
                w.finish_close()
            elif name=='close-cancel':
                w._collecting=False
            else:raise ValueError('Неизвестная команда.')
            w.last_error=None
            return encoded({'ok':True,'result':result})
        except (ValueError,KeyError,TypeError,IndexError,OSError,sqlite3.Error) as error:
            w.last_error=str(error)
            return encoded({'ok':False,'error':str(error)})

    def write_file(self,path,contents):
        output=QSaveFile(path)
        if not output.open(QIODevice.WriteOnly):raise OSError(output.errorString())
        data=contents.encode('utf-8')
        if output.write(data)!=len(data):output.cancelWriting();raise OSError(output.errorString())
        if not output.commit():raise OSError(output.errorString())

    def edit_catalogue(self,data):
        store=self.window.store;kind=data['kind'];row=data['row'];key=ident(row['id'])
        title=text(row['title'],500,False).strip()
        with store.db:
            if kind=='subject':
                store.db.execute('INSERT INTO subjects(id,name,short,color,symbol) VALUES (?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,short=excluded.short',
                                 (key,title,title[:24],'#b3d9f2','∑'))
            elif kind=='topic':
                subject=ident(row['subject_id'])
                if not store.db.execute('SELECT 1 FROM subjects WHERE id=?',(subject,)).fetchone():raise ValueError('Предмет не найден.')
                position=store.db.execute('SELECT COALESCE(MAX(position),0)+1 FROM topics WHERE subject_id=?',(subject,)).fetchone()[0]
                store.db.execute('INSERT INTO topics VALUES (?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title',(key,subject,title,position))
            elif kind=='material':
                topic=ident(row['topic_id']);material_kind=row['kind']
                if material_kind not in ('theory','practice'):raise ValueError('Неизвестный вид материала.')
                if not store.db.execute('SELECT 1 FROM topics WHERE id=?',(topic,)).fetchone():raise ValueError('Тема не найдена.')
                for field in ('question','main','explanation'):text(row[field],500000)
                existing=store.db.execute('SELECT kind,number FROM materials WHERE id=?',(key,)).fetchone()
                if existing and existing['kind']!=material_kind:raise ValueError('Вид существующего материала сохраняется.')
                number=existing['number'] if existing else store.db.execute('SELECT COALESCE(MAX(m.number),0)+1 FROM materials m JOIN topics t ON t.id=m.topic_id WHERE t.subject_id=(SELECT subject_id FROM topics WHERE id=?) AND m.kind=?',(topic,material_kind)).fetchone()[0]
                requires=row.get('requires',[])
                for ref in requires:
                    material=store.material(ident(ref))
                    if material['kind']!='theory' or material_kind!='practice':raise ValueError('Практика связывается с теорией.')
                store.db.execute('INSERT INTO materials(id,topic_id,kind,number,title,question,main,explanation) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title,question=excluded.question,main=excluded.main,explanation=excluded.explanation',
                                 (key,topic,material_kind,number,title,row['question'],row['main'],row['explanation']))
                store.db.execute('DELETE FROM dependencies WHERE practice_id=?',(key,))
                store.db.executemany('INSERT INTO dependencies VALUES (?,?)',[(key,ref) for ref in requires])
            else:raise ValueError('Неизвестный раздел каталога.')


class StudioView(QWebEngineView):
    def eventFilter(self, watched, event):
        if event.type() in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease) and (
            isinstance(watched, QWidget) and (watched is self or self.isAncestorOf(watched))
        ):
            direction = {Qt.BackButton: -1, Qt.ForwardButton: 1}.get(event.button())
            if direction is not None:
                if event.type() == QEvent.MouseButtonRelease:
                    self.page().runJavaScript(f'history.go({direction})')
                return True
        return super().eventFilter(watched, event)

    def contextMenuEvent(self,event):
        request=self.lastContextMenuRequest()
        if request and request.isContentEditable():
            menu=self.createStandardContextMenu()
            menu.exec(event.globalPos())
            menu.deleteLater()
        else:event.ignore()


class StudioWindow(QMainWindow):
    def __init__(self,directory,demo=False):
        super().__init__()
        self.demo=demo;self.store=StudioStore(directory);self.service=StudioService(self.store)
        self.last_error=None;self._closing=False;self._collecting=False;self.ticks=0
        self._windowed_maximized=False
        self.setWindowTitle('Study Studio · '+('Демонстрация' if demo else 'Пространство'))
        self.resize(1360,900);self.setMinimumSize(780,620)
        geometry=self.store.pref('window')
        if geometry:
            self.resize(max(780,min(geometry['width'],3840)),max(620,min(geometry['height'],2160)))
            if geometry.get('maximized'):self.setWindowState(Qt.WindowMaximized)
        self.view=StudioView(self)
        self.profile=QWebEngineProfile(self)
        self.interceptor=LocalRequests(self.profile,WEB_ROOT)
        self.profile.setUrlRequestInterceptor(self.interceptor)
        self.profile.downloadRequested.connect(lambda item:item.cancel())
        self.page=LearningPage(self.profile,self.view,WEB_ROOT)
        self.page.setBackgroundColor(QColor('#111f2b'));self.view.setPage(self.page)
        QApplication.instance().installEventFilter(self.view)
        self.channel=QWebChannel(self.page);self.bridge=StudioBridge(self)
        self.channel.registerObject('desktop',self.bridge);self.page.setWebChannel(self.channel)
        self.setCentralWidget(self.view)
        self.fullscreen_shortcut=QShortcut(QKeySequence('F11'),self)
        self.fullscreen_shortcut.activated.connect(self.toggle_fullscreen)
        self.view.setUrl(QUrl.fromLocalFile(str(WEB_ROOT/'index.html')))
        self.timer=QTimer(self)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.tick)

    def snapshot(self):
        state=self.store.state();state['timers']=self.service.timers()
        return {'state':state,'catalogue':self.store.catalogue(),'revision':self.store.pref('revision',0),
                'demo':self.demo,'fullscreen':self.isFullScreen()}

    def toggle_fullscreen(self):
        if self.isFullScreen():
            if self._windowed_maximized:
                self.showMaximized()
            else:
                self.showNormal()
        else:
            self._windowed_maximized=self.isMaximized()
            self.showFullScreen()
        self.bridge.fullscreenChanged.emit(self.isFullScreen())

    def tick(self):
        try:
            changed=self.service.tick()
            self.ticks+=1
            self.update_clock_polling()
            if self.timer.isActive() and self.ticks%20==0:
                self.service.checkpoint()
            self.bridge.clocksChanged.emit(encoded({'timers':self.service.timers(),'changed':changed}))
        except (OSError,ValueError,sqlite3.Error) as error:
            for s,m in self.service.clocks.values():s.running=False
            self.update_clock_polling()
            if self.last_error!=str(error):
                self.last_error=str(error);self.bridge.clocksChanged.emit(encoded({'error':str(error)}))

    def update_clock_polling(self):
        running=any(session.running for session, _ in self.service.clocks.values())
        if running and not self.timer.isActive():
            self.timer.start()
        elif not running:
            self.timer.stop()

    def closeEvent(self,event):
        if self._closing:return super().closeEvent(event)
        event.ignore()
        if self._collecting:return
        self._collecting=True
        self.page.runJavaScript('window.desktopClose ? window.desktopClose() : false',self.close_started)

    def close_started(self,started):
        if started is not True:
            self.finish_close()

    def finish_close(self):
        try:self.service.close()
        except (OSError,ValueError,sqlite3.Error) as error:
            self._collecting=False
            QMessageBox.warning(self,'Сохранение',str(error));return
        normal=self.normalGeometry()
        maximized=self._windowed_maximized if self.isFullScreen() else self.isMaximized()
        geometry={'width':normal.width(),'height':normal.height(),'maximized':maximized}
        with self.store.db:self.store.put_pref('window',geometry)
        self._closing=True;self.timer.stop();self.store.close()
        QTimer.singleShot(0,self.close)
