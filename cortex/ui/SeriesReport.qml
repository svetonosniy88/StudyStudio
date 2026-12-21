import QtQuick
import QtQuick.Controls.Basic

Item {
    id:report
    signal exitReport()
    signal retry(var cards)
    property var run:cx.query("report",{subject:win.resultsSubject})
    property var rows:run?run.cards.map((card,i)=>Object.assign({position:i},card,run.answers[i])):[]
    property var misses:rows.filter(row=>row.grade!=="correct")
    property var selection:win.onlyMisses?misses:rows
    property var current:rows[win.resultRow]||{}
    property var grades:["correct","partial","wrong","forgot"]
    property var names:({correct:"Верно",partial:"Частично",wrong:"Ошибка",forgot:"Забыл"})
    property var colors:({correct:win.cool,partial:win.gold,wrong:win.red,forgot:win.hot})
    function label(row){
        return row.exercise==null?"Билет № "+row.number:"Практикум № "+row.number+"   /   Задача "+(row.exercise+1)
    }
    function repeat(source){
        const cards=source.filter(r=>!r.changed).map(r=>r.exercise==null?{id:r.id}:{id:r.id,exercise:r.exercise})
        if(!cards.length){win.toast("Условия изменились. Выбери задачи заново в каталоге.");return}
        retry(cards)
    }
    function review(){
        const row=current
        if(row.exercise!=null){
            win.readingPositions[row.id]={tab:0,exercise:row.changed?0:row.exercise+1,y:0}
        }
        win.openTicket(row.id)
    }
    Btn {width:52;icon:"\ue72b";onClicked:report.exitReport()}
    Heading {x:75;y:3;text:"Итоги   /   "+(report.run?.mode||"");width:530}
    Tag {x:612;height:44;text:win.sub(win.resultsSubject)+"    "+win.date(report.run?.finished)+"   "+(report.run?.finished?.slice(11,16)||"");color:win.dim}
    Row {anchors.right:parent.right;spacing:12
        Btn {objectName:"repeatSeries";label:"Ещё раз";width:151;onClicked:report.repeat(report.rows)}
        Btn {objectName:"repeatMisses";label:"Повторить ошибки  ·  "+report.misses.length;enabled:!!report.misses.length
            filled:true;width:270;onClicked:report.repeat(report.misses)}
    }
    Plate {
        x:0;y:66;width:parent.width;height:145;frame:true;mark:win.cool
        Tag {x:29;y:20;text:"ВЕРНО  /  ВСЕГО";color:win.cool}
        Tag {x:26;y:44;text:(report.rows.length-report.misses.length)+" / "+report.rows.length;font.pixelSize:39;color:win.ink}
        Row {
            x:297;y:23;spacing:14
            Repeater {
                model:report.grades
                Item {
                    required property string modelData
                    width:(report.width-350)/4;height:60
                    Rectangle {width:3;y:5;height:44;color:report.colors[parent.modelData]}
                    T {x:18;height:55;text:report.names[parent.modelData];color:win.ink}
                    Tag {anchors.right:parent.right;anchors.rightMargin:31;height:55;text:report.rows.filter(r=>r.grade===parent.modelData).length
                        color:report.colors[parent.modelData];font.pixelSize:29}
                }
            }
        }
        Row {
            x:29;y:104;width:parent.width-58;spacing:Math.min(6,width/Math.max(1,report.rows.length)*.18)
            Repeater {
                model:report.rows
                Rectangle {
                    required property var modelData
                    width:(parent.width+parent.spacing)/report.rows.length-parent.spacing;height:13
                    color:report.colors[modelData.grade]
                    Rectangle {y:18;height:3;width:parent.width;visible:parent.modelData.position===win.resultRow;color:win.ink}
                    Click {onClicked:{if(parent.modelData.grade==="correct")win.onlyMisses=false;win.resultRow=parent.modelData.position;list.reveal()}}
                }
            }
        }
    }
    Plate {
        y:231;width:Math.floor(parent.width*.57);height:parent.height-y;frame:true
        Heading {x:26;y:23;text:"Карточки";font.pixelSize:24}
        Row {anchors.right:parent.right;anchors.rightMargin:24;y:17;spacing:10
            Btn {label:"Все";height:39;selected:!win.onlyMisses;onClicked:{win.onlyMisses=false;list.reveal()}}
            Btn {objectName:"filterMisses";label:"С ошибками";height:39;selected:win.onlyMisses;enabled:!!report.misses.length
                onClicked:{win.onlyMisses=true;if(report.current.grade==="correct")win.resultRow=report.misses[0].position;list.reveal()}}
        }
        ListView {
            id:list
            x:26;y:76;width:parent.width-48;height:parent.height-96;clip:true
            model:report.selection
            boundsBehavior:Flickable.StopAtBounds
            function reveal(){Qt.callLater(function(){if(list)list.positionViewAtIndex(report.selection.findIndex(r=>r.position===win.resultRow),ListView.Contain)})}
            Component.onCompleted:reveal()
            ScrollBar.vertical:ScrollBar {}
            delegate:Rectangle {
                required property var modelData
                id:row
                width:list.width-11;height:81
                property bool chosen:modelData.position===win.resultRow
                color:chosen?"#30251f":hover.containsMouse?"#242828":"transparent"
                Rectangle {visible:row.chosen;width:3;height:80;color:win.hot}
                Tag {x:16;y:14;text:String(row.modelData.position+1).padStart(2,"0");color:row.chosen?win.hot:win.dim}
                Tag {x:63;y:12;text:report.label(row.modelData);font.pixelSize:14}
                T {x:62;y:35;width:row.width-92;text:row.modelData.title;font.pixelSize:18}
                Tag {anchors.right:parent.right;anchors.rightMargin:18;y:12;text:(row.modelData.confident?"!  ":"")+report.names[row.modelData.grade];color:report.colors[row.modelData.grade]}
                Rectangle {y:80;width:parent.width;height:1;color:win.line}
                Click {id:hover;onClicked:win.resultRow=row.modelData.position}
            }
        }
    }
    Plate {
        x:Math.floor(parent.width*.57)+20;y:231;width:parent.width-x;height:parent.height-y;frame:true;mark:win.cool
        Tag {x:28;y:24;width:parent.width-199;text:report.label(report.current);color:win.cool}
        Tag {anchors.right:parent.right;anchors.rightMargin:28;y:24;text:report.current.confident?"Уверенная ошибка":report.names[report.current.grade]||"";color:report.colors[report.current.grade]||win.dim}
        Flickable {
            id:details
            x:28;y:63;width:parent.width-54;height:parent.height-158;clip:true
            contentHeight:detail.height;contentWidth:width;boundsBehavior:Flickable.StopAtBounds
            ScrollBar.vertical:ScrollBar {}
            Connections {target:win;function onResultRowChanged(){details.contentY=0}}
            Column {
                id:detail;width:parent.width-16;spacing:14
                T {width:parent.width;wrapMode:Text.Wrap;elide:Text.ElideNone;font.family:win.display;font.pixelSize:25;font.bold:true;text:report.current.title||""}
                T {visible:!!report.current.changed;width:parent.width;wrapMode:Text.Wrap;color:win.gold;text:"Условия изменились. Этот практикум исключён из повтора."}
                Rectangle {width:parent.width;height:1;color:win.line}
                Tag {text:"КОММЕНТАРИЙ";color:win.gold}
                T {width:parent.width;wrapMode:Text.Wrap;elide:Text.ElideNone;font.pixelSize:17;color:report.current.note?win.ink:win.dim;text:report.current.note||"Без комментария"}
                Tag {text:"МОЙ ОТВЕТ";color:win.cool}
                TextEdit {width:parent.width;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;textFormat:TextEdit.PlainText
                    font.family:win.mono;font.pixelSize:17;color:report.current.reply?win.ink:win.dim;text:report.current.reply||"Ответ не записан"}
            }
        }
        Btn {objectName:"reviewMaterial";x:28;y:parent.height-74;width:parent.width-56;height:48;selected:true;tint:win.cool
            label:report.current.exercise==null?"Открыть билет":report.current.changed?"Открыть практикум":"Открыть задачу";onClicked:report.review()}
    }
}
