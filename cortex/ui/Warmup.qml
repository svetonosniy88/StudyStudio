import QtQuick
import QtQuick.Controls.Basic

Item {
    id:panel
    property bool quick:false
    property var defaults:cx.query("warmup",{})
    property var preview:cx.query("warmup",{text:editor.text})
    property var session:win.c.warmup
    property bool live:!!session.steps
    property bool editing:false
    property bool autoNext:defaults.auto
    property var sequence:[]
    property var steps:live?sequence:preview.steps
    property int current:live?session.index:0
    property var step:steps[current]||{title:"",seconds:0}
    property int remaining:live?session.left:step.seconds
    property bool waiting:live && !remaining
    property bool last:current===steps.length-1
    property color signalColor:waiting?win.cool:session.paused?win.gold:win.hot
    function action(command){cx.act("warmup",{command:command,index:current})}
    function number(n){return String(n).padStart(2,"0")}
    function loadSequence(){
        if(!live)return
        editing=false
        autoNext=session.auto
        sequence=session.steps
    }
    onLiveChanged:loadSequence()
    Component.onCompleted:loadSequence()

    Heading {x:38;y:31;text:"Разминка";color:win.cool}
    Stripes {x:220;y:42;height:12;n:7;tint:win.line}
    Tag {x:333;y:39;text:panel.live?"ШАГ  "+panel.number(panel.current+1)+" / "+panel.number(panel.steps.length):"ШАГОВ  "+panel.number(panel.steps.length)}
    Row {x:515;y:27;spacing:12;visible:!panel.live
        Btn {width:220;label:"Автопереход";selected:panel.autoNext;onClicked:panel.autoNext=true}
        Btn {width:220;label:"Вручную";selected:!panel.autoNext;onClicked:panel.autoNext=false}
    }
    Tag {x:515;y:38;visible:panel.live;text:panel.autoNext?"АВТОПЕРЕХОД":"РУЧНОЙ ПЕРЕХОД";color:win.cool}
    Tag {x:762;y:38;width:203;horizontalAlignment:Text.AlignRight;visible:panel.live
        text:"ОСТАЛОСЬ  "+win.mm(panel.remaining+panel.steps.slice(panel.current+1).reduce((sum,s)=>sum+s.seconds,0))}
    Rectangle {x:38;y:96;width:929;height:1;color:win.line}
    Rectangle {x:486;y:121;width:1;height:459;color:win.line}
    Item {
        x:38;y:123;width:416;height:470
        Canvas {
            id:dial
            width:362;height:362;anchors.horizontalCenter:parent.horizontalCenter
            property real fraction:panel.step.seconds?panel.remaining/panel.step.seconds:0
            property color tint:panel.signalColor
            onFractionChanged:requestPaint()
            onTintChanged:requestPaint()
            onPaint:{
                const g=getContext("2d")
                g.reset()
                g.translate(width/2,height/2)
                const a=Math.PI/180
                function arc(r,from,to,w,color){
                    g.beginPath();g.arc(0,0,r,from*a,to*a);g.strokeStyle=color;g.lineWidth=w;g.stroke()
                }
                arc(124,0,360,1,win.line)
                arc(175,137,223,1,win.dim)
                arc(175,-43,43,1,win.dim)
                for(let i=0;i<60;i++){
                    arc(149,-89.45,-84.55,20,i<Math.ceil(60*fraction)?tint:win.line)
                    g.fillStyle=i%5===0?win.ink:win.line
                    g.fillRect(-1,-135,2,i%5===0?9:4)
                    g.rotate(6*a)
                }
                for(let k=0;k<4;k++){
                    g.fillStyle=win.cool
                    g.fillRect(-2,-178,4,13)
                    g.rotate(90*a)
                }
            }
        }
        Tag {anchors.horizontalCenter:parent.horizontalCenter;y:99;text:!panel.live?"ПЕРВЫЙ ШАГ":panel.waiting?"ВРЕМЯ ВЫШЛО":panel.session.paused?"ПАУЗА":"ДО КОНЦА ШАГА";color:panel.signalColor}
        Tag {anchors.horizontalCenter:parent.horizontalCenter;y:131;font.pixelSize:71;font.letterSpacing:-2;color:win.ink;text:win.mm(panel.remaining)}
        Tag {anchors.horizontalCenter:parent.horizontalCenter;y:233;text:panel.live?"ИЗ "+win.mm(panel.step.seconds):"ВСЕГО "+win.mm(panel.preview.total)}
        Heading {y:369;width:parent.width;height:91;horizontalAlignment:Text.AlignHCenter;wrapMode:Text.Wrap;maximumLineCount:2
            font.pixelSize:33;text:panel.step.title||"Список упражнений"}
    }
    Item {
        x:515;y:122;width:452;height:463
        Heading {text:panel.editing?"Редактор":"Порядок";font.pixelSize:24;height:42}
        Btn {x:277;width:175;visible:!panel.live;label:panel.editing?"Готово":"Изменить";enabled:!panel.editing||!!panel.steps.length
            onClicked:{panel.editing=!panel.editing;if(panel.editing)editor.editor.forceActiveFocus()}}
        Tag {x:244;width:208;height:42;visible:panel.live;horizontalAlignment:Text.AlignRight;text:panel.last?"ФИНАЛЬНЫЙ ШАГ":"ДАЛЬШЕ  "+panel.number(panel.current+2);color:win.gold}
        ListView {
            id:queue
            y:64;width:parent.width;height:310;clip:true;spacing:8
            visible:!panel.editing
            model:panel.steps
            currentIndex:panel.current
            boundsBehavior:Flickable.StopAtBounds
            ScrollBar.vertical:ScrollBar {}
            function follow(){if(count)positionViewAtIndex(panel.current,ListView.Beginning)}
            onCurrentIndexChanged:Qt.callLater(follow)
            onModelChanged:Qt.callLater(follow)
            Component.onCompleted:Qt.callLater(follow)
            delegate:Plate {
                required property int index
                required property var modelData
                property bool chosen:index===panel.current
                width:438;height:70;cut:11
                borderColor:chosen?panel.signalColor:win.line
                fillColor:chosen?Qt.alpha(panel.signalColor,.1):win.color
                Tag {x:16;height:70;text:panel.number(parent.index+1);font.pixelSize:20
                    color:parent.chosen?panel.signalColor:parent.index<panel.current?win.cool:win.dim}
                T {x:64;width:286;height:70;text:parent.modelData.title;wrapMode:Text.Wrap;maximumLineCount:2;font.pixelSize:17;color:parent.index<panel.current?win.dim:win.ink}
                Tag {x:365;height:70;text:win.mm(parent.modelData.seconds);color:parent.chosen?panel.signalColor:win.dim}
            }
        }
        Memo {id:editor;objectName:"warmupList";y:64;width:parent.width;height:310;visible:panel.editing;key:"exercises";fallback:panel.defaults.defaultText;hint:"По одному упражнению в строке"}
        T {y:387;width:parent.width;height:75;wrapMode:Text.Wrap;font.pixelSize:17;color:!panel.live && panel.preview.error?win.red:win.dim
            text:!panel.live && panel.preview.error?panel.preview.error:
                panel.editing?"Одно упражнение в строке. По умолчанию 30 с.\nСвоё время в секундах — Приседания | 45":
                panel.waiting?(panel.last?"Нажми «Завершить», чтобы закончить разминку.":"Нажми «Дальше», когда будешь готов."):
                panel.autoNext?"По таймеру шаги сменятся автоматически. После последнего разминка завершится.":"Когда время выйдет, таймер будет ждать нажатия кнопки. Ожидание в зачёт не идёт."}
    }
    Rectangle {x:38;y:607;width:929;height:1;color:win.line}
    Row {x:38;y:642;spacing:14;visible:panel.live
        Btn {width:178;height:61;label:"Назад";enabled:panel.current>0;onClicked:panel.action("back")}
        Btn {width:223;height:61;label:panel.session.paused?"Продолжить":"Пауза";enabled:!panel.waiting
            onClicked:panel.action(panel.session.paused?"resume":"pause")}
        Btn {width:220;height:61;label:panel.last?"Завершить":"Дальше";filled:true;onClicked:panel.action("next")}
        Btn {width:265;height:61;label:"Прервать разминку";tint:win.red;onClicked:cx.act("return",{})}
    }
    Btn {objectName:"startWarmup";x:38;y:642;width:416;height:61;visible:!panel.live;filled:true;label:"Начать разминку";enabled:panel.steps.length>0
        onClicked:cx.act("rest",{kind:"exercise",auto:panel.autoNext})}
    Row {x:515;y:642;spacing:10;visible:panel.quick&&!panel.live
        T {width:220;height:61;wrapMode:Text.Wrap;color:win.dim;font.pixelSize:17;text:"Работа на паузе"}
        Btn {width:222;height:61;label:"Вернуться";onClicked:win.leaveBreak()}
    }
    T {x:515;y:642;width:452;height:61;visible:!panel.quick&&!panel.live;wrapMode:Text.Wrap;color:win.dim;font.pixelSize:17
        text:"Рабочий таймер встанет на паузу. После перерыва включи его вручную."}
}
