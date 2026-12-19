import QtQuick
import QtQuick.Controls.Basic

Plate {
    id:dlg
    property var args:win.params
    property string name:win.dialog
    width:820;height:body.height+109;frame:true;borderColor:win.hot
    MouseArea {anchors.fill:parent;onWheel:wheel=>wheel.accepted=true}
    Heading {x:33;y:22;text:dlg.name}
    Stripes {x:644;y:37;height:11}
    Btn {x:744;y:18;width:46;height:42;icon:"\ue8bb";onClicked:win.closeForm()}
    function save(action, a){if(cx.act(action,a))win.closeForm()}
    Loader {
        id:body
        x:33;y:78;width:754
        sourceComponent:({"Задача":task,"Команды":commands,"Коррекция":correct,"Завершить занятие":finish,
            "Со вчера":list,"Сроки":list,"Из журнала":list,"Найти задачу":list,"Шаблоны":template,
            "Работа":log,"Связанные материалы":links})[dlg.name]||null
    }
    Component {
        id:finish
        Column {
            spacing:18
            T {text:win.mm(win.c.seconds)+"   ·   "+(win.c.strict?"Строгий":"Свободный")+(dlg.args.switch?"   →   "+(dlg.args.strict?"Строгий":"Свободный"):"");color:win.cool}
            T {text:"Плотность занятия от 1 до 5"}
            Row {
                spacing:12
                Field {id:density;width:133;text:"3";Component.onCompleted:{forceActiveFocus();selectAll()}
                    onAccepted:finishButton.clicked()}
                Repeater {model:5;Btn {required property int index;width:82;label:String(index+1);selected:label===density.text;onClicked:density.text=label}}
            }
            Field {id:summary;width:754;placeholderText:"Что сделано за занятие";onAccepted:finishButton.clicked()}
            Btn {id:finishButton;filled:true;label:dlg.args.switch?"Завершить и запустить другой режим":"Завершить занятие"
                onClicked:if(cx.act("finish",{density:density.text,note:summary.text,strict:dlg.args.strict??win.c.strict,switch:!!dlg.args.switch})){
                    win.go(0)
                }}
        }
    }
    Component {
        id:correct
        Column {spacing:20
            T {text:"Сколько времени фактически отработано? Минуты или ММ:СС"}
            Row {spacing:16
                Field {id:elapsed;width:250;Component.onCompleted:{text=win.mm(win.c.seconds);forceActiveFocus();selectAll()}
                    onAccepted:apply.clicked()}
                Btn {id:apply;filled:true;label:"Применить";onClicked:dlg.save("correct",{value:elapsed.text})}
            }
            T {text:"Время по дисциплинам изменится пропорционально.";color:win.dim;font.pixelSize:16}
        }
    }
    Component {
        id:commands
        Column {
            spacing:12
            Field {id:cmd;width:754;placeholderText:"Название раздела или команда";Component.onCompleted:forceActiveFocus()
                onAccepted:{if(text.startsWith("/"))dlg.save("command",{text:text});else if(results.count)win.go(win.pages.indexOf(results.model[0]))}}
            Row {spacing:9
                Repeater {model:["/task","/event","/online","/due"]
                    Btn {required property string modelData;label:modelData;onClicked:{cmd.text=label+" "+(win.page===2?win.db.selected:win.db.today)+" ";cmd.forceActiveFocus()}}
                }
            }
            Tag {text:"/event 2026-12-29 17:00 Контрольная по терверу";font.letterSpacing:0;color:win.cool}
            T {text:"Задача, выезд, онлайн-встреча или срок. Для события укажи время.";font.pixelSize:16;color:win.dim}
            ListView {id:results;width:754;height:Math.max(1,count*45);clip:true;model:win.pages.filter(p=>p.toLowerCase().includes(cmd.text.toLowerCase()))
                delegate:Btn {required property string modelData;width:754;height:41;label:modelData+"      Ctrl "+(win.pages.indexOf(modelData)+1);onClicked:win.go(win.pages.indexOf(modelData))}
            }
            Btn {label:"Найти задачу";onClicked:win.form("Найти задачу")}
        }
    }
    Component {
        id:task
        TaskEditor {entry:dlg.args}
    }
    Component {
        id:list
        Column {
            id:pick
            property var checked:[]
            property bool carry:dlg.name==="Со вчера"
            property bool search:dlg.name==="Найти задачу"
            spacing:12
            Field {id:filter;width:754;visible:pick.search;placeholderText:"Название, группа, предмет или дата"}
            ListView {
                width:754;height:452;clip:true
                model:pick.search?cx.query("search",{text:filter.text}):pick.carry?win.db.carry:dlg.name==="Сроки"?win.db.due:win.db.home.filter(t=>t.status==="plan"&&!win.c.tasks.includes(t.id))
                delegate:Item {
                    required property var modelData
                    width:754;height:57
                    Tag {x:8;height:55;color:win.hot;text:pick.carry?(pick.checked.includes(parent.modelData.id)?"[✓]":"[ ]"):win.date(dlg.name==="Сроки"?parent.modelData.due:parent.modelData.day)}
                    T {x:96;height:55;width:635;text:parent.modelData.title}
                    Rectangle {y:56;width:754;height:1;color:win.line}
                    Click {onClicked:{
                        let t=parent.modelData
                        if(pick.carry)pick.checked=pick.checked.includes(t.id)?pick.checked.filter(i=>i!==t.id):pick.checked.concat([t.id])
                        else if(dlg.name==="Из журнала")dlg.save("attach",{id:t.id})
                        else win.edit(t)
                    }}
                }
                T {visible:parent.count===0;text:"Нет подходящих задач";color:win.dim}
            }
            Row {spacing:12;visible:pick.carry
                Btn {filled:true;label:"Перенести выбранные";onClicked:dlg.save("carry",{ids:pick.checked})}
                Btn {label:"Скрыть до завтра";onClicked:dlg.save("carry",{ids:[]})}
            }
        }
    }
    Component {
        id:template
        Column {spacing:14
            Field {id:templateName;width:754;placeholderText:"Название нового шаблона"}
            Btn {label:"Сохранить задачи выбранного дня";onClicked:dlg.save("template",{name:templateName.text,save:true})}
            ListView {width:754;height:240;clip:true;model:Object.keys(win.db.templates)
                delegate:Btn {required property string modelData;label:"Применить · "+modelData;onClicked:dlg.save("template",{name:modelData,save:false})}}
        }
    }
    Component {
        id:log
        Column {spacing:14
            Tag {text:"ДАТА                      МИНУТЫ             ПЛОТНОСТЬ"}
            Row {spacing:14
                Field {id:dateValue;width:236;text:dlg.args.day||win.db.selected}
                Field {id:amount;width:172;text:dlg.args.seconds?win.mm(dlg.args.seconds):"";placeholderText:"50"}
                Field {id:factor;width:152;text:String(dlg.args.density||3)}
            }
            Field {id:logNote;width:754;text:dlg.args.note||"";placeholderText:"Описание"}
            Pick {id:topic;width:284;visible:!dlg.args.id;model:["Без предмета"].concat(win.lib.subjects.map(s=>s.short))}
            Btn {filled:true;label:"Сохранить";onClicked:dlg.save("log",{id:dlg.args.id||"",day:dateValue.text,minutes:amount.text,density:factor.text,note:logNote.text,subject:win.lib.subjects[topic.currentIndex-1]?.id||""})}
        }
    }
    Component {
        id:links
        ListView {height:400;clip:true;model:win.lib.items.filter(i=>dlg.args.ids.includes(i.id))
            delegate:Item {required property var modelData;height:60;width:754
                T {width:740;height:60;text:parent.modelData.number+"     "+parent.modelData.title}
                Click {onClicked:win.openTicket(parent.modelData.id)}
            }}
    }
}
