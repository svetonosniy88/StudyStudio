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
    property bool more:!!entry.id
    property string draftKey:"task-title"+entry.day
    property bool failed:entry.status==="failed"
    property string warning:{
        let items=win.db.cards.find(c=>c.day===day.text)?.items||[]
        let open=items.filter(t=>t.id!==entry.id&&t.status==="plan")
        if(at.text){
            const time=t=>parseInt(t.slice(0,2))*60+parseInt(t.slice(-2))
            let x=time(at.text),y=x+Number(len.text||1)
            let other=open.find(t=>t.at&&time(t.at)<y&&time(t.at)+(t.length||1)>x)
            if(other)return "Пересечение · "+other.title
            const transit=(j,p)=>Number(j===""?(win.db.settings.places[p]??win.db.settings.travel):j)
            const away=kind.currentIndex===1?transit(travel.text,place.text):0
            let near=open.find(t=>t.at&&t.place!==place.text&&time(t.at)+(t.length||1)>x-away&&
                time(t.at)-(t.kind==="event"?transit(t.travel,t.place):0)<y)
            if(near)return "Может не хватить времени на дорогу · "+near.title
        }
        let load=open.reduce((total,t)=>total+t.length,0)+Number(len.text)
        return load>480?"На день запланировано больше восьми часов":""
    }
    function save(){
        const obj=Object.assign({},entry,{title:title.text,kind:kinds[kind.currentIndex],subject:subjects[subject.currentIndex],
            main:main,day:day.text,at:at.text,length:len.text,due:due.text,place:place.text,travel:travel.text,
            status:states[statePick.currentIndex],repeat:cycle.text,group:group.text,note:note.text,
            parent:project.currentIndex===0 && !roots.some(t=>t.id===entry.parent)?entry.parent:roots[project.currentIndex]?.id||"",failed:failed})
        if(cx.act("task",obj)){if(!entry.id)cx.write(draftKey,"");win.closeForm()}
    }
    spacing:11
    Field {id:title;width:754;placeholderText:"Название задачи";text:f.entry.title;Component.onCompleted:{if(!f.entry.id)text=cx.query("read",{id:f.draftKey})||"";forceActiveFocus()}
        onTextEdited:if(!f.entry.id)cx.write(f.draftKey,text);onAccepted:f.save()}
    Row {spacing:12
        Pick {id:kind;width:225;model:["Задача","Выезд","Онлайн"];currentIndex:f.kinds.indexOf(f.entry.kind)}
        Pick {id:subject;width:263;model:["Без предмета"].concat(win.lib.subjects.map(s=>s.short));currentIndex:Math.max(0,f.subjects.indexOf(f.entry.subject))}
        Btn {width:242;selected:f.main;label:f.main?"Основная":"Дополнительная";onClicked:f.main=!f.main}
    }
    Row {spacing:12
        Column {spacing:4;Tag {text:"День работы"}Field {id:day;width:202;text:f.entry.day;placeholderText:"ГГГГ-ММ-ДД"}}
        Column {spacing:4;Tag {text:"Начало"}Field {id:at;width:130;text:f.entry.at;placeholderText:"ЧЧ:ММ"}}
        Column {spacing:4;Tag {text:"Минуты"}Field {id:len;width:147;text:f.entry.length||"";placeholderText:"Длина"}}
        Column {spacing:4;Tag {text:"Крайний срок"}Field {id:due;width:239;text:f.entry.due;placeholderText:"ГГГГ-ММ-ДД"}}
    }
    Row {visible:f.more||kind.currentIndex!==0;spacing:12
        Field {id:place;width:475;text:f.entry.place;placeholderText:kind.currentIndex===2?"Ссылка на встречу":"Место"}
        Field {id:travel;width:267;enabled:kind.currentIndex===1;text:String(f.entry.travel);placeholderText:"Дорога · "+(win.db.settings.places[place.text]??win.db.settings.travel)+" мин"}
    }
    Row {visible:f.more;spacing:12
        Pick {id:statePick;width:225;model:["Запланировано","Выполнено","Неактуально","Не выполнено","Перенесено"].slice(0,f.entry.status==="moved"?5:4);currentIndex:f.states.indexOf(f.entry.status)}
        Field {id:group;width:222;placeholderText:"Группа";text:f.entry.group}
        Field {id:cycle;width:283;placeholderText:"Повтор";text:f.entry.repeat}
    }
    T {visible:f.more;font.pixelSize:15;color:win.dim;text:"Повтор каждые N дней — число, ежемесячно — month, цикл два через два — c1100."}
    Pick {id:project;visible:f.more;width:754;model:f.roots.map(t=>t.title);currentIndex:Math.max(0,f.roots.findIndex(t=>t.id===f.entry.parent))}
    Field {id:note;visible:f.more;width:754;placeholderText:"Примечание";text:f.entry.note}
    T {visible:text!=="";color:win.gold;text:f.warning;width:754}
    Row {
        spacing:12
        Btn {filled:true;label:day.text!==f.entry.day&&f.entry.id?"Перенести":"Сохранить";onClicked:f.save()}
        Btn {visible:!f.entry.id;label:f.more?"Свернуть":"Уточнить";onClicked:f.more=!f.more}
        Btn {label:"На день позже";onClicked:day.text=win.shift(f.entry.day,1)}
        Btn {label:"Отметить неудачу";visible:!!f.entry.id&&day.text!==f.entry.day;selected:f.failed;onClicked:f.failed=!f.failed}
    }
}
