"""Isolated Qt Quick concept. No production profile, network or persistent writes."""
from datetime import datetime
from pathlib import Path
import sys
import time

from PySide6.QtCore import QObject, QTimer, Signal, Slot, Property, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow


class Focus(QObject):
    changed = Signal()

    def __init__(self, now=time.monotonic):
        super().__init__()
        self.now = now
        self.since = None
        self.used = 0.0
        self.totals = [0.0] * 5
        self.by_mode = [0.0, 0.0]
        self.strict = True
        self.subject = 0
        self.grace = 0.0
        self.walk = False
        self.log = []
        self.timer = QTimer(self, interval=200)
        self.timer.timeout.connect(self.tick)

    def sync(self):
        if self.since is None:
            return
        now = self.now()
        delta = min(max(0, now - self.since), 6000 - self.used)
        self.since = now
        self.used += delta
        self.by_mode[0 if self.strict else 1] += delta
        if self.grace:
            part = min(self.grace, delta)
            self.totals[self.subject] += part
            self.grace -= part
            delta -= part
            if not self.grace:
                self.subject = 0
        self.totals[self.subject] += delta
        if self.used >= 6000:
            self.stop()

    def stop(self):
        self.timer.stop()
        self.since = None

    def tick(self):
        before = int(self.used)
        self.sync()
        if int(self.used) != before:
            self.changed.emit()

    @Slot()
    def toggle(self):
        if self.walk or self.used >= 6000:
            return
        if self.since is None:
            self.since = self.now()
            self.timer.start()
        else:
            self.sync()
            self.stop()
        self.changed.emit()

    @Slot(int)
    def choose(self, subject):
        if self.walk:
            return
        self.sync()
        if subject:
            self.subject = subject
            self.grace = 0.0
        elif self.subject and not self.grace:
            if self.used or self.since is not None:
                self.grace = 300.0
            else:
                self.subject = 0
        self.changed.emit()

    @Slot(bool)
    def mode(self, strict):
        self.sync()
        self.strict = strict
        self.changed.emit()

    @Slot()
    def walking(self):
        self.sync()
        self.stop()
        self.walk = not self.walk
        self.log.append(datetime.now().strftime('%H:%M') + ('    Вышел на прогулку' if self.walk else '    Вернулся с прогулки'))
        self.changed.emit()

    @Property("QVariantMap", notify=changed)
    def data(self):
        return dict(seconds=int(self.used), running=self.since is not None, subject=self.subject,
                    grace=self.grace, walk=self.walk, log=self.log, totals=self.totals,
                    strict=self.strict, modes=self.by_mode)


def open_window(clock):
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("sessionClock", clock)
    engine.load(QUrl.fromLocalFile(str(Path(__file__).with_name("Main.qml").resolve())))
    if not engine.rootObjects():
        raise RuntimeError("Cannot load Main.qml")
    return engine


if __name__ == '__main__':
    app = QGuiApplication(sys.argv)
    clock = Focus()
    engine = open_window(clock)
    sys.exit(app.exec())

