import QtQuick
import QtQuick.Controls.Basic

Item {
    id:stats
    property var report:win.db.stats
    property var titles:({study:"Строгий",work:"Свободный",manual:"Ручная запись",walk:"Прогулка",exercise:"Разминка",meditation:"Медитация",music:"Музыка"})
    function elapsed(seconds){return win.elapsed(seconds)}
    Row {spacing:10
        Repeater {model:[1,7,30,90];Btn {required property int modelData;width:97;size:16;label:modelData===1?"Сегодня":modelData+" дней";selected:win.db.period===modelData;onClicked:cx.act("period",{days:modelData})}}
    }
    Row {anchors.right:parent.right;spacing:10
        Btn {label:"Отменить правку";enabled:win.db.undo;onClicked:cx.act("undo",{})}
        Btn {filled:true;label:"Добавить работу";onClicked:win.form("Работа",{day:win.db.today})}
    }
    ActivityChart {y:67;report:stats.report}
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
                Tag {x:350;y:13;width:160;text:win.elapsed(parent.modelData.seconds);horizontalAlignment:Text.AlignRight;color:win.cool}
                T {x:4;y:47;width:358;text:parent.modelData.note||parent.modelData.label||Object.keys(parent.modelData.parts||{}).map(s=>win.sub(s)).join(", ");color:win.dim;font.pixelSize:15}
                Tag {x:357;y:49;width:150;horizontalAlignment:Text.AlignRight;text:parent.modelData.score?Math.round(parent.modelData.score)+" WS":"";color:win.gold}
                Rectangle {y:90;width:parent.width;height:1;color:win.line}
                Click {id:hover;enabled:["study","work","manual"].includes(parent.modelData.kind);onClicked:win.form("Работа",parent.modelData)}
            }
            T {visible:!parent.count;text:"За этот период записей нет";color:win.dim}
        }
    }
}
