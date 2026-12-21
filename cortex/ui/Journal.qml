import QtQuick
import QtQuick.Controls.Basic

Item {
    id:journal
    property var record:win.db.current
    function layout(items){
        let end=0,group=[],all=[]
        for(const t of items.filter(t=>t.at&&t.status==="plan")){
            let start=Number(t.at.slice(0,2))*60+Number(t.at.slice(-2))
            if(start>=end){group=[];end=0}
            let tile={entry:t,indexInGroup:group.length}
            group.push(tile)
            end=Math.max(end,start+Math.max(41,t.length||45))
            for(const x of group)x.lanes=group.length
            all.push(tile)
        }
        return all
    }
    function step(n){cx.act("select",{day:win.shift(win.db.selected,n)})}
    Row {spacing:8
        Repeater {model:["Лента","По часам","День","Неделя","Тренировка","Ход дня"]
            Btn {required property string modelData;label:modelData;selected:win.journalTab===label;onClicked:win.journalTab=label}}
    }
    Row {anchors.right:parent.right;spacing:9
        Btn {width:50;label:"‹";onClicked:journal.step(-1)}
        Field {id:dateValue;width:167;text:win.db.selected;onAccepted:cx.act("select",{day:text})}
        Btn {width:50;label:"›";onClicked:journal.step(1)}
        Btn {label:"Сегодня";onClicked:cx.act("select",{day:win.db.today})}
        Btn {label:"Добавить";icon:"\ue710";filled:true;onClicked:win.edit()}
    }
    Loader {
        y:67;width:1406;height:677
        sourceComponent:({"Лента":ribbon,"По часам":hours,"День":day,"Неделя":week,"Тренировка":workout,"Ход дня":projection})[win.journalTab]
    }
    Component {
        id:ribbon
        Item {
            Row {
                spacing:11
                Repeater {
                    model:win.db.cards
                    Plate {
                        id:card
                        required property var modelData
                        required property int index
                        property bool today:modelData.day===win.db.today
                        property bool past:modelData.day<win.db.today
                        property color tone:today?win.hot:past?win.dim:win.cool
                        width:191;height:593;cut:14;frame:today||index===2
                        borderColor:h.containsMouse||frame?tone:win.line;mark:tone
                        fillColor:today?"#241f1c":past?"#18191a":"#191e1e"
                        Tag {x:18;y:20;text:card.modelData.weekday;color:card.tone;font.pixelSize:18}
                        Tag {x:66;y:23;text:card.today?"СЕГОДНЯ":"";color:win.hot;font.pixelSize:13}
                        Heading {x:15;y:42;text:card.modelData.title;font.pixelSize:23;width:163}
                        LoadMeter {x:16;y:79;width:159;value:card.modelData.forecast;compact:true}
                        Click {id:h;onClicked:win.day(card.modelData.day)}
                        Column {x:15;y:130;spacing:15
                            Repeater {
                                model:card.modelData.highlights
                                Item {
                                    required property var modelData
                                    width:163;height:63
                                    Rectangle {width:3;height:53;color:parent.modelData.status==="failed"?win.red:parent.modelData.main?card.tone:win.line}
                                    T {x:11;y:-4;width:150;font.pixelSize:15;maximumLineCount:2;wrapMode:Text.Wrap;text:parent.modelData.title;opacity:parent.modelData.status==="plan"?1:.57}
                                    Tag {x:11;y:37;font.pixelSize:13;font.letterSpacing:0;color:card.tone;text:parent.modelData.status==="plan"?parent.modelData.at||win.sub(parent.modelData.subject)||({am:"Утро",pm:"Вечер"})[parent.modelData.block]||"":({done:"Готово",moved:"Перенесено",skip:"Неактуально",failed:"Не выполнено"})[parent.modelData.status]}
                                }
                            }
                        }
                        Tag {x:16;y:518;text:card.modelData.items.length>5?"Ещё "+(card.modelData.items.length-5):"";color:card.tone}
                        Tag {x:16;y:551;font.letterSpacing:0;text:card.past||card.today?Math.floor(card.modelData.ws)+" WS":"Основных  "+card.modelData.forecast.main;color:card.tone}
                        Btn {x:131;y:538;width:43;height:37;label:"+";onClicked:win.edit(Object.assign(cx.query("blank",{}),{day:card.modelData.day}))}
                    }
                }
            }
            WheelHandler {onWheel:event=>journal.step(event.angleDelta.y>0?-1:1)}
            Row {y:620;spacing:12
                Btn {label:"На 7 дней назад";onClicked:journal.step(-7)}
                Btn {label:"На 7 дней вперёд";onClicked:journal.step(7)}
                Btn {label:"Найти задачу";onClicked:win.form("Найти задачу")}
            }
            Tag {anchors.right:parent.right;y:633;text:"≈  Есть оценка времени     ·     Колесо мыши   Сдвиг на день"}
        }
    }
    Component {
        id:hours
        Plate {
            frame:true
            Row {x:77;y:12
                Repeater {model:win.db.cards
                    Item {required property var modelData;width:187;height:86
                        Btn {width:187;selected:parent.modelData.day===win.db.selected
                            label:parent.modelData.weekday+"  "+win.date(parent.modelData.day);onClicked:win.day(parent.modelData.day)}
                        LoadMeter {x:10;y:48;width:167;compact:true;value:parent.modelData.forecast}
                    }}}
            Flickable {x:12;y:105;width:1380;height:552;contentHeight:24*72;contentY:8*72;clip:true;boundsBehavior:Flickable.StopAtBounds
                ScrollBar.vertical:ScrollBar{}
                Repeater {model:24
                    Item {required property int index;y:index*72;width:1380;height:72
                        Tag {y:6;text:String(parent.index).padStart(2,"0")+":00"}
                        Rectangle {height:1;width:parent.width;color:win.line}
                    }}
                Repeater {
                    model:win.db.cards
                    Item {
                        id:col
                        required property var modelData;required property int index
                        x:65+index*187;width:187;height:1728
                        Rectangle {width:1;height:parent.height;color:win.line}
                        Click {onClicked:m=>win.edit(Object.assign(cx.query("blank",{}),{day:col.modelData.day,at:String(Math.floor(m.y/72)).padStart(2,"0")+":00",length:60}))}
                        MouseArea {
                            anchors.fill:parent;acceptedButtons:Qt.RightButton;enabled:!!win.copiedTask
                            property string slot:""
                            id:pasteZone
                            onClicked:m=>{slot=String(Math.floor(m.y/72)).padStart(2,"0")+":00";paste.popup()}
                            Menu {
                                id:paste
                                MenuItem {text:"Вставить в "+pasteZone.slot;onTriggered:win.edit(Object.assign({},win.copiedTask,{day:col.modelData.day,at:pasteZone.slot}))}
                            }
                        }
                        Repeater {model:journal.layout(col.modelData.items)
                            Plate {required property var modelData
                                property var eventEntry:modelData.entry
                                x:4+modelData.indexInGroup*width;width:179/modelData.lanes;height:Math.max(46,(eventEntry.length||45)*1.2-3);cut:8
                                y:(Number(eventEntry.at.slice(0,2))*60+Number(eventEntry.at.slice(-2)))*1.2
                                fillColor:eventEntry.main?"#472a1f":"#1c3730";borderColor:eventEntry.main?win.hot:win.cool
                                Tag {x:10;y:4;text:parent.eventEntry.at;color:parent.borderColor;font.pixelSize:13}
                                T {x:10;y:19;width:parent.width-17;height:parent.height-22;wrapMode:Text.WordWrap;verticalAlignment:Text.AlignTop;font.pixelSize:15;text:parent.eventEntry.title}
                                TaskActions {entry:parent.eventEntry}
                                Click {onClicked:win.edit(parent.eventEntry)}
                            }
                        }
                    }
                }
            }
        }
    }
    Component {
        id:day
        Item {
            Plate {
                width:705;height:677;frame:true
                Heading {x:25;y:25;text:journal.record.title}
                Btn {objectName:"dayTemplates";x:270;y:21;width:258;size:16;label:win.db.applied?"Шаблоны  ✓":"Шаблон  ·  "+journal.record.forecast.suggested;onClicked:win.form("Шаблоны")}
                Btn {x:550;y:21;label:"Работа";icon:"\ue710";onClicked:win.form("Работа")}
                LoadMeter {x:27;y:78;width:650;details:true;value:journal.record.forecast
                    Click {onClicked:win.form("Нагрузка дня")}}
                ListView {x:26;y:151;width:650;height:389;clip:true;model:journal.record.items
                    id:dayList
                    property var sweepControl:journalSweep
                    property string lastDay:win.db.selected
                    property real offset:0
                    onMovementEnded:offset=contentY
                    onModelChanged:{
                        if(lastDay!==win.db.selected){lastDay=win.db.selected;offset=0}
                        Qt.callLater(function(){
                            if(dayList)dayList.contentY=Math.min(dayList.offset,Math.max(0,dayList.contentHeight-dayList.height))
                        })
                    }
                    ScrollBar.vertical:ScrollBar{}
                    delegate:TaskRow {required property var modelData;width:641;height:48;entry:modelData}
                    T {visible:!parent.count;text:"На этот день задач нет";color:win.dim}}
                Sweep {id:journalSweep;objectName:"journalSweep";view:dayList;x:dayList.x;y:dayList.y;width:38;height:dayList.height}
                Rectangle {x:28;y:553;width:637;height:1;color:win.line}
                Tag {x:28;y:581;color:win.dim;text:"ОТРАБОТАНО"}
                T {x:28;y:603;width:260;text:win.elapsed(journal.record.seconds);font.pixelSize:31;font.bold:true}
                Gauge {x:552;y:568;width:94;height:94;base:journal.record.ws;score:journal.record.ws}
            }
            Plate {
                x:725;width:681;height:677;frame:true;mark:win.cool
                Heading {x:25;y:25;text:"Запись дня"}
                Tag {anchors.right:parent.right;anchors.rightMargin:26;y:35
                    color:cx.saving==="error"?win.red:cx.saving==="pending"||metrics.invalid?win.gold:win.cool
                    text:cx.saving==="error"?"Не сохранено":cx.saving==="pending"?"Сохраняю…":metrics.invalid?"Есть черновик":"Сохранено"}
                Memo {x:25;y:85;width:631;height:400;key:"day"+win.db.selected;fallback:win.db.diary.text||"";hint:"События, наблюдения, выводы"}
                Row {id:metrics;x:25;y:512;spacing:12
                    property string day:win.db.selected
                    property var record:cx.query("metrics",{day:day})
                    property bool invalid:!bed.valid||!wake.valid||!sleep.valid||!progress.valid
                    function save(){cx.metrics(day,{bedtime:bed.text,wake:wake.text,sleep:sleep.text,progress:progress.text})}
                    component Metric:Field {
                        property bool time:false
                        width:137;placeholderText:time?"ЧЧ:ММ":"1–5"
                        property bool valid:time?/^(([01]\d|2[0-3]):[0-5]\d)?$/.test(text):/^(?:[1-4](?:[.,][0-9]+)?|5(?:[.,]0+)?)?$/.test(text)
                        maximumLength:time?5:12
                        color:valid?win.ink:win.gold
                        onTextEdited:metrics.save()
                        onAccepted:nextItemInFocusChain().forceActiveFocus()
                    }
                    Column {spacing:7;Tag {text:"Отбой"}Metric {id:bed;objectName:"bedtime";time:true;text:metrics.record.bedtime||""}}
                    Column {spacing:7;Tag {text:"Подъём"}Metric {id:wake;objectName:"wake";time:true;text:metrics.record.wake||""}}
                    Column {spacing:7;Tag {text:"Сон"}Metric {id:sleep;objectName:"sleep";text:metrics.record.sleep||""}}
                    Column {spacing:7;Tag {text:"Продуктивность"}Metric {id:progress;objectName:"progress";width:184;text:metrics.record.progress||""}}
                }
                T {visible:metrics.invalid;x:25;y:607;width:630;font.pixelSize:16;color:win.gold
                    text:!bed.valid||!wake.valid?"Проверь время · ЧЧ:ММ":"Оценка вне шкалы 1–5"}
            }
        }
    }
    Component {
        id:week
        Plate {
            frame:true
            Heading {x:32;y:28;text:"Неделя   "+win.date(win.db.week)+" − "+win.date(win.shift(win.db.week,6))}
            Memo {x:31;y:90;width:905;height:552;key:"week"+win.db.week;fallback:win.db.weekly.text||"";hint:"Итоги недели и планы"}
            Column {x:976;y:90;spacing:13
                Repeater {model:7;Btn {required property int index;width:387;height:65;label:["Пн","Вт","Ср","Чт","Пт","Сб","Вс"][index]+"     "+win.date(win.shift(win.db.week,index));selected:win.shift(win.db.week,index)===win.db.today;onClicked:win.day(win.shift(win.db.week,index))}}
            }
        }
    }
    Component {id:projection;DayPreview {}}
    Component {id:workout;Workout{}}
}
