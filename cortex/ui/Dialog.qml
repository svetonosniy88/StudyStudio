import QtQuick
import QtQuick.Controls.Basic

Plate {
    id:dlg
    property bool navigationScope:true
    property var args:win.params
    property string name:win.dialog
    width:820;height:body.height+109;frame:true;borderColor:win.hot
    MouseArea {anchors.fill:parent;onWheel:wheel=>wheel.accepted=true}
    Heading {x:33;y:22;text:dlg.name}
    Stripes {x:644;y:37;height:11}
    Btn {x:744;y:18;width:46;height:42;icon:"\ue8bb";onClicked:win.closeForm()}
    function taskState(){return body.item.values()}
    function save(action, a){if(cx.act(action,a))win.closeForm()}
    Loader {
        id:body
        x:33;y:78;width:754
        sourceComponent:({"Метка":bookmark,"Что успею до выхода":fit,"Удалить задачу":removeTask,"Задача":task,"Коррекция":correct,"Завершить занятие":finish,"Новая серия":replaceRound,
            "Со вчера":list,"Сроки":list,"Просроченные сроки":list,"Из журнала":list,"Найти задачу":list,"Шаблоны":template,
            "Нагрузка дня":loadDetails,"Редактирование":editMaterial,"Повторить перед чтением":links,"Работа":log,"Связанные материалы":links})[dlg.name]||null
    }
    Component {
        id:bookmark
        Column {
            spacing:17
            T {width:745;wrapMode:Text.Wrap;maximumLineCount:4;text:dlg.args.quote;color:win.cool}
            Memo {id:comment;objectName:"markNote";width:752;height:142;fallback:dlg.args.note||"";hint:"Заметка к фрагменту";Component.onCompleted:editor.forceActiveFocus()}
            Row {
                spacing:12
                Btn {label:"Сохранить";filled:true;onClicked:{
                    if(cx.act("bookmark",Object.assign({},dlg.args,{note:comment.text}))){win.bookmarkVersion++;win.closeForm()}
                }}
                Btn {label:"В план на вечер";tint:win.cool;selected:true;onClicked:win.planFragment(Object.assign({},dlg.args,{note:comment.text}),true)}
                Btn {label:"Убрать метку";visible:!!dlg.args.id;onClicked:{
                    if(cx.act("removeBookmark",dlg.args)){win.bookmarkVersion++;win.closeForm()}
                }}
            }
        }
    }
    Component {
        id:fit
        Column {
            id:choices
            spacing:16
            property var event:win.db.agenda.find(t=>t.id===dlg.args.eventId)
            property int minutes:Math.max(0,Math.floor(((event?.leave||0)-win.c.epoch)/60)-win.db.reserve)
            Tag {color:choices.minutes?win.cool:win.hot
                text:choices.event && choices.event.leave-win.c.epoch>win.db.reserve*60?
                    "Свободно "+choices.minutes+" мин     ·     Запас "+win.db.reserve+" мин":"Пора выходить"}
            ListView {
                objectName:"fitList";width:750;height:Math.max(60,Math.min(420,contentHeight));clip:true
                model:choices.event?cx.query("fitting",{available:choices.minutes}):[]
                ScrollBar.vertical:ScrollBar {}
                delegate:Rectangle {
                    required property var modelData
                    width:734;height:60;color:over.containsMouse?"#26332f":"transparent"
                    T {x:10;width:580;height:60;text:parent.modelData.title}
                    Tag {x:594;width:130;height:60;text:(parent.modelData.estimated?"≈ ":"")+parent.modelData.minutes+" мин";color:win.cool;horizontalAlignment:Text.AlignRight}
                    Click {id:over;onClicked:win.edit(parent.modelData)}
                }
                T {visible:parent.count===0;height:60;text:"Подходящих задач нет";color:win.dim}
            }
        }
    }
    Component {
        id:removeTask
        Column {
            spacing:18
            T {width:748;text:dlg.args.title;wrapMode:Text.Wrap}
            T {visible:!!dlg.args.repeat;color:win.gold;text:"Повторение и будущие неизменённые копии тоже будут удалены."}
            Row {
                spacing:14
                Btn {label:"Отмена";onClicked:win.closeForm()}
                Btn {label:"Удалить";filled:true;tint:win.red;onClicked:dlg.save("deleteTask",{id:dlg.args.id})}
            }
        }
    }
    Component {
        id:replaceRound
        Column {
            spacing:20
            T {width:744;wrapMode:Text.Wrap;text:"Осталось карточек в текущей серии — "+dlg.args.count+". Если начать новую, оценки сохранятся, а очередь и незаконченный ответ будут удалены."}
            Row {spacing:14
                Btn {label:"Продолжить текущую";filled:true;onClicked:win.resumeRound()}
                Btn {objectName:"replaceRound";label:"Начать новую";onClicked:if(cx.act("startRound",dlg.args.request))win.resumeRound()}
                Btn {label:"Отмена";onClicked:win.closeForm()}
            }
        }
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
            property int offset:0
            property string phrase:""
            property var matches:search?cx.query("search",{text:phrase,offset:offset,lookahead:true}):[]
            property bool overdue:dlg.name==="Просроченные сроки"
            property bool deadlines:dlg.name==="Сроки"||overdue
            spacing:12
            Field {id:filter;objectName:"taskQuery";width:754;visible:pick.search;placeholderText:"Название, группа, предмет или дата"
                Component.onCompleted:if(visible)forceActiveFocus()
                onTextEdited:delay.restart()
                onAccepted:{delay.stop();pick.offset=0;pick.phrase=text}}
            Timer {id:delay;interval:140;onTriggered:{pick.offset=0;pick.phrase=filter.text}}
            ListView {
                objectName:"taskMatches";width:754;height:452;clip:true;enabled:!delay.running
                onModelChanged:positionViewAtBeginning()
                ScrollBar.vertical:ScrollBar {}
                model:pick.search?pick.matches.slice(0,60):pick.carry?win.db.carry:pick.deadlines?(pick.overdue?win.db.overdue:win.db.due):win.db.home.filter(t=>t.status==="plan"&&!win.c.tasks.includes(t.id))
                delegate:Item {
                    required property var modelData
                    width:754;height:57
                    Tag {x:8;height:55;color:pick.overdue?win.red:win.hot;text:pick.carry?(pick.checked.includes(parent.modelData.id)?"[✓]":"[ ]"):win.date(pick.deadlines?parent.modelData.due:parent.modelData.day)}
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
            Row {spacing:12;visible:pick.search && (pick.offset>0||pick.matches.length>60);enabled:!delay.running
                Btn {label:"Назад";enabled:pick.offset>0;onClicked:pick.offset-=60}
                Tag {width:494;height:44;horizontalAlignment:Text.AlignHCenter;text:"Задачи  "+(pick.offset+1)+" – "+(pick.offset+Math.min(60,pick.matches.length))}
                Btn {objectName:"nextTasks";label:"Дальше";enabled:pick.matches.length>60;onClicked:pick.offset+=60}
            }
            Row {spacing:12;visible:pick.carry
                Btn {filled:true;label:"Перенести выбранные";onClicked:dlg.save("carry",{ids:pick.checked})}
                Btn {label:"Скрыть до завтра";onClicked:dlg.save("carry",{ids:[]})}
            }
        }
    }
    Component {
        id:template
        Templates {}
    }
    Component {
        id:loadDetails
        Column {
            spacing:14
            LoadMeter {width:754;value:win.db.current.forecast}
            T {
                width:754;color:win.gold;font.pixelSize:17
                text:win.db.current.forecast.count?(win.db.current.forecast.level===4?"Больше всего превышен лимит   ·   ":"Ближе всего к лимиту   ·   ")+win.db.current.forecast.reason:"План на этот день пуст"
            }
            ListView {
                width:754;height:Math.min(344,Math.max(1,count)*55);clip:true
                model:win.db.current.forecast.details
                ScrollBar.vertical:ScrollBar{}
                delegate:Item {
                    required property var modelData
                    width:736;height:55
                    Tag {width:31;height:55;color:parent.modelData.done?win.cool:win.hot
                        text:parent.modelData.done?"✓":parent.modelData.main?"★":""}
                    T {x:36;width:430;height:55;font.pixelSize:17;text:parent.modelData.title}
                    Tag {x:475;width:137;height:55;font.letterSpacing:0
                        text:parent.modelData.travel?"Дорога +"+win.span(parent.modelData.travel):""}
                    Tag {x:617;width:105;height:55;horizontalAlignment:Text.AlignRight;color:win.ink
                        text:(parent.modelData.estimated?"≈ ":"")+win.span(parent.modelData.length+parent.modelData.travel)}
                    Rectangle {y:54;width:parent.width;height:1;color:win.line}
                    Click {onClicked:win.edit(win.db.current.items.find(t=>t.id===parent.modelData.id))}
                }
            }
            T {width:754;wrapMode:Text.Wrap;color:win.dim;font.pixelSize:16
                text:"≈  Без длительности считаем "+win.db.settings.minutes+" мин на основную задачу, 15 мин на дополнительную и 45 мин на дело с точным началом. Дорога до места включена в итог. Нажми на строку, чтобы уточнить время."}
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
        id:editMaterial
        MaterialEditor {entry:dlg.args}
    }
    Component {
        id:links
        ListView {height:400;clip:true;model:win.lib.items.filter(i=>dlg.args.ids.includes(i.id))
            delegate:Item {required property var modelData;height:60;width:754
                T {width:740;height:60;text:win.sub(parent.modelData.sub)+"  ·  "+(parent.modelData.topic_id==="cx-review"?"Основы":parent.modelData.number)+"    "+parent.modelData.title}
                Click {onClicked:win.openTicket(parent.modelData.id)}
            }}
    }
}
