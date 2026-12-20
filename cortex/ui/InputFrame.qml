import QtQuick

Rectangle {
    id:frame
    color:win.color;border.color:parent.activeFocus?win.hot:win.line
    Rectangle {
        visible:frame.parent.automatic && !frame.parent.modifiedByUser && frame.parent.enabled
        x:3;y:3;width:4;height:12;color:win.cool
    }
}
