import QtQuick
import QtQuick.Controls.Basic

Item {
    id:settings
    property var cfg:win.db.settings
    property bool splash:cfg.splash
    Plate {
        frame:true;width:695;height:744
        Heading {x:29;y:24;text:"Режим работы"}
        Column {
            x:29;y:79;spacing:13
            Row {T {width:457;height:44;text:"Строгое занятие, мин"}Field {id:minutes;width:171;text:settings.cfg.minutes}}
            Row {T {width:457;height:44;text:"Дневная цель, WS"}Field {id:goal;width:171;text:settings.cfg.goal}}
            Row {T {width:457;height:44;text:"Медитация, мин"}Field {id:meditation;width:171;text:settings.cfg.meditation}}
            Row {T {width:457;height:44;text:"Интервал разминки, мин  ·  0 — выкл."}Field {id:interval;objectName:"warmupMinutes";width:171;text:settings.cfg.warmupMinutes}}
            Row {T {width:457;height:44;text:"Время в пути по умолчанию, мин"}Field {id:travel;width:171;text:settings.cfg.travel}}
            Tag {text:"Время до конкретных мест"}
            Memo {id:places;width:628;height:86;fallback:Object.entries(settings.cfg.places).map(e=>e.join(" = ")).join("\n");hint:"Университет = 45\nБиблиотека = 30"}
            Row {
                spacing:14
                Column {spacing:6;Tag {text:"Минут в день"}Field {id:dayMinutes;width:200;text:settings.cfg.dayMinutes}}
                Column {spacing:6;Tag {text:"Основных задач"}Field {id:dayMain;width:200;text:settings.cfg.dayMain}}
                Column {spacing:6;Tag {text:"Всего дел"}Field {id:dayCount;width:200;text:settings.cfg.dayCount}}
            }
            Btn {label:"Заставка при запуске    "+(settings.splash?"Вкл":"Выкл");selected:settings.splash;onClicked:settings.splash=!settings.splash}
        }
        Btn {objectName:"saveSettings";x:29;y:656;width:279;height:56;filled:true;label:"Сохранить";onClicked:cx.act("settings",{goal:goal.text,minutes:minutes.text,travel:travel.text,meditation:meditation.text,warmupMinutes:interval.text,splash:settings.splash,places:places.text,dayMinutes:dayMinutes.text,dayMain:dayMain.text,dayCount:dayCount.text})}
    }
    Plate {
        x:716;width:690;height:744;frame:true;mark:win.cool
        Heading {x:29;y:24;text:"Профиль"}
        T {x:29;y:91;width:628;height:69;text:win.db.path;wrapMode:Text.Wrap;color:win.dim;font.pixelSize:17}
        Row {x:29;y:182;spacing:10
            Btn {label:"Создать резервную копию";selected:true;tint:win.cool;onClicked:cx.act("backup",{})}
            Btn {label:"Открыть папку";onClicked:cx.act("folder",{})}}
        T {x:29;y:245;width:625;height:104;wrapMode:Text.WordWrap;font.pixelSize:16;color:win.dim;text:"Снимок включает журнал, материалы, таймер и настройки. Перед сохранением Cortex проверяет целостность копии. Файл в папке backups не зашифрован. Для переноса используй ImportCortex.cmd."}
        Heading {x:29;y:365;text:"Горячие клавиши"}
        Column {x:29;y:441;spacing:19
            Repeater {model:[["Ctrl + 1 … 6","Разделы"],["Ctrl + K","Палитра команд"],["Ctrl + N","Добавить задачу"],["Ctrl + пробел","Старт и пауза"],["Ctrl + Enter","Завершить занятие"],["F11","Полный экран"],["Esc","Назад"]]
                Row {required property var modelData;Tag {width:229;text:parent.modelData[0];color:win.cool}T {text:parent.modelData[1];font.pixelSize:16}}}
        }
    }
}
