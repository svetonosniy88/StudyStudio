import QtQuick
import QtQuick.Controls.Basic

Plate {
    id:gym
    property string removing:""
    Timer {id:cancelRemoval;interval:4500;onTriggered:gym.removing=""}
    property var fields:[["Вес, кг","Повторения"],["Дистанция, км","Минуты"],["Значение","Единица"]]
    function format(s){
        if(s.style==="cardio")return (s.distance||"—")+" км    "+(s.minutes||"—")+" мин"
        if(s.style==="custom")return (s.value||"")+" "+(s.unit||"")
        return (s.weight||"Свой вес")+(s.weight?" кг":"")+"    ×    "+(s.reps||"—")
    }
    function add(){
        let obj={training:training.text,name:exercise.text,style:["strength","cardio","custom"][kind.currentIndex],note:note.text}
        obj[["weight","distance","value"][kind.currentIndex]]=amount.text
        obj[["reps","minutes","unit"][kind.currentIndex]]=reps.text
        if(cx.act("set",obj)){note.text="";reps.forceActiveFocus();reps.selectAll()}
    }
    frame:true
    Heading {x:32;y:28;text:"Тренировка    "+win.date(win.db.selected)}
    Column {x:31;y:102;spacing:16
        Field {id:training;automatic:true;width:435;text:win.db.sets[win.db.sets.length-1]?.training||"Тренировка";placeholderText:"Название"}
        Pick {id:kind;width:435;model:["Силовая","Кардио","Произвольная"]}
        Field {id:exercise;objectName:"exercise";width:435;placeholderText:"Упражнение"}
        Row {spacing:15
            Field {id:amount;objectName:"weight";width:210;placeholderText:gym.fields[kind.currentIndex][0]}
            Field {id:reps;objectName:"reps";width:210;placeholderText:gym.fields[kind.currentIndex][1];onAccepted:gym.add()}
        }
        Field {id:note;width:435;placeholderText:"Примечание"}
        Btn {width:435;filled:true;label:"Добавить подход";onClicked:gym.add()}
    }
    Rectangle {x:501;y:35;height:606;width:1;color:win.line}
    Heading {x:541;y:28;text:"Подходы     "+win.db.sets.length;color:win.cool}
    ListView {x:541;y:89;width:824;height:550;clip:true;model:win.db.sets;spacing:8
        delegate:Plate {required property var modelData;width:815;height:83;cut:10
            T {x:18;y:11;width:450;text:parent.modelData.name}
            Tag {x:18;y:48;width:691;text:[parent.modelData.training,parent.modelData.note].filter(Boolean).join("   ·   ")}
            T {x:479;y:11;width:222;text:gym.format(parent.modelData);color:win.cool}
            Btn {property bool confirm:gym.removing===parent.modelData.id
                objectName:"removeSet";anchors.right:parent.right;anchors.rightMargin:23;y:18;width:confirm?112:50
                icon:confirm?"":"\ue74d";label:confirm?"Удалить?":"";tint:win.red;selected:confirm
                Accessible.name:"Удалить подход"
                onClicked:{
                    if(confirm){
                        const key=gym.removing
                        gym.removing=""
                        cancelRemoval.stop()
                        cx.act("deleteSet",{id:key})
                    }
                    else {gym.removing=parent.modelData.id;cancelRemoval.restart()}
                }}
        }
        T {visible:!parent.count;text:"Подходов пока нет";color:win.dim}
    }
}
