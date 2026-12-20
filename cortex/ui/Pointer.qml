import QtQuick

Item {
    id:memory
    property int step:0
    property var trace:[
        ["int x = 10;",10,null,"","Объявили x. В ячейке x лежит 10."],
        ["int y = 20;",10,20,"","У y своя ячейка. Значение x осталось прежним."],
        ["int* p = &x;",10,20,"x","Оператор & берёт адрес x. Теперь *p обращается к x."],
        ["*p = 15;",15,20,"x","Записали 15 по адресу в p. Изменился x, адрес остался прежним."],
        ["p = &y;",15,20,"y","Перенаправили p на y. Сами x и y не изменились."],
        ["*p = 30;",15,30,"y","Записали 30 через *p. Теперь x равен 15, а y равен 30."],
        ["p = nullptr;",15,30,"null","Указатель обнулён. Разыменовывать его теперь нельзя. Обе переменные сохранили значения."]
    ]
    property var state:trace[step]
    property string target:state[3]
    property real area:height-144
    Column {
        width:parent.width*0.39
        Repeater {
            model:memory.trace
            Rectangle {
                required property var modelData
                required property int index
                width:parent.width;height:memory.area/7
                color:memory.step===index?"#41291e":win.color
                Tag {x:14;height:parent.height;text:(index+1).toString()}
                Tag {x:50;height:parent.height;font.pixelSize:18;text:parent.modelData[0]
                    color:memory.step===index?win.hot:index<memory.step?win.ink:win.dim}
                Click {onClicked:memory.step=parent.index}
            }
        }
    }
    Item {
        x:parent.width*0.42;width:parent.width-x;height:memory.area
        Plate {
            id:ptr
            width:parent.width*0.33;height:93;y:(parent.height-height)/2
            borderColor:win.hot
            Tag {x:14;y:11;text:"int* p";color:win.hot}
            Tag {x:14;y:39;font.pixelSize:25;color:win.ink;text:memory.target==="null"?"nullptr":memory.target?"&"+memory.target:"—"}
        }
        Rectangle {
            visible:memory.target==="x"||memory.target==="y"
            x:ptr.width;y:parent.height/2
            property real dy:parent.height*(memory.target==="x"?-0.25:0.25)
            property real dx:parent.width*0.61-x
            width:Math.hypot(dx,dy);height:2;color:win.hot
            transformOrigin:Item.Left;rotation:Math.atan2(dy,dx)*180/Math.PI
            T {anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter;text:"›";color:win.hot;font.pixelSize:32}
        }
        Repeater {
            model:["x","y"]
            Plate {
                required property string modelData
                required property int index
                x:parent.width*0.61;width:parent.width-x;height:93;y:parent.height*(index?0.75:0.25)-height/2
                borderColor:memory.target===modelData?win.cool:win.line
                Tag {x:14;y:11;color:win.cool;text:"int "+parent.modelData}
                Heading {x:14;y:39;font.pixelSize:25;text:memory.state[parent.index+1]??"—"}
            }
        }
    }
    T {y:memory.area+5;height:82;width:parent.width;wrapMode:Text.Wrap;color:win.gold;text:memory.state[4]}
    Row {
        y:parent.height-48;spacing:12
        Btn {label:"Сначала";onClicked:memory.step=0}
        Btn {label:"Назад";enabled:memory.step>0;onClicked:memory.step--}
        Btn {label:"Следующая строка";enabled:memory.step+1<memory.trace.length;filled:true;onClicked:memory.step++}
        Tag {height:44;text:"Строка  "+(memory.step+1)+" / "+memory.trace.length}
    }
}
