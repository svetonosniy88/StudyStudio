import QtQuick
import QtQuick.Controls.Basic

ComboBox {
    id:p
    height:44;width:200
    property int size:16
    contentItem:T {text:p.displayText;font.pixelSize:p.size;leftPadding:7;color:win.ink}
    background:Rectangle {color:win.color;border.color:p.activeFocus?win.hot:win.line}
    indicator:T {x:parent.width-21;y:7;text:"⌄";color:win.hot}
    delegate: ItemDelegate {
        id:row
        required property int index
        width:p.width;height:39
        contentItem:T {text:p.textAt(row.index);font.pixelSize:p.size}
        background:Rectangle {color:row.hovered?win.line:win.panel}
    }
    popup:Popup {
        y:p.height; width:p.width;padding:1
        height:Math.min(221,p.count*39+2)
        contentItem:ListView {clip:true;model:p.popup.visible?p.delegateModel:null;currentIndex:p.highlightedIndex;ScrollIndicator.vertical:ScrollIndicator{}}
        background:Rectangle {color:win.color;border.color:win.line}
    }
}
