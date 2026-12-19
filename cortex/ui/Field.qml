import QtQuick
import QtQuick.Controls.Basic

TextField {
    height:44; font.family:"Segoe UI";font.pixelSize:19;color:win.ink
    leftPadding:12;placeholderTextColor:win.dim;selectByMouse:true
    background:Rectangle {color:win.color;border.color:parent.activeFocus?win.hot:win.line}
}
