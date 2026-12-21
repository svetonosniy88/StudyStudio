"""Keep the hold gesture on the main window, including when editing text."""
from PySide6.QtCore import QEvent, QObject, QPoint, Qt, Signal, Slot
from PySide6.QtGui import QCursor


class WheelKeys(QObject):
    navigate = Signal(int)
    pressed = Signal()
    released = Signal()
    cancelled = Signal()
    moved = Signal(float, float)

    @Slot(QObject)
    def center(self, window):
        point = QPoint(window.width() // 2, window.height() // 2)
        QCursor.setPos(window.mapToGlobal(point))

    def eventFilter(self, window, event):
        kind = event.type()
        # A newly visible MouseArea can report the old hover position on show.
        # Only actual window motion may arm a sector after centering the cursor.
        if kind == QEvent.MouseMove and window.property('wheelOpen'):
            point = event.position()
            self.moved.emit(point.x(), point.y())
            return True
        if kind == QEvent.MouseButtonPress and event.button() in (Qt.BackButton, Qt.ForwardButton):
            self.navigate.emit(-1 if event.button() == Qt.BackButton else 1)
            return True
        if kind == QEvent.WindowDeactivate:
            self.cancelled.emit()
            return False
        if kind not in (QEvent.KeyPress, QEvent.KeyRelease):
            return False
        key = event.key()
        # Physical K is Л on a Russian keyboard.
        k = key in (Qt.Key_K, ord('Л'), ord('л')) or event.nativeVirtualKey() == 0x4B
        if window.property('wheelOpen'):
            if kind == QEvent.KeyPress and key == Qt.Key_Escape:
                self.cancelled.emit()
            elif kind == QEvent.KeyRelease and not event.isAutoRepeat() and (k or key == Qt.Key_Control):
                self.released.emit()
            return True
        if (kind == QEvent.KeyPress and k and event.modifiers() == Qt.ControlModifier
                and not window.property('modal') and not window.property('boot')):
            if not event.isAutoRepeat():
                self.pressed.emit()
            return True
        return False
