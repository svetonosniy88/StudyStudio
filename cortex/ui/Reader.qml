import QtQuick
import QtQuick.Controls.Basic

import "models.js" as Library

Item {
    id:reader
    property bool series:false
    property string caption:""
    signal goBack()
    signal graded(string grade)
    property var ticket:win.ticket?cx.query("ticket",{id:win.ticket,revision:win.revision}):null
    property var missing:win.lib.items.filter(t=>ticket?.parents.includes(t.id) && t.status<2)
    property bool warning:!checking && missing.length>0
    property int modelIndex:Library.pick(win.ticket)
    property int exercise:0
    property bool solution:false
    property bool challenge:!checking && tab===1 && !!ticket?.challenge.length
    property int questionIndex:examTask?(win.examQuestions[win.seriesStep]??0):Math.max(0,exercise-1)
    property bool examTask:series && practice
    property string draft:series?"round/"+win.roundKey+"/"+win.seriesStep+"/":""
    property int taskCount:ticket?.exercises||0
    property string statement:practice && taskCount && (examTask || (exercise>0 && exercise<=taskCount))?
        cx.query("exercise",{id:win.ticket,exercise:questionIndex,revision:win.revision}):ticket?.main||""
    function copy(condition=false){
        const args={id:win.ticket}
        if(condition)args.challenge=true
        if(practice && (exercise || examTask))args.exercise=questionIndex
        cx.act("copyMaterial",args)
    }
    property var order:win.lib.items.filter(t=>t.sub===win.subject && t.kind===ticket?.kind && t.topic_id!=="cx-review"
        && (win.trail.length || !win.catalogue.ids || win.catalogue.ids.includes(t.id)))
    property int pos:order.findIndex(t=>t.id===win.ticket)
    property bool checking:false
    property bool answer:false
    property bool sourceMode:false
    property bool practice:ticket?.kind==="practice"
    property int tab:0
    property int zoom:20
    function savePosition(){
        if(!currentId || checking || series)return
        win.readingPositions[currentId]={tab:tab,exercise:exercise,zoom:zoom,source:sourceMode,y:scroll.contentY}
    }
    function move(delta){
        savePosition()
        win.ticket=order[pos+delta].id
    }
    function reset(){
        if(!ticket)return
        const saved=series?null:win.readingPositions[ticket.id]
        checking=series;answer=false;solution=false;tab=saved?.tab??0;sourceMode=!!saved?.source
        exercise=Math.min(saved?.exercise??0,ticket.exercises)
        zoom=saved?.zoom??zoom
        if(scroll){scroll.contentY=0;scroll.contentX=0}
        if(restoreScroll){
            restoreScroll.stop()
            if(saved?.y){restoreScroll.position=saved.y;restoreScroll.start()}
        }
    }
    Timer {
        id:restoreScroll
        property real position:0
        interval:30
        onTriggered:scroll.contentY=Math.max(0,Math.min(position,scroll.contentHeight-scroll.height))
    }
    onTaskCountChanged:if(exercise>taskCount)exercise=0
    property string currentId:ticket?.id||""
    onCurrentIdChanged:reset()
    Component.onCompleted:reset()
    function mark(level,secured){
        if(cx.act("mark",{id:win.ticket,status:level,secured:secured}))win.revision++
    }
    function grade(g){
        if(cx.act(examTask?"gradeExercise":"grade",{id:win.ticket,grade:g,note:err.text,exercise:questionIndex,
            round:series?win.roundKey:"",step:win.seriesStep})){
            if(!series)err.text=""
            win.revision++
            graded(g)
        }
    }
    Btn {width:50;icon:"\ue72b";onClicked:reader.goBack()}
    Tag {x:73;y:12;color:win.hot;width:354;text:reader.series?reader.caption:win.sub(win.subject)+(ticket?.topic_id==="cx-review"?"    /    Основы":"    /    № "+(reader.ticket?.number||""));font.pixelSize:18}
    Row {x:350;spacing:10;visible:!reader.checking
        Repeater {model:[reader.practice?"Условие":"Суть","Разбор","Модель"]
            Btn {required property string modelData;required property int index;visible:index!==2||reader.modelIndex>=0;label:modelData;selected:index===reader.tab;onClicked:{reader.tab=index;scroll.contentY=0}}}
        Btn {label:"Связи  "+(reader.ticket?.links.length||0);enabled:!!reader.ticket?.links.length;onClicked:win.form("Связанные материалы",{ids:reader.ticket.links})}
    }
    Row {anchors.right:parent.right;spacing:10;visible:!reader.series
        Btn {width:50;label:"‹";enabled:reader.pos>0;onClicked:reader.move(-1)}
        Btn {width:50;label:"›";enabled:reader.pos>=0 && reader.pos<reader.order.length-1;onClicked:reader.move(1)}
        Btn {width:237;filled:true;label:reader.checking?"К чтению":"Самопроверка";onClicked:{reader.checking=!reader.checking;reader.tab=0;reader.answer=false;scroll.contentY=0}}
    }
    Plate {
        id:paper
        y:65;width:reader.width-401;height:reader.height-65;frame:true
        property real contentTop:reader.warning?114:61
        Tag {x:27;y:22;width:tools.x-45;text:reader.checking&&!reader.answer?"":reader.ticket?.topic_title||"";color:win.cool}
        Row {
            id:tools;anchors.right:parent.right;anchors.rightMargin:24;y:14;spacing:8
            Pick {
                visible:reader.practice && !reader.examTask && reader.taskCount>0
                width:163;height:34
                model:["Весь практикум"].concat(Array.from({length:reader.taskCount},(_,i)=>"Задача "+(i+1)))
                currentIndex:reader.exercise
                onActivated:{reader.exercise=currentIndex;scroll.contentY=0;reader.answer=false;reader.tab=0}
            }
            Btn {
                objectName:"copyMaterial";height:34;size:15
                label:reader.practice&&(reader.exercise||reader.examTask)?"Копировать условие":"Копировать билет"
                visible:!reader.checking||reader.answer||reader.examTask||reader.exercise>0
                onClicked:reader.copy()
            }
            Btn {height:34;size:15;label:"Исходник";selected:reader.sourceMode;visible:reader.tab!==2;onClicked:reader.sourceMode=!reader.sourceMode}
            Btn {height:34;width:41;label:"−";visible:reader.tab!==2;onClicked:reader.zoom=Math.max(15,reader.zoom-1)}
            Btn {height:34;width:41;label:"+";visible:reader.tab!==2;onClicked:reader.zoom=Math.min(32,reader.zoom+1)}
            Btn {height:34;width:45;label:"•••";visible:!reader.checking;onClicked:actions.open()
                Menu {
                    id:actions;y:parent.height
                    MenuItem {text:"Редактировать…";onTriggered:win.form("Редактирование",Object.assign({},reader.ticket,{editTab:reader.tab===1?2:1}))}
                }
            }
        }
        Rectangle {
            x:26;y:58;width:parent.width-52;height:42;visible:reader.warning
            color:"#34281f"
            Rectangle {width:3;height:parent.height;color:win.gold}
            T {
                x:15;width:parent.width-147;height:42;font.pixelSize:16;color:win.gold
                text:"Стоит повторить  ·  "+reader.missing.map(t=>t.title).join(", ")
            }
            T {anchors.right:parent.right;anchors.rightMargin:14;height:42;color:win.gold;font.pixelSize:16
                text:"Открыть  "+reader.missing.length+"  ›"}
            Click {onClicked:{
                if(reader.missing.length===1)win.openTicket(reader.missing[0].id)
                else win.form("Повторить перед чтением",{ids:reader.missing.map(t=>t.id)})
            }}
        }
        Flickable {
            id:scroll;objectName:"readingScroll";x:30;y:paper.contentTop;width:paper.width-49;height:paper.height-paper.contentTop-18;clip:true;visible:reader.tab!==2
            boundsBehavior:Flickable.StopAtBounds
            contentHeight:article.height+36;contentWidth:Math.max(width,body.contentWidth+10)
            ScrollBar.vertical:ScrollBar{}
            ScrollBar.horizontal:ScrollBar{}
            Column {
                id:article;width:scroll.width-21;spacing:19
                onHeightChanged:if(restoreScroll.running)restoreScroll.restart()
                T {width:parent.width;wrapMode:Text.WordWrap;elide:Text.ElideNone;font.family:win.display;font.bold:true;font.pixelSize:32;text:reader.ticket?.title||""}
                TextEdit {
                    width:parent.width;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap
                    font.pixelSize:reader.zoom;font.family:"Segoe UI";color:win.gold
                    textFormat:reader.sourceMode?TextEdit.PlainText:TextEdit.RichText
                    visible:!!reader.ticket && reader.ticket.question.trim()!=="" && reader.ticket.question.trim()!==reader.ticket.title.trim() && (!reader.checking||reader.answer||reader.practice)
                    text:visible?(reader.sourceMode?reader.ticket.question:cx.query("render",{text:reader.ticket.question})):""
                }
                Rectangle {width:parent.width;height:1;color:win.line}
                TextEdit {
                    id:body
                    width:parent.width;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap
                    font.pixelSize:reader.zoom;font.family:"Segoe UI";color:win.ink
                    textFormat:reader.sourceMode?TextEdit.PlainText:TextEdit.RichText
                    property string input:!reader.ticket||reader.checking&&!reader.answer&&!reader.practice?"":
                        (reader.tab===1||reader.checking&&reader.answer&&reader.practice?reader.ticket.explanation:reader.statement)||"Нет текста для этого раздела."
                    text:reader.sourceMode?input:cx.query("render",{text:input})
                }
                Column {
                    width:parent.width;visible:reader.challenge;spacing:14
                    Rectangle {width:parent.width;height:1;color:win.line}
                    Tag {text:"ПРОВЕРЬ СЕБЯ";color:win.cool}
                    TextEdit {
                        width:parent.width;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap
                        font.pixelSize:reader.zoom;font.family:"Segoe UI";color:win.ink
                        textFormat:reader.sourceMode?TextEdit.PlainText:TextEdit.RichText
                        property string task:reader.challenge?reader.ticket.challenge[0]:""
                        text:reader.sourceMode?task:cx.query("render",{text:task})
                    }
                    Row {
                        spacing:12
                        Btn {objectName:"toggleSolution";label:reader.solution?"Скрыть ответ":"Сверить решение";selected:true;tint:win.cool
                            onClicked:{
                                reader.solution=!reader.solution
                                if(reader.solution)Qt.callLater(function(){
                                    if(scroll)scroll.contentY=Math.max(0,scroll.contentHeight-scroll.height)
                                })
                            }}
                        Btn {objectName:"copyChallenge";label:"Копировать условие";onClicked:reader.copy(true)}
                    }
                    TextEdit {
                        width:parent.width;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap
                        font.pixelSize:reader.zoom;font.family:"Segoe UI";color:win.cool
                        visible:reader.challenge && reader.solution
                        textFormat:reader.sourceMode?TextEdit.PlainText:TextEdit.RichText
                        property string solutionText:visible?reader.ticket.challenge[1]:""
                        text:reader.sourceMode?solutionText:cx.query("render",{text:solutionText})
                    }
                }
            }
        }
        Loader {active:reader.tab===2;x:23;y:paper.contentTop;width:paper.width-46;height:paper.height-paper.contentTop-24;source:"Lab.qml"}
    }
    Plate {
        x:reader.width-382;y:65;width:382;height:reader.height-65;frame:true;mark:win.cool
        Column {x:22;y:25;spacing:17;visible:!reader.checking
            Heading {text:"Освоение";font.pixelSize:24}
            Row {spacing:7
                Repeater {model:["Начало","В работе","Понял"]
                    Btn {required property string modelData;required property int index;width:107;size:15;label:modelData;selected:reader.ticket?.status===index;onClicked:reader.mark(index,!!reader.ticket.secured)}}
            }
            Btn {width:335;selected:!!reader.ticket?.secured;tint:win.cool;label:selected?"Закреплено":"Закрепить";onClicked:reader.mark(reader.ticket.status,!reader.ticket.secured)}
            Heading {text:"Заметки";font.pixelSize:24}
            Memo {width:335;height:168+(reader.height-744)*0.58;key:"note"+win.ticket;hint:"Сохраняются автоматически"}
            Heading {text:"История проверок";font.pixelSize:24}
            ListView {width:336;height:200+(reader.height-744)*0.42;clip:true;spacing:11;model:reader.ticket?.checks||[]
                delegate:Column {required property var modelData;width:327;spacing:3
                    Tag {text:win.date(parent.modelData.at)+"   "+({correct:"Верно",partial:"Частично",wrong:"Ошибка",forgot:"Забыл"})[parent.modelData.grade];color:parent.modelData.grade==="correct"?win.cool:win.gold}
                    T {width:323;wrapMode:Text.Wrap;elide:Text.ElideNone;font.pixelSize:16;text:parent.modelData.note}
                }
                T {visible:!parent.count;text:"Пока нет оценок";color:win.dim}
            }
        }
        Column {x:22;y:25;spacing:17;visible:reader.checking
            Heading {text:reader.answer?"Сверка":"Самопроверка";font.pixelSize:24}
            Memo {id:reply;objectName:"reviewReply";width:335;height:(reader.answer?123:355)+reader.height-744;key:reader.series?reader.draft+"answer":"answer"+win.ticket+(reader.practice && reader.exercise?"/"+(reader.questionIndex+1):"");hint:"Ответь устно или запиши решение здесь"}
            Btn {width:335;filled:!reader.answer;label:reader.answer?(reader.practice?"Вернуться к условию":"Скрыть ответ"):reader.practice?"Пример по теме":"Сверить ответ";onClicked:{reader.answer=!reader.answer;scroll.contentY=0}}
            Memo {id:err;objectName:"reviewNote";width:335;height:113;visible:reader.answer;key:reader.series?reader.draft+"error":"error"+win.ticket;hint:"Где возникла ошибка?"}
            Grid {columns:2;spacing:8;visible:reader.answer && (reader.ticket?.kind==="theory" || reader.examTask)
                Repeater {model:["Верно","Частично","Ошибка","Забыл"]
                    Btn {required property string modelData;required property int index;label:modelData;width:163;selected:true;tint:index===0?win.cool:index===1?win.gold:win.red;onClicked:reader.grade(["correct","partial","wrong","forgot"][index])}}
            }
            Btn {visible:reader.answer&&reader.practice&&!reader.examTask;label:"Отметить как понятное";onClicked:{reader.mark(2,!!reader.ticket.secured);reader.checking=false}}
            Btn {label:"Очистить черновик";width:335;onClicked:reply.text=""}
        }
    }
}
