import QtQuick
import QtQuick.Controls.Basic

Window {
    id: win
    title: "CORTEX"
    onClosing:close=>{close.accepted=cx.close()}
    width: 1366; height:768; minimumWidth:960; minimumHeight:540
    visibility: windowed ? Window.Windowed : Window.FullScreen
    color:"#101112"
    readonly property color ink:"#f7efdc"
    readonly property color dim:"#aeafa9"
    readonly property color hot:"#ff692e"
    readonly property color gold:"#f6c469"
    readonly property color cool:"#84e7be"
    readonly property color red:"#ff6861"
    readonly property color accent:hot
    readonly property color panel:"#191b1c"
    readonly property color line:"#404344"
    readonly property string mono:"Consolas"
    readonly property string display:"Arial Narrow"
    property var db:cx ? cx.data : ({})
    property var c:cx ? cx.clock : ({})
    property var lib:cx ? cx.library : ({})
    property bool over:c.strict && c.seconds>=c.limit
    property int remain:c.strict?Math.abs(c.limit-c.seconds):c.seconds
    property real provisional:c.day===db.today?c.seconds/60:0
    property string stateName:c.rest?"Перерыв":c.running?"В работе":c.active?"Пауза":"Ожидание"
    property string kanji:c.rest?"休憩":c.running?"集中":c.active?"停止":"待機"
    property var pages:["Сегодня","Работа","Журнал","Перерыв","Аналитика","Настройки"]
    property var icons:["\ue80f","\ue821","\ue8f1","\ue708","\ue9d2","\ue713"]
    // MDL2 is provided by Windows. Use standard glyphs on other desktops.
    function glyph(code){
        if(Qt.platform.os==="windows")return code
        return ({"\ue80f":"⌂","\ue821":"▤","\ue8f1":"▦","\ue708":"◷","\ue9d2":"∿","\ue713":"⚙︎",
                 "\ue769":"Ⅱ","\ue768":"▷","\ue70f":"✎","\ue756":"◎","\ue921":"−","\ue922":"□",
                 "\ue923":"❐","\ue8bb":"×","\ue787":"▦","\ue72b":"←","\ue74d":"×","\ue710":"+"})[code]||code
    }
    property int page:0
    property var params:({})
    property string dialog:""
    property string notice:""
    property bool boot:showBoot
    property bool quickBreak:false
    property bool quickRunning:!!c.warmup.steps
    property var previousFocus:null
    property bool wheelOpen:false
    property bool modal:dialog.length>0 || quickBreak || wheelOpen
    Connections {
        target:wheelKeys
        function onNavigate(direction){win.visit(direction)}
        function onPressed(){wheel.open(true)}
        function onMoved(x,y){wheel.point(x,y)}
        function onReleased(){if(wheel.held)wheel.finish()}
        function onCancelled(){win.wheelOpen=false}
    }
    RadialMenu {id:wheel;anchors.fill:parent;z:100;visible:win.wheelOpen}
    property bool suggest:!!c.suggest && !modal && !boot
    onSuggestChanged:{
        if(suggest && !active)showAlert("Пора размяться. Нажми, чтобы поставить работу на паузу.",false,true)
        if(!suggest && alarm.reminder)alarm.hide()
    }
    onActiveChanged:if(active && alarm.reminder)alarm.hide()
    function acceptBreak(){
        if(!suggest)return
        previousFocus=activeFocusItem
        if(cx.act("reminder",{action:"accept"})){
            notice=""
            quickBreak=true
            scene.forceActiveFocus()
        }
    }
    function leaveBreak(){
        quickBreak=false
        if(previousFocus && previousFocus.visible && previousFocus.enabled)previousFocus.forceActiveFocus()
        previousFocus=null
    }
    onQuickRunningChanged:if(quickBreak && !quickRunning)Qt.callLater(leaveBreak)
    property string subject:""
    property string ticket:""
    property var trail:[]
    property var readingPositions:({})
    property var catalogue:({search:"",topic:0,kind:0,y:0})
    property int revision:0
    property var lastRead:({})
    function remember(id){
        const item=lib.items.find(t=>t.id===id)
        if(!item || item.topic_id==="cx-review" || seriesQueue.length || trail.length || resultsSubject)return
        lastRead=Object.assign({},lastRead,{[item.sub]:id})
        cx.write("last:"+item.sub,id)
    }
    onTicketChanged:if(ticket)remember(ticket)
    property string journalTab:"Лента"
    property var seriesQueue:[]
    property var examQuestions:[]
    property int seriesStep:0
    property string roundKey:""
    property string resultsSubject:""
    property int resultRow:0
    property bool onlyMisses:false
    property string seriesMode:""
    property string workTab:"Дисциплины"
    property string subName:sub(c.subject)
    function sub(id){return lib.subjects.find(s=>s.id===id)?.short||""}
    function mm(s){return String(Math.floor(s/60)).padStart(2,"0")+":"+String(Math.floor(s%60)).padStart(2,"0")}
    function elapsed(s){return s>0 && s<60?"< 1 мин":span(Math.floor(s/60))}
    function date(d){return d?d.slice(8,10)+"."+d.slice(5,7):""}
    function span(minutes){
        return minutes+" мин"
    }
    function shift(d,n){return cx.query("shift",{day:d,n:n})}
    function choose(id){cx.act("choose",{id:id})}
    function resumeRound(){closeForm();content.item.resume()}
    // One history entry per settled view, even if several properties change in one command.
    property var past:[]
    property var future:[]
    property var here:null
    property var beforeBreak:null
    property bool inRest:!!c.rest
    property string routeKey:JSON.stringify([page,page===2?db.selected:"",page===2?journalTab:"",
        page===1?[workTab,subject,ticket,resultsSubject,seriesQueue.length?roundKey:""]:null])
    onRouteKeyChanged:Qt.callLater(track)
    Component.onCompleted:track()
    function location(){
        return {key:routeKey,page:page,day:db.selected,tab:journalTab,work:workTab,subject:subject,
                ticket:ticket,trail:trail,catalogue:catalogue,results:resultsSubject,
                round:seriesQueue.length?roundKey:""}
    }
    function track(){
        if(here && here.key!==routeKey){
            past=past.slice(-79).concat([here])
            future=[]
        }
        here=location()
    }
    function restore(dest,returning=false){
        if(page===1 && content.item)content.item.savePosition()
        if(dest.page===2){
            if(dest.day!==db.selected && !cx.act("select",{day:dest.day}))return
            journalTab=dest.tab
        }
        if(dest.page===1){
            const run=dest.round?cx.query("round",{subject:dest.subject}):null
            const valid=run && run.key===dest.round
            workTab=dest.work
            catalogue=dest.catalogue
            trail=dest.trail
            resultsSubject=dest.results
            subject=dest.subject
            seriesQueue=[]
            ticket=dest.round?"":dest.ticket
            if(valid){
                roundKey=run.key;seriesMode=run.mode;seriesStep=run.answers.length
                examQuestions=run.cards.map(t=>t.exercise??0)
                seriesQueue=run.cards.map(t=>t.id)
                ticket=seriesQueue[seriesStep]
            }
        }
        if(page!==dest.page)go(dest.page)
        else if(page===1)choose(subject)
        if(!returning)here=location()
    }
    function visit(direction){
        if(boot || quickBreak || wheelOpen)return
        if(dialog){
            if(direction<0){
                if(dialog==="Задача"){
                    const state=modalView.item.taskState()
                    future=future.concat([{form:state}])
                }
                closeForm()
            }
            return
        }
        track()
        const stack=direction<0?past:future
        if(!stack.length)return
        const dest=stack[stack.length-1]
        if(direction<0){
            past=stack.slice(0,-1)
            future=future.concat([here])
        }else{
            future=stack.slice(0,-1)
            if(dest.form){form("Задача",dest.form);return}
            past=past.concat([here])
        }
        restore(dest)
    }
    onInRestChanged:{
        if(!inRest && beforeBreak){
            const dest=beforeBreak
            beforeBreak=null
            if(page===3 && !modal)Qt.callLater(function(){if(win.page===3 && !win.modal)win.restore(dest,true)})
        }
    }
    function go(p){
        if(page===1 && ticket && content.item)content.item.savePosition()
        if(page===1 && !ticket && content.item)content.item.saveCatalogue()
        if(p===3 && page!==3 && !inRest)beforeBreak=location()
        if(page!==p)notice=""
        closeForm()
        page=p
        choose(p===1?subject:"")
        scene.forceActiveFocus()
    }
    function day(d,tab){
        if(cx.act("select",{day:d})){journalTab=tab||"День";go(2)}
    }
    function openTicket(id){
        if(ticket && ticket!==id && !seriesQueue.length){
            if(page===1 && content.item)content.item.savePosition()
            trail=trail.concat(ticket)
        }
        seriesQueue=[]
        const t=lib.items.find(v=>v.id===id)
        if(t){subject=t.sub;ticket=id;if(page===1){closeForm();choose(subject)}else go(1)}
    }
    function form(type,options){
        if(type==="Задача" && !options?.resumeForm)future=future.filter(item=>!item.form)
        dialog=""; params=options||{}; dialog=type
    }
    function closeForm(){dialog="";scene.forceActiveFocus()}
    property var copiedTask:null
    function copyOf(t){
        return Object.assign({},t,{id:"",moves:0,status:"plan",repeat:"",expanded:true,copy:true})
    }
    property int bookmarkVersion:0
    property var jumpTarget:null
    function returnTo(anchor){
        if(!lib.items.some(t=>t.id===anchor.ticket)){toast("Билет не найден");return}
        closeForm()
        trail=[]
        catalogue={search:"",topic:0,kind:0,y:0}
        resultsSubject=""
        jumpTarget=anchor
        openTicket(anchor.ticket)
        Qt.callLater(deliverJump)
    }
    function deliverJump(){
        if(jumpTarget && page===1 && content.item && ticket===jumpTarget.ticket){
            content.item.jump(jumpTarget)
            jumpTarget=null
        }
    }
    function planFragment(anchor,saveMark){
        const t=cx.query("blank",{})
        const title=anchor.note?.trim()||("Разобрать · "+anchor.quote)
        edit(Object.assign(t,{subject:subject,title:title.replace(/\s+/g," ").slice(0,102),
            anchor:anchor,newBookmark:saveMark,day:db.today,block:"pm"}))
    }
    function edit(t,kind="task"){
        if(!t && kind==="task" && page===1 && ticket && !modal){
            const anchor=content.item.selection()
            if(anchor){planFragment(anchor,true);return}
        }
        if(t?.status==="moved"){day(t.movedTo);return}
        if(!t){
            t=cx.query("blank",{})
            t.day=page===2?db.selected:db.today
            t.subject=page===1?subject:""
            if(kind==="due")t.due=t.day
            else t.kind=kind
        }
        form("Задача",t)
    }
    function toggle(){if(c.rest)go(3);else cx.act("toggle",{})}
    function mode(strict){
        if(c.strict===strict)return
        if(c.active)form("Завершить занятие",{strict:strict,switch:true})
        else cx.act("mode",{strict:strict})
    }
    function back(){
        if(wheelOpen){wheelOpen=false;return}
        if(boot){boot=false;return}
        if(quickBreak){if(!quickRunning)leaveBreak();return}
        if(modal){closeForm();return}
        if(page===1 && content.item && content.item.back()){return}
        if(page===2 && journalTab!=="Лента"){journalTab="Лента";return}
        go(0)
    }
    function toast(t){notice=t;hideNotice.restart()}
    Connections {
        target:cx
        function onMessage(t){win.toast(t)}
        function onStepChanged(t){
            if(!win.active || (win.page!==3 && !win.quickBreak))win.showAlert(t,false)
        }
        function onAlert(t,home){win.showAlert(t,home)}
    }
    function showAlert(t,home,reminder=false){
        if(home)wheelOpen=false
        if(home && !quickBreak){
            if(win.modal){win.page=0;win.choose("")}
            else win.go(0)
        }
        if(win.active)win.toast(t)
        else {alarm.reminder=reminder;alarm.text=t;alarm.show();alarm.raise();dismiss.restart()}
    }
    Window {
        id:alarm
        property string text:""
        property bool reminder:false
        flags:Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus
        color:win.panel;width:476;height:124
        x:win.screen.virtualX+win.screen.width-width-26;y:win.screen.virtualY+42
        Plate {
            anchors.fill:parent;frame:true;mark:win.hot
            Tag {x:23;y:17;text:"CORTEX";color:win.hot}
            T {x:22;y:42;width:431;height:64;text:alarm.text;maximumLineCount:2;wrapMode:Text.Wrap}
            Click {onClicked:{
                alarm.hide()
                if(alarm.reminder && win.suggest)win.acceptBreak()
                win.visibility=windowed?Window.Windowed:Window.FullScreen
                win.raise()
                win.requestActivate()
            }}
        }
    }
    Timer {id:dismiss;interval:14000;onTriggered:alarm.hide()}
    Timer {id:hideNotice;interval:5200;onTriggered:win.notice=""}
    Shortcut {sequence:"Alt+Left";onActivated:win.visit(-1)}
    Shortcut {sequence:"Alt+Right";onActivated:win.visit(1)}
    Shortcut {sequence:"F11";onActivated:win.visibility=win.visibility===Window.FullScreen?Window.Windowed:Window.FullScreen}
    Shortcut {sequence:"Escape";onActivated:win.back()}
    Shortcut {sequence:"Ctrl+Down";enabled:!win.modal && !win.boot;autoRepeat:false;onActivated:win.day(win.db.today)}
    Shortcut {sequence:"Ctrl+N";enabled:!win.modal;onActivated:win.edit()}
    Shortcut {sequence:"Ctrl+Space";enabled:!win.modal;onActivated:win.toggle()}
    Shortcut {sequence:"Ctrl+Return";enabled:win.c.active&&!win.modal;onActivated:win.form("Завершить занятие")}
    Shortcut {sequence:"Ctrl+1";enabled:!win.modal;onActivated:win.go(0)}
    Shortcut {sequence:"Ctrl+2";enabled:!win.modal;onActivated:win.go(1)}
    Shortcut {sequence:"Ctrl+3";enabled:!win.modal;onActivated:win.go(2)}
    Shortcut {sequence:"Ctrl+4";enabled:!win.modal;onActivated:win.go(3)}
    Shortcut {sequence:"Ctrl+5";enabled:!win.modal;onActivated:win.go(4)}
    Shortcut {sequence:"Ctrl+6";enabled:!win.modal;onActivated:win.go(5)}
    Item {
        id:scene
        anchors.centerIn:parent
        scale:Math.min(win.width/1536,win.height/864,win.page===1?1:Infinity)
        width:win.page===1?win.width/scale:1536
        height:win.page===1?win.height/scale:864
        focus:true
        Rectangle {width:parent.width;height:74;color:"#151617"}
        Rectangle {width:parent.width;y:73;height:1;color:win.line}
        Rectangle {y:74;width:82;height:scene.height-74;color:"#141617"}
        Rectangle {x:81;y:74;width:1;height:scene.height-74;color:win.line}
        Image {x:18;y:13;width:48;height:48;source:"cortex.svg";sourceSize.width:120;sourceSize.height:120}
        T {x:79;y:14;height:44;text:"CORTEX";font.family:"Arial";font.italic:true;font.weight:Font.Black;font.letterSpacing:1.5;font.pixelSize:30}
        Rectangle {x:248;y:21;height:31;width:1;color:win.line}
        Heading {x:273;y:16;height:40;text:win.pages[win.page];font.pixelSize:25}
        Tag {x:455;y:24;height:26;color:win.hot;text:["本日","学習","記録","休息","分析","設定"][win.page];font.family:"MS Gothic";font.pixelSize:20}
        Item {
            visible:win.page!==0 && !win.c.warmup.steps && !win.suggest;x:565;width:520;height:72
            T {y:10;text:win.stateName.toUpperCase()+"   "+win.kanji;font.pixelSize:13;color:win.dim}
            Tag {y:28;text:(win.over?"+":"")+win.mm(win.remain);font.pixelSize:26;color:win.over?win.gold:win.hot}
            Gauge {x:116;y:6;width:60;height:60}
            Btn {x:190;y:15;width:54;icon:win.c.running?"\ue769":"\ue768";filled:true;onClicked:win.toggle()}
            Btn {x:254;y:15;width:122;label:"Завершить";enabled:win.c.active;onClicked:win.form("Завершить занятие")}
            Btn {x:386;y:15;width:50;icon:"\ue70f";enabled:win.c.active;onClicked:win.form("Коррекция")}
            Tag {x:452;y:23;width:112;height:25;text:win.subName;color:win.cool;font.letterSpacing:0}
        }
        Item {
            x:565;width:550;height:72;visible:!!win.c.warmup.steps
            property var step:win.c.warmup
            Tag {y:10;color:win.cool;text:parent.step.paused?(parent.step.left?"ПАУЗА":"ШАГ ЗАВЕРШЁН"):"РАЗМИНКА";font.pixelSize:13}
            Tag {y:28;text:win.mm(parent.step.left||0);font.pixelSize:26;color:win.hot}
            T {x:142;width:255;height:72;text:parent.step.steps?.[parent.step.index]?.title||""}
            Btn {x:410;y:15;width:138;visible:win.page!==3 && !win.quickBreak;label:"К разминке";tint:win.cool;selected:true;onClicked:win.go(3)}
        }
        Tag {visible:!win.page && !win.c.warmup.steps && !win.suggest;x:620;y:22;height:30;text:Qt.formatDate(new Date(win.db.today+"T12:00:00"),"dd.MM.yyyy")+"     "+win.c.wall;font.pixelSize:19;color:win.ink}
        Item {
            visible:win.suggest;x:523;width:612;height:72
            Tag {y:12;color:win.gold;text:"РАЗМИНКА";font.pixelSize:14}
            T {y:32;text:Math.floor(win.c.worked/60)+" мин работы";font.pixelSize:16}
            Row {x:128;y:15;spacing:8
                Btn {objectName:"acceptBreak";width:133;label:"Размяться";filled:true;tint:win.cool;onClicked:win.acceptBreak()}
                Btn {objectName:"laterBreak";width:139;label:"Через 5 мин";onClicked:cx.act("reminder",{action:"later"})}
                Btn {objectName:"skipBreak";width:128;label:"Пропустить";onClicked:cx.act("reminder",{action:"skip"})}
                Btn {width:51;icon:"\ue769";onClicked:win.toggle()}
            }
        }
        Btn {x:scene.width-386;y:16;width:181;height:41;label:"Команды    Ctrl K";size:15;icon:"\ue756";onClicked:wheel.open(false)}
        Repeater {
            model:["\ue921",win.visibility===Window.FullScreen?"\ue923":"\ue922","\ue8bb"]
            Item {
                required property string modelData;required property int index
                x:scene.width-188+index*60;width:59;height:72
                Rectangle {anchors.fill:parent;color:h.containsMouse?(parent.index===2?"#892d22":win.line):"transparent"}
                T {anchors.centerIn:parent;text:win.glyph(parent.modelData);font.family:"Segoe MDL2 Assets";font.pixelSize:16}
                Click {id:h;onClicked:{if(parent.index===0)win.showMinimized();else if(parent.index===2)win.close();else win.visibility=win.visibility===Window.FullScreen?Window.Windowed:Window.FullScreen}}
            }
        }
        Repeater {
            model:win.pages
            Item {
                required property string modelData;required property int index
                x:0;y:index===5?scene.height-90:96+index*86;width:81;height:70
                property bool active:win.page===index
                Canvas {
                    anchors.centerIn:parent;width:64;height:68
                    property bool chosen:parent.active
                    property bool hovered:nav.containsMouse
                    visible:parent.index<5
                    onChosenChanged:requestPaint()
                    onHoveredChanged:requestPaint()
                    onPaint:{
                        const g=getContext("2d")
                        g.reset()
                        g.beginPath()
                        g.moveTo(32,2);g.lineTo(60,18);g.lineTo(60,50)
                        g.lineTo(32,66);g.lineTo(4,50);g.lineTo(4,18);g.closePath()
                        g.fillStyle=chosen?"#40251b":hovered?"#2b3030":"#191b1c"
                        g.strokeStyle=chosen?win.hot:hovered?win.cool:win.line
                        g.lineWidth=chosen?2:1
                        g.fill();g.stroke()
                    }
                }
                Rectangle {width:4;height:parent.height;color:win.hot;visible:parent.active}
                T {anchors.centerIn:parent;text:win.glyph(win.icons[parent.index]);color:parent.active?win.hot:win.dim;font.family:"Segoe MDL2 Assets";font.pixelSize:25}
                Click {id:nav;onClicked:win.go(parent.index)}
                Timer {id:hoverDelay;running:nav.containsMouse;interval:580;onTriggered:hint.visible=true}
                onVisibleChanged:hint.visible=false
                Connections {target:nav;function onContainsMouseChanged(){hint.visible=false}}
                Plate {
                    id:hint;visible:false;x:86;y:14;width:199;height:43;cut:9;borderColor:win.hot
                    T {anchors.centerIn:parent;font.pixelSize:15;text:hint.parent.modelData+"    Ctrl+"+(hint.parent.index+1)}
                }
                z:win.modal?0:10
            }
        }
        Stripes {x:18;y:scene.height-144;height:10;n:5;tint:win.line}
        Loader {
            id:content
            property bool navigationScope:true
            enabled:!win.quickBreak
            x:106;y:96;width:scene.width-130;height:scene.height-120
            source:["Home.qml","Work.qml","Journal.qml","Break.qml","Stats.qml","Settings.qml"][win.page]
            onLoaded:enter.restart()
            ParallelAnimation {
                id:enter
                NumberAnimation {target:content;property:"opacity";from:0.25;to:1;duration:180}
                NumberAnimation {target:content;property:"y";from:105;to:96;duration:240;easing.type:Easing.OutCubic}
                NumberAnimation {target:sweep;property:"width";from:0;to:content.width;duration:330}
            }
        }
        Rectangle {id:sweep;x:106;y:93;height:2;color:win.hot;visible:enter.running}
        Rectangle {anchors.fill:parent;visible:win.modal&&!win.wheelOpen;color:"#bb050609";MouseArea {anchors.fill:parent;onClicked:if(!win.quickBreak)win.closeForm();onWheel:wheel=>wheel.accepted=true}}
        Loader {id:modalView;anchors.centerIn:parent;active:!!win.dialog;source:"Dialog.qml"}
        Loader {
            anchors.centerIn:parent;width:1011;height:744;active:win.quickBreak
            sourceComponent:Component {
                Plate {
                    frame:true;mark:win.cool
                    Warmup {anchors.fill:parent;quick:true}
                }
            }
        }
        Plate {
            visible:win.notice!=="";anchors.horizontalCenter:parent.horizontalCenter;y:scene.height-(win.page===3||win.quickBreak?190:88)
            width:Math.max(300,msg.implicitWidth+54);height:57;frame:true;mark:win.gold;borderColor:win.gold
            T {id:msg;anchors.centerIn:parent;text:win.notice;color:win.gold}
            Click {onClicked:win.notice=""}
        }
        Rectangle {
            visible:win.boot;anchors.fill:parent;color:win.color
            Image {x:573;y:375;width:100;height:100;source:"cortex.svg"}
            T {x:702;y:375;height:96;text:"CORTEX";font.family:"Arial";font.italic:true;font.bold:true;font.pixelSize:64}
            Rectangle {x:573;y:498;width:393;height:4;color:win.line}
            Rectangle {id:bar;x:573;y:498;height:4;color:win.hot}
            SequentialAnimation {
                running:win.boot
                NumberAnimation {target:bar;property:"width";from:0;to:393;duration:640;easing.type:Easing.OutCubic}
                NumberAnimation {target:bar.parent;property:"opacity";from:1;to:0;duration:230}
                ScriptAction {script:{win.boot=false;enter.restart()}}
            }
            Click {onClicked:win.boot=false}
        }
    }
}
