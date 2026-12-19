import QtQuick
import QtQuick.Controls.Basic

Item {
    id:work
    property string subject:win.subject
    property var meta:win.lib.subjects.find(s=>s.id===subject)
    property var subset:win.lib.items.filter(t=>t.sub===subject)
    property var topics:win.lib.topics.filter(t=>t.subject_id===subject)
    property var queue:win.seriesQueue
    property var step:win.seriesStep
    property var hits:win.seriesHits
    property var drill:win.seriesMode
    function back(){
        if(win.ticket){win.seriesQueue=[];win.ticket="";return true}
        if(win.subject){win.subject="";win.choose("");return true}
        if(win.workTab!=="Дисциплины"){win.workTab="Дисциплины";return true}
        return false
    }
    function start(mode,low,high){
        let rows=subset.filter(t=>t.kind==="theory" && (t.topic_id!=="ma-archive-supplement"||high>82||mode==="Ошибки") && (!low||t.number>=low)&&(!high||t.number<=high))
        if(mode==="Ошибки")rows=rows.filter(t=>t.last&&t.last!=="correct")
        if(!rows.length){win.toast("Нет билетов для этого набора");return}
        if(mode==="Экзамен"){
            for(let i=rows.length-1;i>0;i--){
                let j=Math.floor(Math.random()*(i+1)),temp=rows[i];rows[i]=rows[j];rows[j]=temp
            }
            rows=rows.slice(0,3)
        }
        win.seriesQueue=rows.map(t=>t.id);win.seriesStep=0;win.seriesHits=0;win.seriesMode=mode
        win.ticket=queue[0]
    }
    function advance(grade){
        if(!queue.length)return
        if(grade==="correct")win.seriesHits++
        ++win.seriesStep
        if(step>=queue.length){win.toast("Верно  "+hits+" из "+queue.length);back()}
        else win.ticket=queue[step]
    }
    Loader {
        anchors.fill:parent
        sourceComponent:win.ticket?reader:win.subject?catalogue:overview
    }
    Component {
        id:overview
        Item {
            Row {spacing:10
                Repeater {model:["Дисциплины","Задачи занятия","Лаборатория"]
                    Btn {required property string modelData;label:modelData;selected:win.workTab===label;onClicked:win.workTab=label}}
            }
            Row {anchors.right:parent.right;spacing:10
                Btn {label:"Строгий";selected:win.c.strict;onClicked:win.mode(true)}
                Btn {label:"Свободный";selected:!win.c.strict;onClicked:win.mode(false)}
            }
            Loader {y:67;width:1406;height:677;sourceComponent:win.workTab==="Дисциплины"?subjects:win.workTab==="Лаборатория"?models:free}
        }
    }
    Component {
        id:subjects
        GridView {
            clip:true;cellWidth:703;cellHeight:338;model:win.lib.subjects
            delegate:Plate {
                required property var modelData;required property int index
                width:691;height:326;frame:true;mark:index%2?win.cool:win.hot
                borderColor:hover.containsMouse?mark:win.line
                Tag {x:32;y:28;text:"0"+(parent.index+1)+"    "+parent.modelData.short.toUpperCase();color:parent.mark;font.pixelSize:17}
                Stripes {x:583;y:30;height:12;tint:parent.mark}
                T {x:30;y:72;width:583;height:96;wrapMode:Text.WordWrap;maximumLineCount:2;font.family:win.display;font.bold:true;font.pixelSize:33;text:parent.modelData.name}
                Tag {x:32;y:198;text:"Освоено  "+parent.modelData.learned+" из "+parent.modelData.total+"     Ошибки  "+parent.modelData.errors;color:win.ink}
                Row {x:32;y:239;spacing:3
                    Repeater {model:63;Rectangle {required property int index;width:7;height:8;color:index<63*parent.parent.modelData.learned/Math.max(1,parent.parent.modelData.total)?parent.parent.mark:win.line}}}
                T {x:32;y:267;text:parent.modelData.exam_date?"Экзамен   "+win.date(parent.modelData.exam_date):"Открыть материалы";font.pixelSize:16;color:win.dim}
                T {x:620;y:253;text:"→";color:parent.mark;font.pixelSize:30}
                Click {id:hover;onClicked:{win.subject=parent.modelData.id;win.choose(win.subject)}}
            }
        }
    }
    Component {
        id:free
        Plate {
            frame:true
            Heading {x:30;y:26;text:"Задачи занятия"}
            T {x:30;y:81;text:"Отмечай сделанное вручную. Незавершённые задачи останутся в журнале.";color:win.dim}
            Field {id:task;x:30;y:140;width:927;placeholderText:"Новая задача";Component.onCompleted:text=cx.query("read",{id:"free"})||""
                onTextEdited:cx.write("free",text);onAccepted:add.clicked()}
            Btn {id:add;x:974;y:140;width:175;filled:true;label:"Добавить";onClicked:if(cx.act("free",{title:task.text,day:win.db.today,main:false})){task.text="";cx.write("free","")}}
            Btn {x:1163;y:140;width:210;label:"Из журнала";onClicked:win.form("Из журнала")}
            ListView {x:30;y:211;width:1340;height:435;clip:true
                model:win.db.linked
                delegate:TaskRow {required property var modelData;width:1340;entry:modelData}}
        }
    }
    Component {id:models;Lab {}}
    Component {
        id:catalogue
        Item {
            Btn {width:52;icon:"\ue72b";onClicked:work.back()}
            Heading {x:78;y:3;width:510;text:work.meta?.short||""}
            Field {id:lower;x:598;width:90;placeholderText:"От №"}
            Field {id:upper;x:694;width:90;placeholderText:"До №"}
            Row {x:800;spacing:10
                Repeater {model:["Тренажёр","Ошибки","Экзамен"]
                    Btn {required property string modelData;label:modelData;width:195;onClicked:work.start(label,Number(lower.text),Number(upper.text))}}
            }
            Plate {
                y:67;width:1406;height:677;frame:true
                Field {id:filter;x:26;y:24;width:637;placeholderText:"Название или номер билета"}
                Pick {id:topic;x:682;y:24;width:430;model:["Все темы"].concat(work.topics.map(t=>t.title))}
                Pick {id:kind;x:1130;y:24;width:247;model:["Все материалы","Теория","Практика"]}
                ListView {id:items;x:26;y:95;width:1355;height:553;clip:true
                    model:work.subset.filter(t=>(!kind.currentIndex || t.kind===(kind.currentIndex===1?"theory":"practice"))
                        &&(!topic.currentIndex || t.topic_id===work.topics[topic.currentIndex-1]?.id)
                        &&(t.number+" "+t.title).toLowerCase().includes(filter.text.toLowerCase()))
                    delegate: Rectangle {
                        required property var modelData
                        width:1352;height:75;color:hover.containsMouse?"#292b2a":"transparent"
                        Rectangle {y:74;height:1;width:parent.width;color:win.line}
                        Tag {x:5;y:23;text:String(parent.modelData.number).padStart(2,"0");font.pixelSize:22;color:win.hot}
                        T {x:79;y:9;width:1030;text:parent.modelData.title}
                        T {x:79;y:40;width:1030;text:(parent.modelData.kind==="theory"?"Теория":"Практика")+"   ·   "+parent.modelData.topic;font.pixelSize:15;color:win.dim}
                        Tag {x:1124;y:25;text:parent.modelData.secured?"Закреплено":(["Не начато","В работе","Освоено"])[parent.modelData.status];color:parent.modelData.status===2?win.cool:win.dim}
                        T {x:1303;y:18;text:"›";font.pixelSize:26}
                        Click {id:hover;onClicked:win.ticket=parent.modelData.id}
                    }
                    ScrollBar.vertical:ScrollBar{}
                    T {visible:items.count===0;text:"В этой выборке нет материалов.";color:win.dim}
                }
            }
        }
    }
    Component {
        id:reader
        Reader {
            series:work.queue.length>0
            caption:work.drill+"   "+(work.step+1)+" из "+work.queue.length
            onGoBack:work.back()
            onGraded:grade=>work.advance(grade)
        }
    }
}
