import QtQuick
import QtQuick.Controls.Basic

Column {
    id:f
    required property var entry
    property var subjects:[""].concat(win.lib.subjects.map(s=>s.id))
    property var roots:[{id:"",title:"Без проекта"}].concat(win.db.projects.filter(t=>t.id!==entry.id))
    property var kinds:["task","event","online"]
    property var states:["plan","done","skip","failed","moved"]
    property bool main:entry.main
    property bool more:!!entry.id || !!entry.expanded
    property string draftKey:"task-title"+entry.day+(entry.anchor?"-mark-"+entry.anchor.ticket+"-"+entry.anchor.offset:"")+(entry.copy?"-copy":"")
    property bool failed:entry.status==="failed"
    property var estimate:cx.query("estimate",{main:main,kind:kinds[kind.currentIndex]||"task",at:at.text,place:place.text})
    property var preview:cx.query("forecast",{day:day.text,id:entry.id,main:main,kind:kinds[kind.currentIndex]||"task",
        at:at.text,travel:travel.text,length:len.text,place:place.text,
        status:day.text!==entry.day?"plan":states[statePick.currentIndex]||"plan"})
    property string warning:preview?.conflict||(preview?.level===4?"Превышен лимит дня · "+preview.reason:"")
    function values(){
        const obj=Object.assign({},entry,{title:title.text,kind:kinds[kind.currentIndex],subject:subjects[subject.currentIndex],
            main:main,day:day.text,at:at.text,length:len.text,due:due.text,place:place.text,travel:travel.text,
            status:states[statePick.currentIndex],repeat:cycle.text,group:group.text,note:note.text,block:["","am","pm"][part.currentIndex],
            parent:project.currentIndex===0 && !roots.some(t=>t.id===entry.parent)?entry.parent:roots[project.currentIndex]?.id||"",failed:failed})
        obj.expanded=more
        obj.resumeForm=true
        return obj
    }
    function save(){
        const obj=values()
        if(cx.act("task",obj)){if(obj.newBookmark)win.bookmarkVersion++;if(!entry.id)cx.write(draftKey,"");win.closeForm()}
    }
    Component.onCompleted:if(entry.moveFocus){day.forceActiveFocus();day.selectAll()}
    spacing:11
    Row {
        visible:!!f.entry.anchor;spacing:12
        Btn {height:32;size:15;label:"К фрагменту  ↗";tint:win.cool;selected:true;onClicked:win.returnTo(f.entry.anchor)}
        T {height:32;width:565;font.pixelSize:16;color:win.dim;text:f.entry.anchor?.quote||""}
    }
    Field {id:title;objectName:"taskTitle";width:754;placeholderText:"Название задачи";text:f.entry.title;Component.onCompleted:{if(!f.entry.id && !f.entry.copy && !f.entry.resumeForm)text=cx.query("read",{id:f.draftKey})??f.entry.title;forceActiveFocus()}
        onTextEdited:if(!f.entry.id)cx.write(f.draftKey,text);onAccepted:f.save()}
    Row {spacing:12
        Pick {id:kind;objectName:"taskKind";automatic:!f.entry.id && f.entry.kind!=="task";width:225;model:["Задача","Выезд","Онлайн"];currentIndex:f.kinds.indexOf(f.entry.kind)}
        Pick {id:subject;objectName:"taskSubject";automatic:!f.entry.id && !!f.entry.subject;width:263;model:["Без предмета"].concat(win.lib.subjects.map(s=>s.short));currentIndex:Math.max(0,f.subjects.indexOf(f.entry.subject))}
        Btn {formField:"button";width:242;selected:f.main;label:f.main?"Основная":"Дополнительная";onClicked:f.main=!f.main}
    }
    Row {spacing:12
        Column {spacing:4;Tag {text:"День работы"}Field {id:day;objectName:"taskDay";automatic:!f.entry.id;width:202;text:f.entry.day;onTextChanged:if(due && due.automatic && !due.modifiedByUser)due.text=text;placeholderText:"ГГГГ-ММ-ДД"}}
        Column {spacing:4;Tag {text:"Начало"}Field {id:at;objectName:"taskAt";automatic:!f.entry.id && !!f.entry.at;width:130;text:f.entry.at;placeholderText:"ЧЧ:ММ"}}
        Column {spacing:4;Tag {text:"Минуты"}Field {id:len;objectName:"taskLen";width:147;text:f.entry.length||"";automatic:!text || (!f.entry.id && !!f.entry.length);placeholderText:"≈ "+f.estimate.length;onTextEdited:modifiedByUser=!!text}}
        Column {spacing:4;Tag {text:"Крайний срок"}Field {id:due;objectName:"taskDue";automatic:!f.entry.id && !!f.entry.due;width:239;text:f.entry.due;placeholderText:"ГГГГ-ММ-ДД"}}
    }
    Row {visible:f.more||kind.currentIndex!==0;spacing:12
        Field {id:place;objectName:"taskPlace";width:475;text:f.entry.place;placeholderText:kind.currentIndex===2?"Ссылка на встречу":"Место"}
        Field {id:travel;objectName:"taskTravel";width:267;enabled:kind.currentIndex===1;text:String(f.entry.travel);automatic:!text;placeholderText:enabled?"Дорога · "+f.estimate.travel+" мин":"";onTextEdited:modifiedByUser=!!text}
    }
    Row {visible:f.more;spacing:12
        Pick {id:statePick;width:225;model:["Запланировано","Выполнено","Неактуально","Не выполнено","Перенесено"].slice(0,f.entry.status==="moved"?5:4);currentIndex:f.states.indexOf(f.entry.status)}
        Field {id:group;width:222;placeholderText:"Группа";text:f.entry.group}
        Field {id:cycle;width:283;placeholderText:"Повтор";text:f.entry.repeat}
    }
    T {visible:f.more;font.pixelSize:15;color:win.dim;text:"Повтор каждые N дней — число, ежемесячно — month, цикл два через два — c1100."}
    Pick {id:project;visible:f.more;width:754;model:f.roots.map(t=>t.title);currentIndex:Math.max(0,f.roots.findIndex(t=>t.id===f.entry.parent))}
    Row {visible:f.more||!!f.entry.anchor;spacing:12
        Field {id:note;width:531;placeholderText:"Примечание";text:f.entry.note}
        Pick {id:part;automatic:!!f.entry.anchor&&!f.entry.id;width:211;model:["Без блока","Утро","Вечер"];currentIndex:Math.max(0,["","am","pm"].indexOf(f.entry.block));enabled:!at.text}
    }
    Loader {width:754;active:!!f.preview;sourceComponent:Component{LoadMeter {value:f.preview||win.db.current.forecast}}}
    T {visible:text!=="";color:win.gold;text:f.warning;width:754}
    Row {
        spacing:12
        Btn {formField:"button";filled:true;label:day.text!==f.entry.day&&f.entry.id?"Перенести":"Сохранить";onClicked:f.save()}
        Btn {formField:"button";visible:!f.entry.id;label:f.more?"Свернуть":"Уточнить";onClicked:f.more=!f.more}
        Btn {formField:"button";label:"На день позже";onClicked:{
            const next=cx.query("nextDay",{day:day.text})
            if(next){day.text=next;day.modifiedByUser=true}
            else win.toast("Проверь дату работы")
        }}
        Btn {formField:"button";label:"Отметить неудачу";visible:!!f.entry.id&&day.text!==f.entry.day;selected:f.failed;onClicked:f.failed=!f.failed}
    }
}
