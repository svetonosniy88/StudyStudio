import QtQuick
import QtQuick.Controls.Basic

Item {
    id:panel
    height:580
    property var names:Object.keys(win.db.templates)
    property string recommended:win.db.current.forecast.suggested
    property string choice:win.db.applied||recommended
    property var rows:win.db.templates[choice]||[]
    property var forecast:cx.query("templatePreview",{rows:rows})
    property bool editing:false
    property bool creating:false
    property var draft:[]
    function edit(copyDay){
        creating=copyDay
        name.text=copyDay?"":choice
        const source=copyDay?win.db.current.items.filter(t=>t.kind==="task" && (t.status==="plan"||t.status==="done")):rows
        draft=source.map(t=>({title:t.title,main:t.main,length:t.length,at:t.at,block:t.block||"",group:t.group,subject:t.subject}))
        editing=true
    }
    function save(){
        const key=name.text.trim()
        if((creating||key!==choice) && names.includes(key)){
            win.toast("Такой шаблон уже есть. Выбери другое название.")
            return
        }
        if(cx.act("template",{name:key,save:true,rows:draft})){
            choice=key
            editing=false
        }
    }
    Item {
        visible:!panel.editing;anchors.fill:parent
        Pick {
            width:336;model:panel.names;objectName:"templatePicker"
            currentIndex:panel.names.indexOf(panel.choice)
            onActivated:panel.choice=currentText
        }
        Btn {x:350;width:166;label:"Изменить";objectName:"editTemplate";onClicked:panel.edit(false)}
        Btn {x:529;width:225;label:"Создать из дня";onClicked:panel.edit(true)}
        T {
            y:57;width:754;color:win.dim;font.pixelSize:16
            text:win.db.current.title+"    ·    Предложен шаблон «"+panel.recommended+"»"+
                (win.db.applied?"    ·    Применён «"+win.db.applied+"»":"")
        }
        ListView {
            y:98;width:754;height:290;clip:true;model:panel.rows
            ScrollBar.vertical:ScrollBar{}
            delegate:Item {
                required property var modelData
                width:740;height:47
                Tag {x:2;height:47;width:108;color:win.cool;text:parent.modelData.at||({am:"Утро",pm:"Вечер"})[parent.modelData.block]||"День"}
                T {x:116;height:47;width:407;font.pixelSize:17;text:parent.modelData.title}
                Tag {x:532;height:47;width:95;font.letterSpacing:0;color:win.hot;text:parent.modelData.main?"Основная":""}
                Tag {x:632;height:47;width:105;horizontalAlignment:Text.AlignRight;text:parent.modelData.length?parent.modelData.length+" мин":"≈ авто"}
                Rectangle {y:46;width:740;height:1;color:win.line}
            }
        }
        Tag {y:404;color:win.gold;text:"ПОСЛЕ ДОБАВЛЕНИЯ"}
        T {x:195;y:400;width:559;color:win.red;font.pixelSize:16;text:panel.forecast.conflict}
        LoadMeter {y:434;width:754;value:panel.forecast.forecast}
        T {y:523;height:44;width:505;color:win.dim;font.pixelSize:17;text:"Новых задач  "+panel.forecast.add+"     Уже есть  "+panel.forecast.skipped}
        Btn {
            x:518;y:523;width:236;filled:true;objectName:"applyTemplate"
            enabled:panel.forecast.add>0
            label:enabled?"Добавить в план":"Уже в плане"
            onClicked:if(cx.act("template",{name:panel.choice,save:false}))win.closeForm()
        }
    }
    Item {
        visible:panel.editing;anchors.fill:parent
        Field {id:name;objectName:"templateName";width:542;placeholderText:"Название шаблона"}
        Btn {x:556;width:198;label:"Добавить пункт";objectName:"addTemplateRow"
            onClicked:{
                panel.draft=panel.draft.concat({title:"",at:"",length:0,main:false,block:"",group:"",subject:""})
                Qt.callLater(function(){lines.positionViewAtEnd()})
            }}
        Tag {y:65;text:"ЗАДАЧА"}
        Tag {x:305;y:65;text:"БЛОК"}
        Tag {x:433;y:65;text:"НАЧАЛО"}
        Tag {x:529;y:65;text:"МИН."}
        ListView {
            id:lines;y:92;width:754;height:370;clip:true;spacing:8;cacheBuffer:500
            model:panel.draft
            ScrollBar.vertical:ScrollBar{}
            delegate:Item {
                id:line
                required property var modelData
                required property int index
                width:740;height:45
                Field {width:295;font.pixelSize:17;text:line.modelData.title;placeholderText:"Название"
                    onTextEdited:panel.draft[line.index].title=text}
                Pick {x:305;width:118;model:["День","Утро","Вечер"];enabled:!time.text
                    currentIndex:["","am","pm"].indexOf(line.modelData.block)
                    onActivated:panel.draft[line.index].block=["","am","pm"][currentIndex]}
                Field {id:time;x:433;width:87;text:line.modelData.at;font.pixelSize:16;placeholderText:"ЧЧ:ММ"
                    onTextEdited:panel.draft[line.index].at=text}
                Field {x:529;width:73;text:line.modelData.length||"";font.pixelSize:16;placeholderText:"Авто"
                    onTextEdited:panel.draft[line.index].length=text}
                Btn {x:611;width:69;label:"★";selected:line.modelData.main
                    onClicked:{selected=!selected;panel.draft[line.index].main=selected}}
                Btn {x:689;width:48;label:"×";tint:win.red
                    onClicked:panel.draft=panel.draft.filter((t,i)=>i!==line.index)}
            }
        }
        T {y:474;color:win.dim;font.pixelSize:16;text:"★  Основная задача. Если указано время, оно определяет порядок в журнале."}
        Row {y:523;spacing:12
            Btn {label:"Отмена";onClicked:panel.editing=false}
            Btn {label:"Сохранить шаблон";objectName:"saveTemplate";filled:true;onClicked:panel.save()}
        }
    }
}
