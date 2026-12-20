import QtQuick
import "models.js" as Library

Item {
    id:tree
    property var nodes:[[4,2,7,1],[8,4,12,2,6,10,14],[5,3,8,null,4,6,null]][shape.currentIndex]||[4]
    property var steps:Library.traversal(nodes,order.currentIndex)
    property int step:0
    property var active:steps[step]||steps[0]||{index:0,path:[]}
    property var visited:steps.slice(0,step+1).map(s=>s.index)
    function px(i){
        const level=Math.floor(Math.log2(i+1))
        return graph.width*((i+1.5)/Math.pow(2,level)-1)
    }
    function py(i){return 29+(graph.height-58)*Math.floor(Math.log2(i+1))/2}
    Row {
        spacing:16
        Pick {id:order;width:222;model:["Прямой","Симметричный","Обратный","По уровням"];onActivated:tree.step=0}
        Pick {id:shape;width:176;model:["4 узла","7 узлов","5 узлов"];onActivated:tree.step=0}
        T {height:44;color:win.gold;font.pixelSize:17
            text:["Узел → слева → справа","Слева → узел → справа","Слева → справа → узел","Сверху вниз, слева направо"][order.currentIndex]||""}
    }
    Item {
        id:graph
        y:62;width:parent.width*0.59;height:parent.height-136
        Repeater {
            model:tree.nodes
            Rectangle {
                required property int index
                required property var modelData
                visible:index>0 && modelData!==null
                property int ancestor:Math.max(0,Math.floor((index-1)/2))
                x:tree.px(ancestor);y:tree.py(ancestor)
                width:Math.hypot(tree.px(index)-x,tree.py(index)-y);height:2
                transformOrigin:Item.Left
                rotation:Math.atan2(tree.py(index)-y,tree.px(index)-x)*180/Math.PI
                color:tree.visited.includes(index) && tree.visited.includes(ancestor)?win.cool:win.line
            }
        }
        Repeater {
            model:tree.nodes
            Rectangle {
                required property int index
                required property var modelData
                visible:modelData!==null
                x:tree.px(index)-25;y:tree.py(index)-25;width:50;height:50;radius:25
                property bool active:tree.active?.index===index
                color:active?win.hot:tree.visited.includes(index)?"#1b3b32":win.color
                border.width:2;border.color:active?win.hot:tree.visited.includes(index)?win.cool:win.line
                T {anchors.centerIn:parent;text:String(parent.modelData);color:parent.active?win.color:win.ink}
            }
        }
    }
    Column {
        x:graph.width+20;width:parent.width-x;y:graph.y+8;spacing:10
        Tag {text:"ТЕКУЩИЙ УЗЕЛ";color:win.hot}
        Heading {text:tree.nodes[tree.active.index];color:win.hot}
        Tag {text:"ПОРЯДОК ОБХОДА";color:win.cool}
        T {width:parent.width;text:tree.visited.map(i=>tree.nodes[i]).join(" → ");font.pixelSize:18}
        Tag {text:order.currentIndex===3?"ОЧЕРЕДЬ ПОСЛЕ ШАГА":"СТЕК ВЫЗОВОВ";color:win.cool}
        T {text:tree.active.path.join(" → ")||"Пусто"}
    }
    Row {
        y:parent.height-48;spacing:12
        Btn {label:"Сначала";onClicked:tree.step=0}
        Btn {label:"Назад";enabled:tree.step>0;onClicked:tree.step--}
        Btn {label:"Следующий узел";filled:true;enabled:tree.step+1<tree.steps.length;onClicked:tree.step++}
        Tag {height:44;text:"Шаг  "+(tree.step+1)+" / "+tree.steps.length}
    }
}
