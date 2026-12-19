import QtQuick
import QtQuick.Controls.Basic

Item {
    id:reader
    property bool series:false
    property string caption:""
    signal goBack()
    signal graded(string grade)
    property var ticket:win.ticket?cx.query("ticket",{id:win.ticket}):null
    property var order:win.lib.items.filter(t=>t.sub===win.subject && t.kind===ticket?.kind)
    property int pos:order.findIndex(t=>t.id===win.ticket)
    property bool checking:false
    property bool answer:false
    property bool sourceMode:false
    property bool practice:ticket?.kind==="practice"
    property int tab:0
    property int zoom:20
    function reset(){
        if(!ticket)return
        checking=series;answer=false;tab=0;sourceMode=false
        if(scroll)scroll.contentY=0
    }
    onTicketChanged:reset()
    Component.onCompleted:reset()
    function mark(level,secured){
        if(cx.act("mark",{id:win.ticket,status:level,secured:secured}))ticket=cx.query("ticket",{id:win.ticket})
    }
    function grade(g){
        if(cx.act("grade",{id:win.ticket,grade:g,note:err.text})){
            err.text=""
            ticket=cx.query("ticket",{id:win.ticket})
            graded(g)
        }
    }
    Btn {width:50;icon:"\ue72b";onClicked:reader.goBack()}
    Tag {x:73;y:12;color:win.hot;width:354;text:reader.series?reader.caption:win.sub(win.subject)+"    № "+(reader.ticket?.number||"");font.pixelSize:18}
    Row {x:420;spacing:10;visible:!reader.checking
        Repeater {model:["Материал","Разбор","Модель"]
            Btn {required property string modelData;required property int index;label:modelData;selected:index===reader.tab;onClicked:{reader.tab=index;scroll.contentY=0}}}
        Btn {label:"Связи  "+(reader.ticket?.links.length||0);enabled:!!reader.ticket?.links.length;onClicked:win.form("Связанные материалы",{ids:reader.ticket.links})}
    }
    Row {x:1048;spacing:10;visible:!reader.series
        Btn {width:50;label:"‹";enabled:reader.pos>0;onClicked:win.ticket=reader.order[reader.pos-1].id}
        Btn {width:50;label:"›";enabled:reader.pos<reader.order.length-1;onClicked:win.ticket=reader.order[reader.pos+1].id}
        Btn {width:237;filled:true;label:reader.checking?"К чтению":"Самопроверка";onClicked:{reader.checking=!reader.checking;reader.tab=0;reader.answer=false;scroll.contentY=0}}
    }
    Plate {
        x:0;y:65;width:1005;height:679;frame:true
        Tag {x:31;y:22;width:672;text:reader.ticket?.topic_title||"";color:win.cool}
        Btn {x:729;y:14;height:34;width:121;label:"Исходник";size:15;selected:reader.sourceMode;visible:reader.tab!==2;onClicked:reader.sourceMode=!reader.sourceMode}
        Btn {x:865;y:14;height:34;width:47;label:"−";onClicked:reader.zoom=Math.max(15,reader.zoom-1)}
        Btn {x:924;y:14;height:34;width:47;label:"+";onClicked:reader.zoom=Math.min(32,reader.zoom+1)}
        Flickable {
            id:scroll;x:31;y:61;width:952;height:595;clip:true;visible:reader.tab!==2
            boundsBehavior:Flickable.StopAtBounds
            contentHeight:article.height+36;contentWidth:Math.max(width,body.contentWidth+10)
            ScrollBar.vertical:ScrollBar{}
            ScrollBar.horizontal:ScrollBar{}
            Column {
                id:article;width:921;spacing:19
                T {width:921;wrapMode:Text.WordWrap;elide:Text.ElideNone;font.family:win.display;font.bold:true;font.pixelSize:32;text:reader.ticket?.title||""}
                TextEdit {
                    width:920;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap
                    font.pixelSize:reader.zoom;font.family:"Segoe UI";color:win.gold
                    textFormat:reader.sourceMode?TextEdit.PlainText:TextEdit.RichText
                    text:!reader.ticket?"":reader.sourceMode?reader.ticket.question:cx.query("render",{text:reader.ticket.question})
                }
                Rectangle {width:920;height:1;color:win.line}
                TextEdit {
                    id:body
                    width:920;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap
                    font.pixelSize:reader.zoom;font.family:"Segoe UI";color:win.ink
                    textFormat:reader.sourceMode?TextEdit.PlainText:TextEdit.RichText
                    property string input:!reader.ticket||reader.checking&&!reader.answer&&!reader.practice?"":
                        (reader.tab===1||reader.checking&&reader.answer&&reader.practice?reader.ticket.explanation:reader.ticket.main)||"Нет текста для этого раздела."
                    text:reader.sourceMode?input:cx.query("render",{text:input})
                }
            }
        }
        Loader {active:reader.tab===2;x:23;y:62;width:959;height:593;source:"Lab.qml"}
    }
    Plate {
        x:1024;y:65;width:382;height:679;frame:true;mark:win.cool
        Column {x:22;y:25;spacing:17;visible:!reader.checking
            Heading {text:"Освоение";font.pixelSize:24}
            Row {spacing:7
                Repeater {model:["Начало","В работе","Освоено"]
                    Btn {required property string modelData;required property int index;width:107;size:15;label:modelData;selected:reader.ticket?.status===index;onClicked:reader.mark(index,!!reader.ticket.secured)}}
            }
            Btn {width:335;selected:!!reader.ticket?.secured;tint:win.cool;label:selected?"Закреплено":"Закрепить";onClicked:reader.mark(reader.ticket.status,!reader.ticket.secured)}
            Heading {text:"Заметки";font.pixelSize:24}
            Memo {width:335;height:168;key:"note"+win.ticket;hint:"Сохраняются автоматически"}
            Heading {text:"История проверок";font.pixelSize:24}
            ListView {width:336;height:200;clip:true;spacing:11;model:reader.ticket?.checks||[]
                delegate:Column {required property var modelData;width:327;spacing:3
                    Tag {text:win.date(parent.modelData.at)+"   "+({correct:"Верно",partial:"Частично",wrong:"Ошибка",forgot:"Забыл"})[parent.modelData.grade];color:parent.modelData.grade==="correct"?win.cool:win.gold}
                    T {width:323;wrapMode:Text.Wrap;elide:Text.ElideNone;font.pixelSize:16;text:parent.modelData.note}
                }
                T {visible:!parent.count;text:"Пока нет оценок";color:win.dim}
            }
        }
        Column {x:22;y:25;spacing:17;visible:reader.checking
            Heading {text:reader.answer?"Сверка":"Самопроверка";font.pixelSize:24}
            Memo {id:reply;width:335;height:reader.answer?123:355;key:"answer"+win.ticket;hint:"Ответь устно или запиши решение здесь"}
            Btn {width:335;filled:!reader.answer;label:reader.answer?"Скрыть ответ":reader.practice?"Показать пример":"Сверить ответ";onClicked:reader.answer=!reader.answer}
            Memo {id:err;width:335;height:113;visible:reader.answer;key:"error"+win.ticket;hint:"Где возникла ошибка?"}
            Grid {columns:2;spacing:8;visible:reader.answer && reader.ticket?.kind==="theory"
                Repeater {model:["Верно","Частично","Ошибка","Забыл"]
                    Btn {required property string modelData;required property int index;label:modelData;width:163;selected:true;tint:index===0?win.cool:index===1?win.gold:win.red;onClicked:reader.grade(["correct","partial","wrong","forgot"][index])}}
            }
            Btn {visible:reader.answer&&reader.ticket?.kind==="practice";label:"Отметить как освоенное";onClicked:{reader.mark(2,!!reader.ticket.secured);reader.checking=false}}
            Btn {label:"Очистить черновик";width:335;onClicked:reply.text=""}
        }
    }
}
