import QtQuick
import QtQuick.Controls.Basic
import "models.js" as Library

Item {
    id:work
    property string subject:win.subject
    property var meta:win.lib.subjects.find(s=>s.id===subject)
    property var subset:win.lib.items.filter(t=>t.sub===subject)
    property var topics:win.lib.topics.filter(t=>t.subject_id===subject)
    property var queue:win.seriesQueue
    property var step:win.seriesStep
    property var drill:win.seriesMode
    function selection(){return workReader.item?.selection?.()||null}
    function jump(anchor){if(workReader.item?.jump)workReader.item.jump(anchor)}
    function saveCatalogue(){
        if(workReader.item && workReader.item.snapshot)workReader.item.snapshot()
    }
    function savePosition(){
        if(win.ticket && workReader.item?.savePosition)workReader.item.savePosition()
    }
    function back(){
        savePosition()
        if(win.ticket && win.trail.length){
            const previous=win.trail[win.trail.length-1]
            win.trail=win.trail.slice(0,-1)
            const item=win.lib.items.find(t=>t.id===previous)
            if(item){win.subject=item.sub;win.ticket=item.id;win.choose(item.sub);return true}
        }
        if(win.ticket){
            win.ticket=""
            win.seriesQueue=[]
            if(win.resultsSubject){win.subject=win.resultsSubject;win.choose(win.subject)}
            return true
        }
        if(win.resultsSubject){win.resultsSubject="";return true}
        if(win.subject){saveCatalogue();win.catalogue={search:"",topic:0,kind:0,y:0};win.subject="";win.choose("");return true}
        if(win.workTab!=="Дисциплины"){win.workTab="Дисциплины";return true}
        return false
    }
    function start(mode,low,high,selection){
        if(!Number.isInteger(low)||!Number.isInteger(high)||low<0||high<0||(high&&low>high)){
            win.toast("Проверь границы диапазона билетов")
            return
        }
        const practical=subject==="sdia" && mode==="Экзамен"
        const picked=!!win.catalogue.picked?.length
        const mixed=picked && mode==="Тренажёр"
        const source=(mode==="Тренажёр" || picked)?selection:subset
        if(!mixed && mode==="Тренажёр" && !source.some(t=>t.kind==="theory")){
            win.toast("Для карточек выберите теоретические билеты")
            return
        }
        let rows=source.filter(t=>(mixed || mode==="Ошибки" || t.kind===(practical?"practice":"theory")) && t.topic_id!=="cx-review" && (t.topic_id!=="ma-archive-supplement"||picked||high>82||mode==="Ошибки") && (!low||t.number>=low)&&(!high||t.number<=high))
        if(mode==="Ошибки"){
            const missed=[]
            for(const row of rows){
                if(row.kind==="practice"){
                    for(const index of row.retry)missed.push({id:row.id,exercise:index})
                }else if(row.last && row.last!=="correct")missed.push(row)
            }
            rows=missed
        }
        if(!rows.length){win.toast("Нет билетов для этого набора");return}
        if(mode!=="Ошибки"){
            for(let i=rows.length-1;i>0;i--){
                let j=Math.floor(Math.random()*(i+1)),temp=rows[i];rows[i]=rows[j];rows[j]=temp
            }
            if(mode==="Экзамен")rows=rows.slice(0,practical?5:3)
        }
        if(mixed){
            const cards=[]
            for(const row of rows){
                if(row.kind==="theory")cards.push({id:row.id})
                else{
                    const count=cx.query("exerciseCount",{id:row.id})
                    if(count)cards.push({id:row.id,exercise:Math.floor(Math.random()*count)})
                }
            }
            if(!cards.length){win.toast("Нет заданий для проверки");return}
            begin(mode,cards)
            return
        }
        begin(mode,rows.map(row=>practical?
            {id:row.id,exercise:Math.floor(Math.random()*cx.query("exerciseCount",{id:row.id}))}:
            row.exercise!==undefined?{id:row.id,exercise:row.exercise}:{id:row.id}))
    }
    function begin(mode,cards){
        const request={subject:subject,mode:mode,cards:cards}
        const current=cx.query("round",{subject:subject})
        if(current){
            request.replace=current.key
            win.form("Новая серия",{request:request,count:current.cards.length-current.answers.length})
        }else if(cx.act("startRound",request))resume()
    }
    function resume(){
        const run=cx.query("round",{subject:subject})
        if(!run)return
        win.roundKey=run.key
        win.seriesStep=run.answers.length
        win.seriesMode=run.mode
        win.examQuestions=run.cards.map(card=>card.exercise??0)
        win.seriesQueue=run.cards.map(card=>card.id)
        win.resultsSubject=""
        win.ticket=run.cards[win.seriesStep].id
    }
    function showReport(){
        win.resultRow=0
        win.onlyMisses=false
        win.resultsSubject=subject
        win.ticket=""
        win.seriesQueue=[]
    }
    function advance(grade){
        if(!queue.length)return
        if(step+1>=queue.length){showReport();return}
        ++win.seriesStep
        if(win.ticket===queue[step])workReader.item.reset()
        else win.ticket=queue[step]
    }
    Loader {
        id:workReader
        anchors.fill:parent
        sourceComponent:win.ticket?reader:win.resultsSubject?report:win.subject?catalogue:overview
    }
    Component {
        id:report
        SeriesReport {
            onExitReport:work.back()
            onRetry:cards=>work.begin("Повтор",cards)
        }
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
            Plate {
                visible:win.workTab==="Дисциплины" && !win.lib.items.length
                y:67;width:parent.width;height:parent.height-67;frame:true
                Column {
                    anchors.centerIn:parent;spacing:22
                    Heading {text:"Пустая библиотека"}
                    T {width:690;wrapMode:Text.Wrap;text:win.lib.canImport?
                        "На компьютере найден каталог Study Studio. Можно загрузить темы, билеты и практику без переноса дневника и истории занятий.":
                        "Для переноса материалов откройте ImportCortex.cmd с новым профилем или подключите локальную папку study-studio-data рядом со StudyStudio."}
                    Btn {visible:win.lib.canImport;filled:true;label:"Загрузить материалы";onClicked:cx.act("importCatalogue",{})}
                }
            }
            Loader {y:67;width:parent.width;height:parent.height-67;sourceComponent:win.workTab==="Дисциплины"?subjects:win.workTab==="Лаборатория"?models:free}
        }
    }
    Component {
        id:subjects
        GridView {
            id:disciplines
            visible:win.lib.items.length>0
            clip:true;cellWidth:width/2;cellHeight:height/2;model:win.lib.items.length?win.lib.subjects:[]
            delegate:Plate {
                required property var modelData;required property int index
                id:subjectCard
                property var materials:win.lib.items.filter(t=>t.sub===modelData.id && t.topic_id!=="cx-review")
                property string recent:win.lastRead[modelData.id]||cx.query("read",{id:"last:"+modelData.id})||""
                readonly property var resumeItem:materials.find(t=>t.id===recent)
                    || materials.find(t=>t.kind===(modelData.id==="sdia"?"practice":"theory") && t.status<2)
                    || materials.find(t=>t.status<2) || materials[0]
                width:disciplines.cellWidth-12;height:disciplines.cellHeight-12;frame:true;mark:index%2?win.cool:win.hot
                borderColor:hover.containsMouse?mark:win.line
                readonly property int daysLeft:modelData.exam_date?
                    Math.round((Date.parse(modelData.exam_date)-Date.parse(win.db.today))/86400000):-1
                Tag {x:32;y:28;text:String(parent.index+1).padStart(2,"0");color:parent.mark;font.pixelSize:18}
                Stripes {x:72;y:33;height:11;tint:parent.mark}
                Tag {anchors.right:parent.right;anchors.rightMargin:30;y:28;visible:parent.daysLeft>=0
                    color:parent.daysLeft<7?win.gold:win.dim
                    text:"Экзамен  "+win.date(parent.modelData.exam_date)+"    "+(parent.daysLeft?"−"+parent.daysLeft+" дн.":"Сегодня")}
                T {x:30;y:63;width:parent.width-62;height:Math.min(100,parent.height-209)
                    wrapMode:Text.WordWrap;maximumLineCount:2;font.family:win.display;font.bold:true
                    font.pixelSize:parent.height>=360?36:32;text:parent.modelData.name}
                SubjectScale {x:32;y:parent.height-153;width:parent.width-64;subject:parent.modelData;tone:parent.mark}
                Click {id:hover;onClicked:{win.subject=parent.modelData.id;win.choose(win.subject)}}
                Row {
                    x:32;y:parent.height-79;spacing:12
                    Btn {
                        objectName:"resume-"+subjectCard.modelData.id
                        label:"Продолжить";filled:true;tint:subjectCard.mark
                        enabled:!!subjectCard.resumeItem
                        onClicked:win.openTicket(subjectCard.resumeItem.id)
                    }
                    Btn {label:"Каталог";onClicked:{win.subject=subjectCard.modelData.id;win.choose(win.subject)}}
                }
                Tag {anchors.right:parent.right;anchors.rightMargin:32;y:parent.height-65
                    visible:!!parent.modelData.unfinished;text:"В серии  "+parent.modelData.unfinished;color:win.gold;font.letterSpacing:0}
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
            Sweep {id:freeSweep;view:freeList;x:30;y:211;width:38;height:435;z:2}
            ListView {id:freeList;property var sweepControl:freeSweep;x:30;y:211;width:1340;height:435;clip:true
                model:win.db.linked
                delegate:TaskRow {required property var modelData;width:1340;entry:modelData}}
        }
    }
    Component {id:models;Lab {}}
    Component {
        id:catalogue
        Item {
            property var picked:win.catalogue.picked||[]
            function snapshot(){
                win.catalogue={search:filter.text,topic:topic.currentIndex,kind:kind.currentIndex,
                    y:items.contentY,ids:items.model.map(t=>t.id),low:lower.text,high:upper.text,picked:picked}
                win.track()
            }
            Btn {width:52;icon:"\ue72b";onClicked:work.back()}
            Heading {x:69;y:3;width:187;font.pixelSize:23;fontSizeMode:Text.HorizontalFit;minimumPixelSize:16;text:work.meta?.short||""}
            Row {x:258;spacing:8
                Btn {objectName:"resumeRound";visible:!!work.meta?.unfinished;width:199;selected:true;tint:win.cool
                    label:"Продолжить · "+(work.meta?.unfinished||0);onClicked:{snapshot();work.resume()}}
                Btn {objectName:"openReport";visible:!!work.meta?.hasReport;width:117;label:"Итоги";onClicked:{snapshot();work.showReport()}}
            }
            Btn {x:598;width:186;visible:picked.length>0;label:"Выбрано "+picked.length+"   ×";tint:win.cool;selected:true;onClicked:picked=[]}
            Field {id:lower;visible:!picked.length;x:598;width:90;placeholderText:"От №";text:win.catalogue.low||""}
            Field {id:upper;visible:!picked.length;x:694;width:90;placeholderText:"До №";text:win.catalogue.high||""}
            Row {anchors.right:parent.right;spacing:10
                Repeater {model:["Тренажёр","Ошибки","Экзамен"]
                    Btn {required property string modelData;label:modelData;width:195;onClicked:{
                        snapshot()
                        work.start(label,picked.length?0:Number(lower.text),picked.length?0:Number(upper.text),
                            picked.length?work.subset.filter(t=>picked.includes(t.id)):items.model)
                    }}}
            }
            Plate {
                y:67;width:parent.width;height:parent.height-67;frame:true
                Field {id:filter;objectName:"catalogueQuery";x:26;y:24;width:parent.width-769;text:win.catalogue.search
                    placeholderText:"Название или точный номер";rightPadding:112
                    property string term:text.trim().toLowerCase().replace(/ё/g,"е")
                    property bool numeric:/^№?\s*\d+$/.test(term)
                    property int numberValue:numeric?Number(term.replace(/^№\s*/,"")):-1
                    onAccepted:if(items.count===1){snapshot();win.ticket=items.model[0].id}
                    Tag {anchors.right:parent.right;anchors.rightMargin:12;height:parent.height;color:items.count?win.cool:win.gold
                        visible:!!filter.term;text:"Найдено "+items.count;font.letterSpacing:0}
                }
                Pick {id:topic;x:parent.width-724;y:24;width:430;currentIndex:win.catalogue.topic;model:["Все темы"].concat(work.topics.map(t=>t.title))}
                Pick {id:kind;objectName:"catalogueFilter";x:parent.width-276;y:24;width:247;currentIndex:win.catalogue.kind;model:["Все материалы","Теория","Практика","Пилотная подборка","С моделью"]}
                Sweep {id:ticketSweep;objectName:"ticketSweep";view:items;tickets:true;chosen:picked;onSelected:ids=>picked=ids
                    x:items.x;y:items.y;height:items.height;width:68;z:2}
                ListView {id:items;objectName:"catalogueResults";x:26;y:95;width:parent.width-51;height:parent.height-124;clip:true
                    Component.onCompleted:Qt.callLater(function(){if(items)items.contentY=Math.min(win.catalogue.y,Math.max(0,items.contentHeight-items.height))})
                    model:work.subset.filter(t=>(!kind.currentIndex || (kind.currentIndex===3?t.pilot:kind.currentIndex===4?Library.pick(t.id)>=0:t.kind===(kind.currentIndex===1?"theory":"practice")))
                        &&(!topic.currentIndex || t.topic_id===work.topics[topic.currentIndex-1]?.id)
                        &&(filter.numeric?t.topic_id!=="cx-review"&&t.number===filter.numberValue:
                            (t.number+" "+t.title).toLowerCase().replace(/ё/g,"е").includes(filter.term)))
                    delegate: Rectangle {
                        required property var modelData
                        width:items.width-3;height:75;color:ticketSweep.checked(modelData)?"#1c3730":hover.containsMouse?"#292b2a":"transparent"
                        Rectangle {y:74;height:1;width:parent.width;color:win.line}
                        Rectangle {x:0;y:20;width:61;height:35;color:"transparent";border.color:ticketSweep.checked(parent.modelData)?win.cool:win.line;visible:parent.modelData.topic_id!=="cx-review"}
                        Tag {x:7;y:23;text:parent.modelData.topic_id==="cx-review"?"↺":String(parent.modelData.number).padStart(2,"0");font.pixelSize:22;color:win.hot}
                        T {x:79;y:9;width:parent.width-322;text:parent.modelData.title}
                        T {x:79;y:40;width:parent.width-322;text:(parent.modelData.kind==="theory"?"Теория":"Практика")+"   ·   "+parent.modelData.topic;font.pixelSize:15;color:win.dim}
                        Tag {x:parent.width-228;y:25;text:parent.modelData.secured?"Закреплено":(["Не начато","В работе","Понял"])[parent.modelData.status];color:parent.modelData.status===2?win.cool:win.dim}
                        T {x:parent.width-49;y:18;text:"›";font.pixelSize:26}
                        Click {id:hover;onClicked:{
                            snapshot()
                            win.ticket=parent.modelData.id
                        }}
                    }
                    ScrollBar.vertical:ScrollBar{}
                    Column {
                        visible:items.count===0;spacing:16
                        T {text:"В этой выборке нет материалов.";color:win.dim}
                        Btn {objectName:"resetFilters";label:"Сбросить поиск и фильтры"
                            visible:!!filter.term||topic.currentIndex>0||kind.currentIndex>0
                            onClicked:{filter.clear();topic.currentIndex=0;kind.currentIndex=0;filter.forceActiveFocus()}}
                    }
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
