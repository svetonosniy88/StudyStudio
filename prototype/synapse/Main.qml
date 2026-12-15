pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Window

Window {
    id: win
    width: Math.min(Screen.width * .94, 1440)
    height: Math.min(Screen.height * .88, 900)
    minimumWidth: 940; minimumHeight: 600
    visible: true
    title: "SYNAPSE"
    color: neon ? "#090a16" : "#101112"
    property bool neon: false
    property color ink: neon ? "#f0f3ff" : "#f7efdc"
    property color dim: neon ? "#a5aac9" : "#b3b3ab"
    property color hot: neon ? "#edff39" : "#ff6729"
    property color cool: neon ? "#44edf5" : "#86e6bb"
    property color accent: neon ? "#ff449d" : "#ff6729"
    property color panel: neon ? "#121427" : "#191b1c"
    property color line: neon ? "#353851" : "#414344"
    property string mono: "Consolas"
    property string display: neon ? "Arial" : "Arial Narrow"
    property var info: sessionClock ? sessionClock.data : ({seconds:0, log:[], totals:[0,0,0,0,0],subject:0,strict:true,modes:[0,0]})
    property int page: 0
    readonly property bool strict: info.strict
    property var pages: ["Сегодня","Работа","Журнал","Перерыв","Аналитика"]
    property var subjects: ["Без предмета","Матанализ","Тервер","СДиА","ЯСП"]
    property var icons: ["\ue80f","\ue821","\ue8f1","\ue708","\ue9d2"]
    property int weekday: 0
    property bool adding: false
    property int done: 1
    property var schedule: [
        [["09:00","Математический анализ","Лекция",1],["11:30","Теория вероятностей","Практика",2],["17:00","Подготовка к сессии","Самостоятельная работа",3]],
        [["09:00","Встреча","Университет",1],["11:30","Защита лабораторной","СДиА",2]],
        [["12:00","Разбор задач","Теория вероятностей",2]],
        [["15:10","Веб-разработка","Лекция",1]],
        [["10:00","Практикум","ЯСП",3]],[],[]
    ]
    ListModel {
        id: tasks
        ListElement { label: "Разобрать критерий Коши"; subject: 1; checkedOff: true }
        ListElement { label: "Повторить доказательство теоремы Мертенса"; subject: 1; checkedOff: false }
        ListElement { label: "Решить задачи на распределения"; subject: 2; checkedOff: false }
        ListElement { label: "Подготовить дерево формулы к защите"; subject: 3; checkedOff: false }
    }
    ListModel { id: sets }
    function mm(s) {return String(Math.floor(s/60)).padStart(2,"0")+":"+String(Math.floor(s%60)).padStart(2,"0")}
    function go(p) {
        if (page===1 && p!==1) sessionClock.choose(0)
        page=p
        adding=false
        scene.forceActiveFocus()
    }
    function openSubject(i) {go(1);sessionClock.choose(i)}
    function toggleClock() {
        if(info.walk) sessionClock.walking()
        else sessionClock.toggle()
    }
    Shortcut {sequence:"Ctrl+1";onActivated:win.neon=false}
    Shortcut {sequence:"Ctrl+2";onActivated:win.neon=true}
    Shortcut {sequence:"Ctrl+Space";onActivated:win.toggleClock()}
    Shortcut {sequence:"Escape";onActivated:win.go(0)}
    Shortcut {sequence:"Ctrl+N";onActivated:{win.go(0);win.adding=true;taskText.forceActiveFocus()}}
    component T: Text {
        color:win.ink; font.family:"Segoe UI";font.pixelSize:19
        font.weight:Font.DemiBold;renderType:Text.QtRendering
        verticalAlignment:Text.AlignVCenter
        elide:Text.ElideRight
    }
    component Tag: T {
        color:win.dim;font.family:win.mono;font.pixelSize:15;font.letterSpacing:1
    }
    component Heading: T {
        font.family:win.display;font.pixelSize:win.neon?23:28;font.bold:true
        font.capitalization:Font.AllUppercase;font.letterSpacing:0.5
    }
    component Click: MouseArea {
        anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
    }
    component Plate: Canvas {
        id: plate
        property color fillColor:win.panel
        property color borderColor:win.line
        property int cut:18
        property bool frame:false
        property color mark:win.accent
        onFillColorChanged:requestPaint()
        onBorderColorChanged:requestPaint()
        onMarkChanged:requestPaint()
        onWidthChanged:requestPaint()
        onHeightChanged:requestPaint()
        onPaint:{
            let g=getContext("2d"),w=width-1,h=height-1,r=cut
            g.reset();g.translate(.5,.5)
            g.beginPath();g.moveTo(0,r);g.lineTo(r,0);g.lineTo(w,0);g.lineTo(w,h-r)
            g.lineTo(w-r,h);g.lineTo(0,h);g.closePath()
            g.fillStyle=fillColor;g.fill();g.strokeStyle=borderColor;g.stroke()
            if(frame){
                g.lineWidth=3;g.strokeStyle=mark;g.beginPath();g.moveTo(1,r+20);g.lineTo(1,r);g.lineTo(r,1);g.lineTo(r+62,1);g.stroke()
                g.lineWidth=2;g.beginPath();g.moveTo(w-1,h-r-12);g.lineTo(w-1,h-r);g.lineTo(w-r,h-1);g.lineTo(w-r-27,h-1);g.stroke()
            }
        }
    }
    component Stripes: Row {
        property color tint:win.accent
        property int n:7
        spacing:5
        Repeater {model:parent.n;Rectangle {width:5;height:parent.height;rotation:24;color:parent.tint}}
    }
    component Btn: Item {
        id:btn
        property string label
        property bool filled:false
        property color tint:win.hot
        property bool selected:false
        property int size:17
        property string icon:""
        signal clicked()
        height:46
        opacity:enabled?1:.45
        Plate {anchors.fill:parent;cut:10
            fillColor:btn.filled?(click.containsMouse?Qt.lighter(btn.tint,1.2):btn.tint):(btn.selected||click.containsMouse?Qt.alpha(btn.tint,.13):win.color)
            borderColor:btn.selected||click.containsMouse||btn.filled?btn.tint:win.line
        }
        Row { anchors.centerIn:parent;spacing:10
            T {text:btn.icon;visible:text!=="";font.family:"Segoe MDL2 Assets";font.pixelSize:btn.size;color:caption.color;anchors.verticalCenter:parent.verticalCenter}
            T {id:caption;text:btn.label;font.bold:true;font.pixelSize:btn.size;color:btn.filled?"#11121a":btn.selected?btn.tint:win.ink}
        }
        Click {id:click;onClicked:btn.clicked()}
    }
    component Field: TextField {
        height:52; font.family:"Segoe UI";font.pixelSize:19;color:win.ink
        leftPadding:16;placeholderTextColor:win.dim;selectByMouse:true
        background:Rectangle {color:win.color;border.color:parent.activeFocus?win.hot:win.line}
    }
    component Digits: Canvas {
        id: digits
        property string value:win.mm(6000-win.info.seconds)
        property color tone:win.info.walk?win.dim:win.hot
        onValueChanged:requestPaint()
        onToneChanged:requestPaint()
        onWidthChanged:requestPaint()
        onHeightChanged:requestPaint()
        onPaint:{
            let g=getContext("2d")
            g.reset();g.scale(width/450,height/128);g.transform(1,0,-.065,1,9,0)
            function segment(x,y,rot,len,on){
                g.save();g.translate(x,y);g.rotate(rot)
                g.beginPath();g.moveTo(0,0);g.lineTo(6,-6);g.lineTo(len-6,-6)
                g.lineTo(len,0);g.lineTo(len-6,6);g.lineTo(6,6);g.closePath()
                g.fillStyle=on?tone:Qt.alpha(tone,.065);g.fill();g.restore()
            }
            let masks=[63,6,91,79,102,109,125,7,127,111],x=value.length===6?0:41
            for(const ch of value){
                if(ch===":"){
                    g.fillStyle=tone;g.fillRect(x+4,35,12,12);g.fillRect(x+4,81,12,12)
                    x+=30;continue
                }
                let v=masks[Number(ch)]
                segment(x+8,7,0,56,v&1);segment(x+66,9,Math.PI/2,53,v&2)
                segment(x+66,66,Math.PI/2,53,v&4);segment(x+8,121,0,56,v&8)
                segment(x+6,66,Math.PI/2,53,v&16);segment(x+6,9,Math.PI/2,53,v&32)
                segment(x+8,64,0,56,v&64)
                x+=82
            }
        }
    }
    component Gauge: Item {
        id:gauge
        property real portion:Math.min(1,(85*60+win.info.seconds)/12000)
        Canvas {
            anchors.fill:parent
            property color tone:win.cool
            property real val:gauge.portion
            onValChanged:requestPaint()
            onToneChanged:requestPaint()
            onWidthChanged:requestPaint()
            onPaint:{
                let g=getContext("2d"), n=win.neon?72:6, r=width*.44
                g.reset();g.translate(width/2,height/2)
                function point(f,rad){
                    let i=Math.floor(f*n),k=f*n-i,a=i*2*Math.PI/n-Math.PI/2,b=a+2*Math.PI/n
                    return [rad*((1-k)*Math.cos(a)+k*Math.cos(b)),rad*((1-k)*Math.sin(a)+k*Math.sin(b))]
                }
                function line(p,q,w,c){
                    g.beginPath();g.moveTo(...p);g.lineTo(...q);g.lineWidth=w;g.strokeStyle=c;g.stroke()
                }
                for(let i=0;i<120;i++){
                    line(point(i/120,r*1.07),point(i/120,r*(i%10?1.1:1.135)),i%10?1:2,i%10?win.line:win.dim)
                    line(point(i/120,r*.86),point((i+1.05)/120,r*.86),1,win.line)
                    let f=Math.min(1,Math.max(0,val*120-i))
                    line(point(i/120,r),point((i+.82)/120,r),7,win.line)
                    if(f>0) line(point(i/120,r),point((i+.82*f)/120,r),7,tone)
                }
            }
        }
        T {anchors.horizontalCenter:parent.horizontalCenter;y:parent.height*.29;text:85+Math.floor(win.info.seconds/60);font.family:win.display;font.pixelSize:parent.height*.26;font.bold:true}
        Tag {anchors.horizontalCenter:parent.horizontalCenter;y:parent.height*.61;text:"из 200 мин";font.letterSpacing:0;color:win.cool}
    }
    Item {
        id:scene
        width:1440;height:900;anchors.centerIn:parent
        scale:Math.min(win.width/width,win.height/height)
        focus:true
        Rectangle {width:1440;height:81;color:win.neon?"#101121":"#141617"}
        Rectangle {y:80;width:1440;height:1;color:win.line}
        Canvas {
            x:32;y:21;width:52;height:40
            property color tone:win.hot
            onToneChanged:requestPaint()
            onPaint:{
                let g=getContext("2d");g.reset()
                function poly(pts,c){
                    g.beginPath();g.moveTo(...pts[0]);for(let p of pts.slice(1))g.lineTo(...p)
                    g.closePath();g.fillStyle=c;g.fill()
                }
                poly([[12,1],[51,1],[45,11],[18,11],[15,16],[29,16],[24,24],[0,24]],tone)
                poly([[39,39],[0,39],[6,29],[33,29],[36,24],[28,24],[33,16],[52,16]],win.neon?win.accent:win.ink)
            }
        }
        T {x:97;y:16;height:48;text:"SYNAPSE";font.family:"Arial";font.weight:Font.Black;font.italic:true;font.letterSpacing:1;font.pixelSize:29}
        T {x:310;y:19;height:42;visible:win.neon;text:win.pages[win.page];font.pixelSize:22}
        Rectangle {x:294;y:22;width:1;height:36;color:win.line;visible:!win.neon}
        Repeater {
            model:win.pages
            delegate: Item {
                id:navItem
                required property int index
                required property string modelData
                property bool active:index===win.page
                x:win.neon?24:315+index*155;y:win.neon?105+index*108:0
                width:win.neon?115:155;height:win.neon?94:80
                Rectangle {anchors.fill:parent;color:Qt.alpha(win.hot,navItem.active? .09:navMouse.containsMouse? .045:0)}
                Rectangle {color:win.hot;visible:navItem.active;width:win.neon?4:parent.width-24;height:win.neon?parent.height:4;x:win.neon?0:12;y:win.neon?0:76}
                T {x:win.neon?0:10;y:win.neon?15:0;width:win.neon?115:32;height:win.neon?36:80
                    text:win.icons[navItem.index];font.family:"Segoe MDL2 Assets";font.pixelSize:win.neon?28:21
                    color:navLabel.color;horizontalAlignment:Text.AlignHCenter}
                T {id:navLabel;x:win.neon?0:48;y:win.neon?50:0;height:win.neon?30:80;width:win.neon?115:107
                    horizontalAlignment:win.neon?Text.AlignHCenter:Text.AlignLeft
                    text:navItem.modelData;font.pixelSize:win.neon?16:18;color:navItem.active?win.hot:navMouse.containsMouse?win.ink:win.dim}
                Click {id:navMouse;objectName:"page"+navItem.index;onClicked:win.go(navItem.index)}
            }
        }
        Row {x:1150;y:19;spacing:8
            Btn {objectName:"eva";width:116;height:42;label:"EVA";selected:!win.neon;tint:"#ff742e";onClicked:win.neon=false}
            Btn {objectName:"neon";width:134;height:42;label:"NEON";selected:win.neon;tint:"#efff37";onClicked:win.neon=true}
        }
        Item {
            id:hero
            x:win.neon?161:32;y:105;width:win.neon?1247:856;height:win.neon?241:365
            Plate {anchors.fill:parent;frame:true;mark:win.hot;borderColor:Qt.alpha(win.hot,.52);fillColor:win.neon?"#14152b":"#1c1c1b"}
            Heading {x:30;y:22;text:"Фокус"}
            Stripes {x:win.neon?148:153;y:31;height:14;tint:win.hot}
            Tag {x:246;y:24;height:27; text:win.info.walk?"ПРОГУЛКА":win.info.seconds===6000?"ЗАВЕРШЕНО":win.info.running?"В РАБОТЕ":win.info.seconds?"ПАУЗА":"ОЖИДАНИЕ";color:win.hot}
            T {x:win.neon?379:455;y:20;height:35;text:win.info.running?"集中":win.info.walk?"休憩":win.info.seconds===6000?"完了":win.info.seconds?"停止":"待機";font.family:"MS Gothic";color:win.hot;font.pixelSize:24}
            Digits {x:31;y:win.neon?74:84;width:win.neon?386:478;height:win.neon?110:137}
            Row {x:32;y:win.neon?211:247;spacing:win.neon?4:6
                Repeater {model:40;delegate:Rectangle {
                    required property int index
                    width:6;height:index%5?6:13
                    color:index/40<(6000-win.info.seconds)/6000 &&win.info.seconds<6000?win.hot:win.line
                    opacity:index%5? .5:1
                }}
            }
            Rectangle {x:win.neon?451:540;y:25;width:1;height:parent.height-50;color:win.line}
            Item {x:win.neon?960:540;width:win.neon?285:316;height:parent.height
                Gauge {anchors.horizontalCenter:parent.horizontalCenter;y:win.neon?11:34;width:win.neon?183:236;height:width}
                Tag {anchors.horizontalCenter:parent.horizontalCenter;y:win.neon?199:289;text:"ДНЕВНАЯ ЦЕЛЬ";color:win.ink}
                Tag {visible:!win.neon;anchors.horizontalCenter:parent.horizontalCenter;y:317;text:"Осталось "+(115-Math.floor(win.info.seconds/60))+" мин";font.letterSpacing:0}
            }
            Rectangle {x:955;y:25;width:1;height:parent.height-50;color:win.line;visible:win.neon}
            Row {x:win.neon?485:32;y:win.neon?39:291;spacing:10
                Btn {objectName:"toggle";height:50;width:win.neon?431:191;size:19;filled:true
                    enabled:win.info.seconds<6000||win.info.walk
                    label:win.info.walk?"Вернулся":win.info.seconds>=6000?"Завершено":win.info.running?"Пауза":win.info.seconds?"Продолжить":"Начать"
                    icon:win.info.walk?"\ue73e":win.info.running?"\ue769":"\ue768";onClicked:win.toggleClock()}
                Item {visible:!win.neon;width:3;height:1}
            }
            Row {x:win.neon?485:238;y:win.neon?104:291;spacing:8
                Btn {width:win.neon?211:120;height:50;label:"Строгий";selected:win.strict;onClicked:sessionClock.mode(true)}
                Btn {width:win.neon?212:144;height:50;label:"Свободный";selected:!win.strict;onClicked:sessionClock.mode(false)}
            }
            Tag {visible:win.neon;x:486;y:176;text:win.info.walk?"Фокус приостановлен":win.subjects[win.info.subject]+(win.info.grace?"   "+win.mm(Math.ceil(win.info.grace)):"");color:win.cool}
        }
        Item {
            id:bodyArea
            x:win.neon?(win.page===0?697:161):32;y:win.neon?369:493
            width:win.neon?(win.page===0?711:1247):856;height:win.neon?465:341
            Plate {anchors.fill:parent;frame:true}
            Item {
                visible:win.page===0;anchors.fill:parent
                Heading {x:27;y:20;text:"План дня"}
                Tag {x:win.neon?185:206;y:21;height:32;text:win.done+" из "+tasks.count;color:win.cool}
                Btn {objectName:"add";x:parent.width-187;y:17;width:161;height:40;label:win.adding?"Отмена":"Добавить";icon:win.adding?"\ue711":"\ue710"
                    onClicked:{win.adding=!win.adding;if(win.adding)taskText.forceActiveFocus()}}
                Row {visible:win.adding;x:26;y:71;spacing:12
                    Field {id:taskText;objectName:"taskText";width:bodyArea.width-230;placeholderText:"Новая задача";onAccepted:saveTask.clicked()}
                    Btn {id:saveTask;width:166;height:52;label:"Сохранить";filled:true;onClicked:{
                        if(!taskText.text.trim())return
                        tasks.insert(0,{label:taskText.text.trim(),subject:0,checkedOff:false})
                        taskText.clear();win.adding=false;plan.positionViewAtBeginning();scene.forceActiveFocus()
                    }}
                }
                ListView {
                    id:plan;clip:true;x:26;y:win.adding?135:70;width:parent.width-52;height:parent.height-y-12;model:tasks
                    ScrollBar.vertical:ScrollBar {}
                    delegate:Item {
                        id:task
                        required property int index
                        required property string label
                        required property int subject
                        required property bool checkedOff
                        width:plan.width;height:win.neon?79:63
                        Rectangle {width:parent.width;height:1;color:win.line}
                        Rectangle {anchors.fill:parent;color:Qt.alpha(win.cool,taskMouse.containsMouse? .055:0)}
                        Rectangle {x:4;y:(parent.height-24)/2;width:24;height:24;border.width:2;border.color:task.checkedOff?win.cool:box.containsMouse?win.hot:win.dim;color:task.checkedOff?win.cool:"transparent"
                            T {anchors.centerIn:parent;text:"\ue73e";font.family:"Segoe MDL2 Assets";color:win.color;visible:task.checkedOff;font.pixelSize:16}
                            Click {id:box;objectName:"check"+task.index;anchors.margins:-8;onClicked:{win.done+=task.checkedOff?-1:1;tasks.setProperty(task.index,"checkedOff",!task.checkedOff)}}
                        }
                        T {x:49;height:parent.height;width:parent.width-240;text:task.label;font.strikeout:task.checkedOff;color:task.checkedOff?win.dim:win.ink;font.pixelSize:18}
                        Tag {x:parent.width-163;width:117;height:parent.height;horizontalAlignment:Text.AlignRight;font.letterSpacing:0
                            text:task.subject?win.subjects[task.subject]:"Задача";color:task.subject===1?win.cool:task.subject===2?win.accent:win.dim}
                        T {x:parent.width-28;height:parent.height;text:"\ue76c";font.family:"Segoe MDL2 Assets";color:taskMouse.containsMouse?win.hot:win.dim;font.pixelSize:17}
                        Click {id:taskMouse;objectName:"task"+task.index;anchors.leftMargin:40;onClicked:win.openSubject(task.subject)}
                    }
                }
            }
            Item {
                anchors.fill:parent;visible:win.page===1
                Heading {x:28;y:25;text:"Выбор предмета"}
                Row {x:28;y:86;spacing:12
                    Repeater {model:4;delegate:Btn {
                        required property int index
                        objectName:"subject"+index;width:(bodyArea.width-92)/4;height:64
                        label:win.subjects[index+1];selected:win.info.subject===index+1&&!win.info.grace
                        enabled:!win.info.walk;onClicked:sessionClock.choose(index+1)
                    }}
                }
                T {x:28;y:181;text:win.info.walk?"Фокус на паузе":win.info.grace?"Время ещё относится к предмету · "+win.mm(Math.ceil(win.info.grace)):win.subjects[win.info.subject];color:win.cool}
                Btn {x:28;y:245;width:235;label:"Выйти из предмета";enabled:win.info.subject>0&&!win.info.grace&&!win.info.walk;onClicked:sessionClock.choose(0)}
            }
            Item {
                anchors.fill:parent;visible:win.page===2
                Heading {x:28;y:20;text:"Журнал"}
                Tag {x:win.neon?178:185;y:29;text:"14 ДЕКАБРЯ"}
                Btn {x:parent.width-260;y:15;width:232;objectName:"training";label:"Добавить тренировку";visible:!workForm.visible;onClicked:{workForm.visible=true;exercise.forceActiveFocus()}}
                Row {id:workForm;visible:false;x:27;y:70;spacing:10
                    Field {id:exercise;objectName:"exercise";width:bodyArea.width-550;placeholderText:"Упражнение"}
                    Field {id:weight;width:120;objectName:"weight";placeholderText:"Вес, кг";validator:RegularExpressionValidator {regularExpression:/[0-9]{1,3}([.,][0-9]{1,2})?/}}
                    Field {id:reps;width:126;objectName:"reps";placeholderText:"Повторы";validator:IntValidator {bottom:1;top:999} onAccepted:saveSet.clicked()}
                    Btn {id:saveSet;objectName:"saveSet";height:52;width:216;label:"Добавить подход";filled:true
                        enabled:exercise.text.trim().length>0&&reps.acceptableInput&&(!weight.text||weight.acceptableInput)
                        onClicked:{
                            if(!enabled)return
                            sets.append({entry:exercise.text.trim()+(weight.text?"     "+weight.text+" кг":"")+"     × "+reps.text})
                            reps.selectAll();reps.forceActiveFocus();setList.positionViewAtEnd()
                        }}
                }
                ListView {
                    id:setList;objectName:"setList";x:28;y:workForm.visible?138:80;width:parent.width*.57;height:parent.height-y-22;clip:true;model:sets
                    delegate:T {required property int index;required property string entry;width:setList.width;height:40;text:(index+1)+".    "+entry}
                    T {visible:!sets.count;text:"Тренировок пока нет";color:win.dim}
                }
                Column {x:parent.width*.63;y:setList.y;spacing:9
                    Repeater {model:win.info.log.slice(-4);delegate:Tag {required property string modelData;text:modelData;font.letterSpacing:0}}
                }
            }
            Item {anchors.fill:parent;visible:win.page===3
                Heading {x:28;y:27;text:"Прогулка"}
                T {x:28;y:92;text:win.info.walk?"Фокус на паузе. Время прогулки не отсчитывается.":"При выходе занятие встанет на паузу.";color:win.dim}
                Btn {x:28;y:160;objectName:"walk";width:260;height:60;filled:true;label:win.info.walk?"Вернулся":"Выхожу";onClicked:sessionClock.walking()}
                T {x:28;y:254;text:"Тренировку с подходами можно записать в журнале.";color:win.dim}
            }
            Item {anchors.fill:parent;visible:win.page===4
                Heading {x:28;y:22;text:"Время занятия"}
                Tag {x:parent.width-456;y:31;text:"Строгий  "+win.mm(win.info.modes[0])+"     Свободный  "+win.mm(win.info.modes[1]);color:win.cool}
                Column {x:28;y:75;spacing:3
                    Repeater {model:win.subjects;delegate:Item{
                        required property string modelData
                        required property int index
                        height:46;width:bodyArea.width-56
                        T {height:45;text:modelData}
                        Rectangle {x:179;y:18;height:9;width:parent.width-290;color:win.line
                            Rectangle {height:9;color:win.cool;width:parent.width*win.info.totals[parent.parent.index]/Math.max(1,win.info.totals.reduce((s,v)=>s+v,0))}
                        }
                        Tag {x:parent.width-90;height:45;text:win.mm(win.info.totals[index]);color:win.cool}
                    }}
                }
            }
        }
        Item {
            id:calendar
            property bool deadlines:false
            x:win.neon?161:912;y:win.neon?369:105;width:win.neon?514:496;height:win.neon?465:729
            visible:!win.neon||win.page===0
            Plate {anchors.fill:parent;frame:true;mark:win.neon?win.accent:win.cool}
            Heading {x:26;y:23;text:win.neon&&calendar.deadlines?"Сроки":"Расписание"}
            Btn {visible:win.neon;x:parent.width-164;y:15;width:140;height:43;label:calendar.deadlines?"Расписание":"Сроки";onClicked:calendar.deadlines=!calendar.deadlines}
            Tag {anchors.right:parent.right;anchors.rightMargin:26;y:31;visible:!win.neon;text:"ДЕКАБРЬ 2026"}
            Row {x:26;y:79;spacing:6;visible:!win.neon||!calendar.deadlines
                Repeater {model:["ПН","ВТ","СР","ЧТ","ПТ","СБ","ВС"]
                    delegate:Item {
                        id:day
                        required property string modelData
                        required property int index
                        width:(calendar.width-88)/7;height:77
                        property bool chosen:index===win.weekday
                        Plate {anchors.fill:parent;cut:9;fillColor:day.chosen?Qt.alpha(win.accent,.18):dayMouse.containsMouse?win.line:win.color;borderColor:day.chosen?win.accent:win.line}
                        Tag {anchors.horizontalCenter:parent.horizontalCenter;y:9;text:day.modelData;color:day.chosen?win.accent:win.dim;font.pixelSize:14}
                        T {anchors.horizontalCenter:parent.horizontalCenter;y:27;text:14+day.index;font.pixelSize:24;color:day.chosen?win.accent:win.ink}
                        Rectangle {anchors.horizontalCenter:parent.horizontalCenter;y:65;width:13;height:3;visible:win.schedule[day.index].length>0;color:day.chosen?win.accent:win.dim}
                        Click {id:dayMouse;objectName:"day"+day.index;onClicked:win.weekday=day.index}
                    }
                }
            }
            Column {x:26;y:185;visible:!win.neon||!calendar.deadlines
                Repeater {model:win.schedule[win.weekday];delegate:Item{
                    id:eventRow
                    required property int index
                    required property var modelData
                    width:calendar.width-52;height:87
                    property color ink:[win.hot,win.cool,win.neon?win.accent:"#edc675"][index]
                    Tag {y:6;text:eventRow.modelData[0];font.pixelSize:21;font.letterSpacing:0;color:eventRow.ink}
                    Rectangle {x:91;y:11;width:1;height:87;color:win.line;visible:eventRow.index+1<win.schedule[win.weekday].length}
                    Rectangle {x:86;y:12;width:11;height:11;rotation:45;color:eventRow.ink}
                    T {x:121;y:1;width:parent.width-121;text:eventRow.modelData[1];font.pixelSize:20}
                    T {x:121;y:35;text:eventRow.modelData[2];color:win.dim;font.pixelSize:16;font.weight:Font.Normal}
                }}
                T {visible:!win.schedule[win.weekday].length;text:"Нет запланированных событий";color:win.dim}
            }
            Item {y:win.neon?87:461;width:parent.width;height:250;visible:!win.neon||calendar.deadlines
                Rectangle {x:26;width:parent.width-52;height:1;color:win.line}
                Heading {x:26;y:26;text:win.neon?"Контрольные и экзамены":"Ближайшие сроки";font.pixelSize:24}
                Stripes {x:382;y:33;height:14;tint:win.hot}
                Column {x:26;y:78;spacing:14
                    Repeater {model:[["29 ДЕК","Контрольная по терверу"],["12 ЯНВ","Экзамен по матанализу"],["16 ЯНВ","Экзамен по терверу"]]
                        delegate:Item {
                            required property var modelData
                            height:40;width:calendar.width-52
                            Rectangle {width:93;height:39;color:Qt.alpha(win.hot,.09)}
                            Tag {x:10;height:39;text:parent.modelData[0];color:win.hot;font.pixelSize:16}
                            T {x:112;height:39;text:parent.modelData[1];font.pixelSize:18}
                        }
                    }
                }
            }
        }
        Rectangle {x:32;y:853;width:1376;height:1;color:win.line}
        Row {x:33;y:868;spacing:34
            Repeater {model:["Ctrl 1   EVA","Ctrl 2   NEON","Ctrl N   Задача","Ctrl Space   Фокус","Esc   Сегодня"]
                delegate:Tag {required property string modelData;text:modelData;font.letterSpacing:0}
            }
        }
        Tag {anchors.right:parent.right;anchors.rightMargin:34;y:866;text:win.info.walk?"ФОКУС НА ПАУЗЕ":win.neon?(win.strict?"СТРОГИЙ РЕЖИМ":"СВОБОДНЫЙ РЕЖИМ"):win.subjects[win.info.subject]+(win.info.grace?"   "+win.mm(Math.ceil(win.info.grace)):"");color:win.cool}
    }
}
