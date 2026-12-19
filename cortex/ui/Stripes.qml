import QtQuick
import QtQuick.Controls.Basic

Row {
    property color tint:win.accent
    property int n:7
    spacing:5
    Repeater {model:parent.n;Rectangle {width:5;height:parent.height;rotation:24;color:parent.tint}}
}
