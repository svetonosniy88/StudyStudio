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
    property bool confident:false
    property bool revealed:false
    onAnswerChanged:if(answer)revealed=true
    onCheckingChanged:{confident=false;revealed=false}
    onExerciseChanged:{confident=false;revealed=false}
    property bool sourceMode:false
    property bool practice:ticket?.kind==="practice"
    property int tab:0
    property int zoom:20
    property bool showMarks:false
    property var marks:currentId?cx.query("marks",{id:currentId,version:win.bookmarkVersion}):[]
    property var pendingMark:null
    function selection(){
        if(checking || tab===2 || !body.selectedText.trim())return null
        const pos=body.selectionStart,end=body.selectionEnd
        return {ticket:currentId,tab:tab,exercise:exercise,source:sourceMode,offset:pos,
            quote:body.getText(pos,end),prefix:body.getText(Math.max(0,pos-32),pos),
            suffix:body.getText(end,Math.min(body.length,end+32)),note:""}
    }
    function jump(mark){
        restoreScroll.stop()
        checking=false
        exercise=Math.min(mark.exercise,taskCount)
        tab=mark.tab;sourceMode=mark.source;showMarks=true
        pendingMark=mark
        Qt.callLater(reveal)
    }
    function locate(mark){
        const value=body.plain,quote=mark.quote
        let pos=value.indexOf(quote)
        if(pos<0 || !quote)return -1
        let best=-1,score=-1
        for(;pos>=0;pos=value.indexOf(quote,pos+1)){
            const end=pos+quote.length
            const match=Number(value.slice(Math.max(0,pos-mark.prefix.length),pos)===mark.prefix)+
                        Number(value.slice(end,end+mark.suffix.length)===mark.suffix)
            if(match>score || (match===score && Math.abs(pos-mark.offset)<Math.abs(best-mark.offset))){
                best=pos;score=match
            }
        }
        return best
    }
    function reveal(){
        const mark=pendingMark
        pendingMark=null
        if(!mark || mark.ticket!==currentId)return
        const pos=locate(mark)
        if(pos<0){win.toast("Фрагмент изменён · исходная цитата в метке");return}
        focusAt(pos,mark.quote.length)
    }
    function focusAt(pos,len){
        restoreScroll.stop()
        body.select(pos,pos+len)
        const box=body.positionToRectangle(pos)
        scroll.contentY=Math.max(0,Math.min(body.y+box.y-67,scroll.contentHeight-scroll.height))
    }
    function savePosition(){
        if(!currentId)return
        const key=series?draft:currentId
        win.readingPositions[key]={tab:tab,exercise:exercise,zoom:zoom,source:sourceMode,y:scroll.contentY,
            checking:checking,answer:answer,confident:confident,revealed:revealed,marks:showMarks,solution:solution}
    }
    function move(delta){
        savePosition()
        win.ticket=order[pos+delta].id
    }
    function reset(){
        if(!ticket)return
        const saved=win.readingPositions[series?draft:ticket.id]
        checking=series;answer=false;confident=false;revealed=false;solution=false;tab=saved?.tab??0;sourceMode=!!saved?.source
        exercise=Math.min(saved?.exercise??0,ticket.exercises)
        zoom=saved?.zoom??zoom
        if(saved){
            checking=series||!!saved.checking;answer=!!saved.answer;confident=!!saved.confident
            revealed=!!saved.revealed;showMarks=!!saved.marks;solution=!!saved.solution
        }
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
    onCurrentIdChanged:{showMarks=false;reset()}
    Component.onCompleted:reset()
    function mark(level,secured){
        if(cx.act("mark",{id:win.ticket,status:level,secured:secured}))win.revision++
    }
    function grade(g){
        if(cx.act(examTask?"gradeExercise":"grade",{id:win.ticket,grade:g,note:err.text,exercise:questionIndex,confident:confident,
            round:series?win.roundKey:"",step:win.seriesStep})){
            if(series)delete win.readingPositions[draft]
            else{err.text="";confident=false;answer=false;revealed=false}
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
        Row {
            id:markerTools;x:22;y:14;spacing:6
            visible:!reader.checking && reader.tab!==2 && !!body.selectedText.trim()
            Btn {objectName:"markSelection";label:"+ Метка";size:14;height:34;tint:win.cool;selected:true;onClicked:{reader.showMarks=true;win.form("Метка",reader.selection())}}
            Btn {label:"В план";size:14;height:34;visible:tools.x>215;onClicked:win.edit()}
        }
        Tag {visible:!markerTools.visible;x:27;y:22;width:tools.x-45;text:reader.checking&&!reader.answer?"":reader.ticket?.topic_title||"";color:win.cool}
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
                    id:body;objectName:"ticketBody";persistentSelection:true
                    selectionColor:"#74502c";selectedTextColor:win.ink
                    property string plain:{const html=text;return getText(0,length)}
                    property var chapters:reader.sourceMode || !text?[]:cx.query("outline",{html:text})
                    TapHandler {
                        id:hold
                        acceptedButtons:Qt.LeftButton
                        longPressThreshold:0.24
                        onLongPressed:{
                            const p=point.position,link=body.linkAt(p.x,p.y)
                            if(!link.startsWith("term:"))return
                            const desc=cx.query("definition",{term:link.slice(5)})
                            if(!desc)return
                            const pt=body.mapToItem(paper,p.x,p.y)
                            tip.value=desc
                            tip.x=Math.max(16,Math.min(paper.width-tip.width-16,pt.x-34))
                            tip.y=pt.y+tip.height+38<paper.height?pt.y+23:Math.max(6,pt.y-tip.height-23)
                        }
                        onPressedChanged:if(!pressed)tip.value=""
                    }
                    width:parent.width;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap
                    font.pixelSize:reader.zoom;font.family:"Segoe UI";color:win.ink
                    textFormat:reader.sourceMode?TextEdit.PlainText:TextEdit.RichText
                    property string input:!reader.ticket||reader.checking&&!reader.answer&&!reader.practice?"":
                        (reader.tab===1||reader.checking&&reader.answer&&reader.practice?reader.ticket.explanation:reader.statement)||"Нет текста для этого раздела."
                    text:reader.sourceMode?input:cx.query("render",{text:input,terms:true})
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
        Item {
            id:rail
            visible:reader.tab!==2 && !reader.checking
            x:3;y:paper.contentTop;width:25;height:scroll.height
            property var pins:reader.marks.filter(m=>m.tab===reader.tab && m.exercise===reader.exercise && m.source===reader.sourceMode)
            function railY(pos){
                if(pos<0)return 0
                const size=body.height,place=body.y+body.positionToRectangle(pos).y
                return Math.round(Math.min(1,place/Math.max(1,scroll.contentHeight))*(height-20))
            }
            Repeater {
                model:body.chapters
                Item {
                    required property var modelData
                    x:0;y:rail.railY(modelData.offset);width:12;height:20
                    Rectangle {x:1;y:8;width:11;height:3;color:win.cool}
                    Click {id:chapterHover;onClicked:reader.focusAt(parent.modelData.offset,parent.modelData.quote.length)}
                    ToolTip.visible:chapterHover.containsMouse
                    ToolTip.text:modelData.quote.slice(0,80)
                }
            }
            Repeater {
                model:rail.pins
                Item {
                    required property var modelData
                    property int pos:reader.locate(modelData)
                    x:12;y:rail.railY(pos);width:14;height:20;visible:pos>=0
                    Rectangle {x:3;y:6;width:8;height:8;rotation:45;color:win.hot}
                    Click {id:pinHover;onClicked:reader.jump(parent.modelData)}
                    ToolTip.visible:pinHover.containsMouse
                    ToolTip.text:(modelData.note||modelData.quote).slice(0,90)
                }
            }
        }
        Plate {
            id:tip;objectName:"termHint";property string value:""
            visible:value!=="" && scroll.visible && hold.pressed;z:8
            width:Math.min(435,paper.width-32);height:definition.implicitHeight+36;cut:10;frame:true
            mark:win.cool;borderColor:win.cool;fillColor:"#132522"
            T {id:definition;x:18;y:16;width:parent.width-36;text:tip.value;wrapMode:Text.Wrap;elide:Text.ElideNone;font.pixelSize:17}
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
            Row {
                spacing:7
                Btn {width:172;size:16;label:"Проверки";selected:!reader.showMarks;onClicked:reader.showMarks=false}
                Btn {width:156;size:16;tint:win.cool;label:"Метки  "+reader.marks.length;selected:reader.showMarks;onClicked:reader.showMarks=true}
            }
            ListView {
                visible:reader.showMarks;width:335;height:180+(reader.height-744)*0.42;clip:true;model:reader.marks
                ScrollBar.vertical:ScrollBar {}
                delegate:Item {
                    required property var modelData
                    width:327;height:72
                    Tag {width:265;y:6;color:win.cool;text:parent.modelData.note||"Фрагмент";font.letterSpacing:0}
                    T {width:265;y:33;font.pixelSize:16;text:parent.modelData.quote}
                    Click {onClicked:reader.jump(parent.modelData)}
                    Btn {x:273;y:11;width:47;icon:"\ue70f";onClicked:win.form("Метка",parent.modelData)}
                }
                T {visible:!parent.count;width:316;wrapMode:Text.Wrap;color:win.dim;text:"Выдели текст в билете и нажми «+ Метка»."}
            }
            ListView {visible:!reader.showMarks;width:336;height:180+(reader.height-744)*0.42;clip:true;spacing:11;model:reader.ticket?.checks||[]
                delegate:Column {required property var modelData;width:327;spacing:3
                    Tag {text:win.date(parent.modelData.at)+"   "+(parent.modelData.confident?"Уверенная ошибка":({correct:"Верно",partial:"Частично",wrong:"Ошибка",forgot:"Забыл"})[parent.modelData.grade]);color:parent.modelData.confident?win.red:parent.modelData.grade==="correct"?win.cool:win.gold}
                    T {width:323;wrapMode:Text.Wrap;elide:Text.ElideNone;font.pixelSize:16;text:parent.modelData.note}
                }
                T {visible:!parent.count;text:"Пока нет оценок";color:win.dim}
            }
        }
        Column {x:22;y:25;spacing:17;visible:reader.checking
            Item {
                width:335;height:32
                Heading {text:reader.answer?"Сверка":"Самопроверка";font.pixelSize:24}
                Btn {objectName:"confidence";anchors.right:parent.right;width:123;height:32;size:15
                    visible:(!reader.practice||reader.examTask) && (!reader.revealed||reader.confident)
                    enabled:!reader.revealed;selected:reader.confident;tint:win.cool
                    label:reader.confident?"✓ Уверен":"Уверен";onClicked:reader.confident=!reader.confident}
            }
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
