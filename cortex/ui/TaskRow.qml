import QtQuick
import QtQuick.Controls.Basic

Rectangle {
    id:r
    required property var entry
    property var sweep:ListView.view?.sweepControl
    property bool done:sweep?sweep.checked(entry):entry.status==="done"
    property color tone:entry.status==="failed"?win.red:done?win.cool:!["plan","done"].includes(entry.status)?win.dim:entry.main?win.hot:win.ink
    height:58;color:hover.containsMouse?"#252726":"transparent"
    Rectangle {width:parent.width;y:parent.height-1;height:1;color:"#333636"}
    Rectangle {anchors.verticalCenter:parent.verticalCenter;width:24;height:24;border.width:2;border.color:r.tone;color:r.done?win.cool:"transparent"
        T {anchors.centerIn:parent;font.pixelSize:16;color:r.done?win.color:r.tone;text:r.done?"✓":({failed:"×",moved:"→",skip:"–"})[r.entry.status]||""}
    }
    T {x:42;height:parent.height;width:parent.width-207-(r.entry.anchor?95:0);text:(r.entry.at?r.entry.at+"    ":"")+r.entry.title;opacity:r.entry.status==="plan"?1:.62;font.strikeout:r.entry.status==="skip";font.pixelSize:18}
    Tag {x:parent.width-162;width:132;height:parent.height;horizontalAlignment:Text.AlignRight;font.letterSpacing:0;color:r.tone
        text:({moved:"→ "+win.date(r.entry.movedTo),skip:"Неактуально",failed:"Не выполнено"})[r.entry.status]||r.entry.group||win.sub(r.entry.subject)||(r.entry.due?"До "+win.date(r.entry.due):({am:"Утро",pm:"Вечер"})[r.entry.block]||"")}
    T {text:"›";anchors.right:parent.right;height:parent.height;color:win.dim}
    TaskActions {entry:r.entry}
    Click {id:hover;onClicked:mouse=>{
        if(mouse.x<38 && ["plan","done"].includes(r.entry.status))cx.act("task",{id:r.entry.id,status:r.entry.status==="plan"?"done":"plan"})
        else win.edit(r.entry)
    }}
    Btn {objectName:r.entry.anchor?"source-"+r.entry.id:"";visible:!!r.entry.anchor;x:parent.width-254;anchors.verticalCenter:parent.verticalCenter
        width:87;height:32;size:14;tint:win.cool;selected:true;label:"Билет ↗";onClicked:win.returnTo(r.entry.anchor)}
}
