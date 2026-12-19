import QtQuick
import QtQuick.Controls.Basic

Item {
    id:stats
    property var report:win.db.stats
    property var titles:({study:"Строгий",work:"Свободный",manual:"Ручная запись",walk:"Прогулка",exercise:"Разминка",meditation:"Медитация",music:"Музыка"})
    property real maximum:Math.max(win.db.settings.goal,...Object.values(report.days).map(day=>day.ws))
    function elapsed(seconds){let minutes=Math.floor(seconds/60);return Math.floor(minutes/60)+" ч "+minutes%60+" мин"}
    Row {spacing:10
        Repeater {model:[1,7,30,90];Btn {required property int modelData;label:modelData===1?"Сегодня":modelData+" дней";selected:win.db.period===modelData;onClicked:cx.act("period",{days:modelData})}}
    }
    Row {anchors.right:parent.right;spacing:10
        Btn {label:"Отменить правку";enabled:win.db.undo;onClicked:cx.act("undo",{})}
        Btn {filled:true;label:"Добавить работу";onClicked:win.form("Работа",{day:win.db.today})}
    }
    Plate {
        y:67;width:804;height:370;frame:true
        Heading {x:25;y:21;text:"WorkScore"}
        Heading {x:234;y:19;text:Math.round(stats.report.ws);color:win.cool;font.pixelSize:33}
        Tag {x:502;y:29;width:270;horizontalAlignment:Text.AlignRight;text:stats.elapsed(stats.report.seconds);font.pixelSize:18}
        Rectangle {x:33;y:303-199*win.db.settings.goal/stats.maximum;width:731;height:1;color:"#80593a"}
        Tag {x:360;y:31;text:"Цель   "+win.db.settings.goal;color:win.gold}
        Row {
            x:30;y:102
            Repeater {model:win.db.period
                Item {
                    required property int index
                    property string day:win.shift(win.db.today,index-win.db.period+1)
                    property real ws:stats.report.days[day]?.ws||0
                    width:740/win.db.period;height:250
                    Rectangle {width:Math.min(58,parent.width*.67);height:Math.max(2,199*parent.ws/stats.maximum)
                        anchors.horizontalCenter:parent.horizontalCenter;y:201-height;color:parent.ws>=win.db.settings.goal?win.cool:win.hot;opacity:h.containsMouse?1:.82}
                    Tag {visible:win.db.period<=7;anchors.horizontalCenter:parent.horizontalCenter;y:171-199*parent.ws/stats.maximum;text:Math.floor(parent.ws)}
                    Tag {visible:win.db.period<=7||parent.index%Math.ceil(win.db.period/8)===0;anchors.horizontalCenter:parent.horizontalCenter;y:213;text:win.date(parent.day);font.letterSpacing:0}
                    Click {id:h;onClicked:win.day(parent.day)}
                    ToolTip.visible:h.containsMouse;ToolTip.text:day+"    "+Math.floor(ws)+" WS"
                }}
        }
    }
    Plate {
        y:456;width:804;height:288;frame:true;mark:win.cool
        Heading {x:26;y:22;text:"По предметам";font.pixelSize:23}
        Heading {x:420;y:22;text:"По режимам";font.pixelSize:23}
        Repeater {model:[stats.report.bySubject,stats.report.modes]
            ListView {required property int index;required property var modelData
                id:category
                x:26+index*394;y:70;width:356;height:190;clip:true;model:Object.keys(modelData)
                delegate:Item {required property string modelData;width:356;height:37
                    T {width:175;text:category.index?stats.titles[parent.modelData]||parent.modelData:win.sub(parent.modelData)||"Без предмета";font.pixelSize:16}
                    Tag {x:181;y:3;text:stats.elapsed(category.modelData[parent.modelData]);color:win.cool}
                }
            }}
    }
    Plate {
        x:825;y:67;width:581;height:677;frame:true;mark:win.cool
        Heading {x:24;y:21;text:"История"}
        Pick {id:filter;x:310;y:20;width:245;model:["Все записи"].concat(Object.values(stats.titles))}
        ListView {x:27;y:88;width:531;height:553;clip:true
            model:stats.report.logs.filter(t=>!filter.currentIndex||stats.titles[t.kind]===filter.currentText)
            delegate:Rectangle {
                required property var modelData
                width:528;height:91;color:hover.containsMouse?"#252726":"transparent"
                T {x:4;y:11;width:363;text:win.date(parent.modelData.day)+"    "+(stats.titles[parent.modelData.kind]||parent.modelData.kind);font.pixelSize:18}
                Tag {x:363;y:13;width:147;text:win.mm(parent.modelData.seconds);horizontalAlignment:Text.AlignRight;color:win.cool}
                T {x:4;y:47;width:358;text:parent.modelData.note||parent.modelData.label||Object.keys(parent.modelData.parts||{}).map(s=>win.sub(s)).join(", ");color:win.dim;font.pixelSize:15}
                Tag {x:357;y:49;width:150;horizontalAlignment:Text.AlignRight;text:parent.modelData.score?Math.round(parent.modelData.score)+" WS":"";color:win.gold}
                Rectangle {y:90;width:parent.width;height:1;color:win.line}
                Click {id:hover;enabled:["study","work","manual"].includes(parent.modelData.kind);onClicked:win.form("Работа",parent.modelData)}
            }
            T {visible:!parent.count;text:"За этот период записей нет";color:win.dim}
        }
    }
}
