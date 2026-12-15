"""Run the isolated QML journey and capture both layouts in local_data."""
import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QUICK_BACKEND"] = "software"
os.environ["QT_SCALE_FACTOR"] = "1"

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QFontDatabase, QGuiApplication
from PySide6.QtQuick import QQuickItem
from PySide6.QtTest import QTest
from main import Focus, open_window

out = Path(__file__).resolve().parents[2] / 'local_data' / 'synapse'
out.mkdir(parents=True, exist_ok=True)
app = QGuiApplication([])
for font in ('segoeui.ttf segoeuib.ttf seguisb.ttf segmdl2.ttf arial.ttf arialbd.ttf arialbi.ttf '
             'ARIALNB.TTF ARIALN.TTF consola.ttf consolab.ttf msgothic.ttc').split():
    QFontDatabase.addApplicationFont(str(Path(os.environ["WINDIR"]) / "Fonts" / font))
now = 0
clock = Focus(lambda: now)
engine = open_window(clock)
window = engine.rootObjects()[0]
window.resize(1440, 900)


def capture(name):
    QTest.qWait(300)
    assert window.grabWindow().save(str(out / (name + ".png")))


def click(x, y):
    QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, QPoint(x, y))
    QTest.qWait(70)


capture("EVA")
click(1334, 40)
assert window.property("neon")
capture("NEON")
click(1198, 40)
click(200, 585)
assert window.property("page") == 1 and clock.subject == 1
click(110, 418)
now += 1200
clock.tick()
click(485, 422)
assert not window.property("strict")
click(361, 43)
now += 180
clock.tick()
click(248, 720)
assert clock.subject == 2
now += 420
clock.tick()
click(380, 40)
now += 600
clock.tick()
click(877, 38)
click(150, 676)
assert clock.walk and not clock.timer.isActive()
now += 600
clock.tick()
click(150, 676)
assert not clock.walk and not clock.timer.isActive()
assert clock.used == 2400 and clock.totals == [300, 1380, 720, 0, 0]
assert clock.by_mode == [1200, 1200]

click(705, 39)
click(732, 528)
for name, text in [('exercise', 'Приседания'), ('weight', '70'), ('reps', '10')]:
    field = window.findChild(QQuickItem, name)
    assert field.isVisible()
    field.setProperty('text', text)
click(720, 590)
assert window.findChild(QQuickItem, 'setList').property('count') == 1
capture('Journal')
click(1320, 38)
click(73, 585)
assert window.property("page") == 4
capture("Analytics")
click(79, 147)
click(1266, 406)
window.findChild(QQuickItem, "taskText").setProperty('text', 'Повторить определения')
click(1295, 462)
assert not window.property("adding")
window.resize(1040, 650)
capture("SmallNeon")
QTest.keyClick(window, Qt.Key_1, Qt.ControlModifier)
capture("SmallEva")
assert not window.property("neon")
clock.toggle()
now += 4000
clock.tick()
assert clock.used == sum(clock.totals) == sum(clock.by_mode) == 6000
assert not clock.timer.isActive()
print('Synapse journey passed')

