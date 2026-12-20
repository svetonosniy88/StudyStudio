import QtQuick

Item {
    id:meter
    required property var value
    property bool compact:false
    property bool details:false
    property color tone:[win.dim,win.cool,win.cool,win.gold,win.red][value.level]
    height:compact?32:62
    Tag {
        height:24;width:compact?89:138;verticalAlignment:Text.AlignVCenter
        text:meter.value.label+(meter.details?"   ›":"");color:meter.tone;font.letterSpacing:0
        font.pixelSize:meter.compact?14:17
    }
    T {
        visible:!meter.compact;x:128;height:24;width:parent.width-232
        color:win.ink;font.pixelSize:16
        text:"Основные  "+meter.value.main+" / "+win.db.settings.dayMain+
             "     Все дела  "+meter.value.count+" / "+win.db.settings.dayCount+
             "     Лимит  "+win.span(win.db.settings.dayMinutes)
    }
    Tag {
        anchors.right:parent.right;height:24;font.letterSpacing:0;color:meter.tone
        text:(meter.value.estimated?"≈ ":"")+win.span(meter.value.total)
        font.pixelSize:meter.compact?13:17
    }
    Row {
        y:28;spacing:3
        Repeater {
            model:meter.compact?20:48
            Rectangle {
                required property int index
                width:(meter.width+3)/(meter.compact?20:48)-3;height:5
                color:index<meter.value.ratio*(meter.compact?20:48)?meter.tone:win.line
            }
        }
    }
    T {
        visible:!meter.compact;y:39;width:parent.width;height:22;font.pixelSize:15;color:win.dim
        text:"Задано "+win.span(meter.value.explicit)+"   ·   Оценка "+win.span(meter.value.estimated)+
             "   ·   Дорога "+win.span(meter.value.travel)+"   ·   Осталось "+win.span(meter.value.remaining)
    }
}
