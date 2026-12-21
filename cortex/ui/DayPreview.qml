import QtQuick
import QtQuick.Controls.Basic

Plate {
    id:preview
    frame:true
    property int minute:Math.round(cursor.value)
    property var plan:{
        const selected=win.db.current
        return cx.query("timeline",{minute:minute,day:selected.day})
    }
    function time(m){
        return String(Math.floor(m/60)).padStart(2,"0")+":"+String(m%60).padStart(2,"0")
    }
    function delta(n){return n<0?"—":n===0?"Сейчас":n+" мин"}
    Heading {x:32;y:27;text:win.db.current.title}
    Tag {x:287;y:28;text:preview.time(preview.minute);color:win.hot;font.pixelSize:27}
    Row {
        anchors.right:parent.right;anchors.rightMargin:36;y:20;spacing:60
        Repeater {
            model:[["До выхода",preview.delta(preview.plan.nextLeave)],["До начала",preview.delta(preview.plan.nextStart)],["Свободно до полуночи",preview.plan.free+" мин"]]
            Column {
                required property var modelData
                Tag {text:parent.modelData[0]}
                Heading {text:parent.modelData[1];font.pixelSize:24;color:win.cool}
            }
        }
    }
    Item {
        x:40;y:106;width:parent.width-80;height:90
        Repeater {
            model:25
            Item {
                required property int index
                x:parent.width*index/24
                Rectangle {height:10;width:1;color:win.dim}
                Tag {y:-20;x:-9;visible:parent.index%2===0;text:String(parent.index).padStart(2,"0");font.pixelSize:14}
            }
        }
        Rectangle {y:17;width:parent.width;height:37;color:"#253732"}
        Repeater {
            model:preview.plan.blocks
            Item {
                required property var modelData
                x:parent.width*Math.max(0,modelData.begin)/1440
                y:17;width:parent.width*(Math.min(1440,modelData.end)-Math.max(0,modelData.begin))/1440;height:37
                Rectangle {anchors.fill:parent;color:"#784a2a"}
                Rectangle {x:Math.max(0,parent.modelData.start-Math.max(0,parent.modelData.begin))*parent.parent.width/1440
                    width:parent.width-x;height:37;color:win.hot}
            }
        }
        Rectangle {x:0;width:cursor.visualPosition*parent.width;y:17;height:37;color:"#aa101112"}
        Slider {
            id:cursor;objectName:"previewTime";x:-7;width:parent.width+14;height:78
            from:0;to:1439;stepSize:1;snapMode:Slider.SnapAlways;value:480;padding:0
            background:Item {}
            handle:Item {
                x:cursor.visualPosition*(cursor.width-width);width:14;height:72
                Rectangle {x:6;height:64;width:2;color:win.ink}
                Rectangle {y:57;width:14;height:14;rotation:45;color:win.ink}
            }
        }
    }
    Tag {x:34;y:206;text:"РАСПИСАНИЕ";color:win.hot}
    Tag {x:990;y:206;text:"СВОБОДНЫЕ ПРОМЕЖУТКИ";color:win.cool}
    ListView {
        x:32;y:245;width:910;height:406;clip:true
        model:preview.plan.blocks
        ScrollBar.vertical:ScrollBar {}
        delegate:Rectangle {
            required property var modelData
            property int now:preview.minute
            property bool active:now>=modelData.begin && now<modelData.end
            width:885;height:60;color:active?"#37261e":"transparent";opacity:now>=modelData.end ? .48 : 1
            Tag {x:8;height:60;text:parent.modelData.at;color:parent.active?win.hot:win.ink}
            T {x:92;height:60;width:447;text:parent.modelData.title}
            Tag {x:553;height:60;color:parent.active?win.hot:win.dim
                text:parent.now>=parent.modelData.end?"Прошло":parent.now>=parent.modelData.start?"Идёт":
                     parent.modelData.outdoor?(parent.now>=parent.modelData.leave?"В пути":parent.active?"Пора выходить":
                        "Выход "+preview.time(parent.modelData.leave)+"   ·   "+(parent.modelData.leave-parent.now)+" мин"):
                     "Через "+(parent.modelData.start-parent.now)+" мин"}
        }
        T {visible:parent.count===0;color:win.dim;text:"Нет дел с указанием времени"}
    }
    Rectangle {x:953;y:208;height:433;width:1;color:win.line}
    ListView {
        x:990;y:245;width:390;height:406;clip:true;model:preview.plan.gaps
        ScrollBar.vertical:ScrollBar {}
        delegate:Item {
            required property var modelData
            width:370;height:60
            Tag {height:60;text:preview.time(parent.modelData.start)+" – "+preview.time(parent.modelData.end)}
            Tag {height:60;anchors.right:parent.right;color:win.cool;text:(parent.modelData.end-parent.modelData.start)+" мин"}
        }
    }
}
