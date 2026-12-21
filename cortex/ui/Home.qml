import QtQuick
import QtQuick.Controls.Basic

Item {
    id:home
    property var tasks:win.db.home.filter(t=>t.main && t.status==="plan")
    property int done:win.db.home.filter(t=>t.main && t.status==="done").length
    property var nextEvent:win.db.agenda.find(t=>t.start>=win.c.epoch) ||
                           win.db.agenda.slice().reverse().find(t=>t.start>=win.c.epoch-900) || null
    property int delta:nextEvent?nextEvent.leave-win.c.epoch:0
    property bool leaving:nextEvent?.kind==="event" && delta<=win.db.reserve*60 && nextEvent.start>win.c.epoch
    property color urgency:delta<=win.db.reserve*60?win.hot:win.cool
    Plate {
        width:856;height:363;frame:true;borderColor:"#825039";fillColor:"#201e1c"
        Heading {x:30;y:18;text:"Фокус"}
        Stripes {x:155;y:31;height:12}
        Tag {x:248;y:25;color:win.hot;text:win.stateName.toUpperCase()}
        Tag {x:481;y:21;text:win.kanji;font.family:"MS Gothic";font.pixelSize:23;color:win.hot}
        T {x:19;y:100;text:"+";font.pixelSize:39;color:win.gold;visible:win.over}
        Digits {x:win.over?56:33;y:76;width:win.over?455:493;height:137}
        Row {
            x:34;y:237;spacing:5
            Repeater {model:56
                Rectangle {required property int index;width:4;height:index%7===0?13:7;color:index<56*win.c.seconds/win.c.limit?win.hot:index%7===0?"#ba5829":"#5f3723"}
            }
        }
        Btn {x:31;y:282;width:185;height:52;filled:true;icon:win.c.running?"\ue769":"\ue768"
            label:win.c.rest?"Перерыв":win.c.running?"Пауза":win.c.active?"Продолжить":"Начать";onClicked:win.toggle()}
        Btn {x:228;y:282;width:137;height:52;label:"Строгий";selected:win.c.strict;onClicked:win.mode(true)}
        Btn {x:377;y:282;width:151;height:52;label:"Свободный";selected:!win.c.strict;onClicked:win.mode(false)}
        Rectangle {x:554;y:24;width:1;height:314;color:win.line}
        Gauge {x:598;y:20;width:213;height:213}
        Tag {anchors.horizontalCenter:parent.left;anchors.horizontalCenterOffset:705;y:242;color:win.cool
            text:win.db.ws>=win.db.settings.goal?"ЦЕЛЬ  +"+Math.floor(win.db.ws-win.db.settings.goal):"WORKSCORE"}
        Row {x:581;y:282;spacing:10;visible:win.c.active
            Btn {width:175;height:52;label:"Завершить";tint:win.cool;selected:true;onClicked:win.form("Завершить занятие")}
            Btn {width:59;height:52;icon:"\ue70f";onClicked:win.form("Коррекция")}
        }
        T {x:568;y:291;width:270;height:32;horizontalAlignment:Text.AlignHCenter;visible:!win.c.active;color:win.dim
            text:win.db.ws>=win.db.settings.goal?"Цель достигнута":"Осталось "+Math.ceil(win.db.settings.goal-win.db.ws)+" WS"}
    }
    Plate {
        y:385;width:856;height:359;frame:true
        Heading {x:28;y:20;text:"План дня"}
        Tag {x:195;y:27;color:win.cool;text:home.done+" из "+(home.done+home.tasks.length)}
        LoadMeter {x:285;y:16;width:177;value:win.db.homeForecast;compact:true
            Click {onClicked:win.day(win.db.today)}}
        Btn {x:489;y:16;height:40;width:162;visible:win.db.carry.length>0;label:"Со вчера  "+win.db.carry.length;onClicked:win.form("Со вчера")}
        Btn {x:664;y:16;height:40;width:164;label:"Добавить";icon:"\ue710";onClicked:win.edit()}
        Rectangle {x:29;y:70;height:1;width:798;color:win.line}
        ListView {id:plan;x:29;y:71;width:798;height:273;clip:true;model:home.tasks;boundsBehavior:Flickable.StopAtBounds
            property var sweepControl:homeSweep
            delegate: TaskRow {required property var modelData;width:ListView.view.width;entry:modelData;height:54}
        }
        Sweep {id:homeSweep;view:plan;x:plan.x;y:plan.y;width:38;height:plan.height}
        Column {visible:!home.tasks.length;x:30;y:120;spacing:18
            Heading {text:home.done?"План выполнен":"На сегодня свободно";font.pixelSize:38;color:win.cool}
            T {text:"Готово задач  "+home.done+"      ·      "+Math.floor(win.db.ws)+" WS";color:win.dim}
            Btn {label:"Открыть журнал";onClicked:win.day(win.db.today)}
        }
    }
    Plate {
        x:878;width:528;height:744;frame:true;mark:win.cool
        Heading {x:27;y:18;text:"Расписание"}
        Btn {x:337;y:16;width:162;height:38;label:"Календарь";icon:"\ue787";onClicked:win.day(win.db.today,"Лента")}
        Plate {
            id:eventBlock
            x:27;y:74;width:474;height:110;cut:12
            property var e:home.nextEvent
            borderColor:e?home.urgency:win.line;fillColor:e?Qt.alpha(home.urgency,.055):win.color
            Tag {x:19;y:15;text:!eventBlock.e?"НЕТ СОБЫТИЙ":(eventBlock.e.kind==="event"?"ВЫХОД  ":"НАЧАЛО  ")+Qt.formatTime(new Date(eventBlock.e.leave*1000),"hh:mm")+
                (eventBlock.e.leaveDay!==win.db.today?"   "+win.date(eventBlock.e.leaveDay):"");color:home.urgency}
            T {x:19;y:49;width:277;height:35;font.pixelSize:20;text:eventBlock.e?.title||"Расписание свободно"}
            T {objectName:"eventCountdown";x:285;y:29;width:168;height:48;horizontalAlignment:Text.AlignRight;text:!eventBlock.e?"":home.leaving?"Пора выходить":home.delta<=0?"Сейчас":home.delta>=3600?win.elapsed(home.delta):win.mm(home.delta);font.family:win.display;font.bold:true;font.pixelSize:home.leaving||home.delta<=0?21:home.delta>=3600?26:40;color:home.urgency}
            Loader {anchors.fill:parent;active:!!eventBlock.e;sourceComponent:Component {TaskActions {entry:eventBlock.e}}}
            Click {onClicked:if(eventBlock.e)win.edit(eventBlock.e)}
            Click {
                id:fit;objectName:"timeAvailable";anchors.fill:undefined;x:281;width:193;height:110
                visible:eventBlock.e?.kind==="event" && !home.leaving && home.delta>0
                onClicked:win.form("Что успею до выхода",{eventId:eventBlock.e.id})
                Tag {anchors.right:parent.right;anchors.rightMargin:22;y:79;text:"Что успею  ›";color:fit.containsMouse?win.hot:win.cool;font.pixelSize:14}
            }
        }
        ListView {
            x:28;y:204;width:474;height:221;clip:true
            model:win.db.home.filter(t=>t.at && t.status==="plan")
            delegate: Item {
                required property var modelData;width:474;height:73
                property color tone:modelData.id===home.nextEvent?.id?win.hot:win.cool
                Tag {y:6;text:parent.modelData.at;color:parent.tone;font.pixelSize:19}
                Rectangle {x:99;y:0;height:73;width:1;color:win.line}
                Rectangle {x:94;y:12;width:11;height:11;rotation:45;color:parent.tone}
                T {x:126;y:3;width:343;text:parent.modelData.title}
                T {x:126;y:34;width:343;text:parent.modelData.place||win.sub(parent.modelData.subject);font.pixelSize:15;color:win.dim}
                TaskActions {entry:parent.modelData}
                Click {onClicked:win.edit(parent.modelData)}
            }
        }
        Rectangle {x:28;y:435;width:472;height:1;color:win.line}
        Heading {x:26;y:457;text:"Ближайшие сроки"}
        Stripes {x:413;y:470;height:12}
        Click {anchors.fill:undefined;x:26;y:450;width:470;height:50;onClicked:win.form("Сроки")}
        Repeater {
            model:win.db.due.slice(0,4)
            Item {
                required property int index;required property var modelData
                x:27;y:513+index*52;width:474;height:44
                property color tone:index===0?win.hot:win.dim
                Rectangle {width:91;height:40;color:Qt.alpha(parent.tone,.085)}
                Tag {width:91;height:40;text:win.date(parent.modelData.due);horizontalAlignment:Text.AlignHCenter;color:parent.tone;font.pixelSize:17}
                T {x:110;width:357;height:40;text:parent.modelData.title;font.pixelSize:18}
                TaskActions {entry:parent.modelData}
                Click {onClicked:win.edit(parent.modelData)}
            }
        }
        T {visible:win.db.due.length===0;x:28;y:530;text:"Нет ближайших сроков";color:win.dim}
        Btn {
            x:27;y:711;width:474;height:28;size:14;tint:win.red
            visible:win.db.overdue.length>0
            label:"Просрочено · "+win.db.overdue.length
            onClicked:win.form("Просроченные сроки")
        }
    }
}
