import QtQuick
import QtQuick.Controls.Basic

MouseArea {
    id:zone
    required property var entry
    objectName:"actions-"+(entry?.id||"")
    anchors.fill:parent
    acceptedButtons:Qt.RightButton
    enabled:!!entry && entry.status!=="moved"
    onClicked:{popup.active=true;popup.item.popup()}
    Loader {
        id:popup
        active:false
        sourceComponent:Menu {
            width:249
            background:Rectangle {color:win.panel;border.color:win.line}
            component ActionItem:MenuItem {
                objectName:"action-"+text
                id:action
                height:42
                contentItem:T {leftPadding:12;text:action.text;color:action.highlighted?win.hot:win.ink}
                background:Rectangle {color:action.highlighted?"#39271e":win.panel}
            }
            ActionItem {text:"Редактировать";onTriggered:win.edit(zone.entry)}
            ActionItem {text:"Копировать";onTriggered:{win.copiedTask=win.copyOf(zone.entry);win.toast("Скопировано · ПКМ в календаре")}}
            ActionItem {text:"Дублировать…";onTriggered:win.edit(win.copyOf(zone.entry))}
            ActionItem {text:"Перенести…";onTriggered:win.edit(Object.assign({},zone.entry,{moveFocus:true}))}
            ActionItem {text:"Неактуально";enabled:zone.entry?.status!=="skip";onTriggered:cx.act("task",{id:zone.entry.id,status:"skip"})}
            ActionItem {text:"Удалить…";onTriggered:win.form("Удалить задачу",zone.entry)}
        }
    }
}
