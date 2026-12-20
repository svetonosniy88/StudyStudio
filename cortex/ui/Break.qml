import QtQuick
import QtQuick.Controls.Basic

Item {
    id:rest
    property var types:["meditation","walk","exercise","music"]
    property var titles:["Медитация","Прогулка","Разминка","Музыка"]
    property int mode:0
    Component.onCompleted:mode=Math.max(0,types.indexOf(win.c.rest))
    property bool active:!!win.c.rest
    property bool routine:mode===2 && (!active || !!win.c.warmup.steps)
    property real phase:0
    property var prompts:["Следи за линией и дыши в комфортном темпе.","Отметь возвращение, когда закончишь прогулку.","Спланируй короткую разминку. Тренировки с подходами находятся в журнале.","Включи музыку в привычном плеере."]
    Plate {
        width:374;height:744;frame:true
        Heading {x:28;y:28;text:"Перерыв"}
        Column {x:26;y:110;spacing:18
            Repeater {model:rest.titles
                Btn {required property string modelData;required property int index;width:320;height:75;label:modelData;selected:index===rest.mode;enabled:!rest.active||selected;onClicked:rest.mode=index}}
        }
        Tag {x:28;y:622;text:"休　息";font.family:"MS Gothic";font.pixelSize:45;color:win.line}
    }
    Plate {
        x:395;width:1011;height:744;frame:true;mark:win.cool
        Heading {visible:!rest.routine;x:38;y:31;text:rest.titles[rest.mode];color:win.cool}
        T {visible:!rest.routine;x:38;y:90;width:920;wrapMode:Text.WordWrap;text:rest.prompts[rest.mode]}
        Item {x:46;y:155;width:917;height:355;visible:rest.mode===0
            NumberAnimation {target:rest;property:"phase";from:0;to:2*Math.PI;duration:10000;loops:Animation.Infinite;running:rest.active&&rest.mode===0}
            Canvas {
                x:10;y:64;width:893;height:194
                property real a:rest.phase
                onAChanged:requestPaint()
                onPaint:{
                    const g=getContext("2d");g.reset()
                    for(let i=0;i<width;i+=20){g.fillStyle=win.line;g.fillRect(i,98,8,1)}
                    g.beginPath();g.strokeStyle=win.cool;g.lineWidth=3
                    for(let i=0;i<width;i++)g.lineTo(i,98+80*Math.cos(a+(i-width/2)*.012))
                    g.stroke()
                    g.beginPath();g.fillStyle=win.hot;g.arc(width/2,98+80*Math.cos(a),8,0,Math.PI*2);g.fill()
                }
            }
            Heading {anchors.horizontalCenter:parent.horizontalCenter;text:rest.active?(rest.phase<Math.PI?"Вдох":"Выдох"):"";font.pixelSize:33}
            Tag {visible:rest.active;anchors.horizontalCenter:parent.horizontalCenter;y:273;text:win.mm(win.c.left);font.pixelSize:38}
            Row {visible:!rest.active;x:351;y:270;spacing:16
                Field {id:mins;width:102;text:win.db.settings.meditation}
                T {height:44;text:"минут"}}
        }
        Loader {anchors.fill:parent;active:rest.routine && !win.quickBreak;source:"Warmup.qml"}
        Heading {x:38;y:245;width:910;font.pixelSize:52;visible:rest.mode===1||rest.mode===3;text:rest.active?(rest.mode===1?"На прогулке":"Слушаю музыку"):"Время переключиться"}
        T {visible:!rest.routine;x:38;y:584;color:win.dim;text:rest.active?"Работа на паузе. Продолжить можно вручную.":"При начале перерыва рабочий таймер остановится."}
        Btn {visible:!rest.routine;x:38;y:642;width:365;height:61;filled:true;label:rest.active?(rest.mode===1?"Я вернулся":"Закончить перерыв"):(rest.mode===1?"Уйти на прогулку":"Начать перерыв")
            onClicked:if(rest.active)cx.act("return",{});else cx.act("rest",{kind:rest.types[rest.mode],minutes:rest.mode===0?mins.text:10})}
    }
}
