import QtQuick

Rectangle {
    id:wheel
    objectName:"commandWheel"
    color:"#d0090c0e"
    property bool held:false
    property int sector:-1
    readonly property real unit:Math.min(width/1536,height/864)
    readonly property var labels:["Задача","Выезд",win.c.rest?"К перерыву":win.c.running?"Пауза":win.c.active?"Продолжить":"Старт",
        "Коррекция","День","Перерыв","Поиск","Дедлайн"]
    function available(i){return i>=0 && (i!==3 || (win.c.active && !win.c.rest))}
    function open(fromKeys){
        if(win.modal || win.boot)return
        held=fromKeys
        sector=-1
        wheelKeys.center(win)
        opacity=0
        win.wheelOpen=true
        reveal.restart()
    }
    function point(x,y){
        const dx=x-width/2,dy=y-height/2
        const index=(Math.round(Math.atan2(dx,-dy)*4/Math.PI)+8)%8
        const angle=index*Math.PI/4
        sector=dx*Math.sin(angle)-dy*Math.cos(angle)<86*unit?-1:index
    }
    function finish(){
        if(!visible)return
        const i=sector
        win.wheelOpen=false
        if(!available(i))return
        switch(i){
        case 0:win.edit();break
        case 1:win.edit(null,"event");break
        case 2:win.toggle();break
        case 3:win.form("Коррекция");break
        case 4:win.day(win.db.today);break
        case 5:win.go(3);break
        case 6:win.form("Найти задачу");break
        case 7:win.edit(null,"due");break
        }
    }
    Item {
        id:ring
        anchors.centerIn:parent;width:660;height:660;scale:wheel.unit
        ParallelAnimation {
            id:reveal
            NumberAnimation {target:wheel;property:"opacity";from:0;to:1;duration:165;easing.type:Easing.InOutQuad}
            NumberAnimation {target:ring;property:"scale";from:wheel.unit*.85;to:wheel.unit;duration:175;easing.type:Easing.OutCubic}
            onStopped:ring.scale=Qt.binding(()=>wheel.unit)
        }
        Canvas {
            id:face
            anchors.fill:parent
            Connections {
                target:wheel
                function onSectorChanged(){face.requestPaint()}
                function onVisibleChanged(){face.requestPaint()}
            }
            onPaint:{
                const c=getContext("2d"),step=Math.PI/4
                c.reset()
                c.translate(330,330)
                // Draw one face in its own frame, with edges on the gesture boundaries.
                const slope=Math.tan(step/2)
                function polygon(fill,edge,...xy){
                    c.beginPath();c.moveTo(xy[0],xy[1])
                    for(let k=2;k<xy.length;k+=2)c.lineTo(xy[k],xy[k+1])
                    c.closePath()
                    c.fillStyle=fill;c.fill()
                    if(edge){c.strokeStyle=edge;c.lineWidth=1.4;c.stroke()}
                }
                for(let i=0;i<8;i++){
                    const selected=wheel.sector===i && wheel.available(i)
                    const hue=selected?win.hot:wheel.available(i)?win.cool:win.line
                    const h=selected?286:276, outer=h*slope-3, inner=98*slope-3
                    c.save();c.rotate(i*step)
                    polygon(selected?"#462419":"#1b2022",selected?hue:win.line,
                        -inner,-98,-outer+5,-h+12,-outer+17,-h,outer-17,-h,outer-5,-h+12,inner,-98)
                    polygon(hue,null,-outer+17,-h,outer-17,-h,outer-26,-h+7,-outer+26,-h+7)
                    polygon(hue,null,-32,-92,32,-92,26,-86,-26,-86)
                    for(let j=-8;j<=8;j++){
                        c.fillStyle=j===0?hue:win.line
                        c.fillRect(j*12-1,-h-11,2,j===0?-16:j%4===0?-10:-5)
                    }
                    c.restore()
                }
            }
        }
        Repeater {
            model:8
            Item {
                required property int index
                readonly property real angle:index*Math.PI/4
                readonly property color tone:wheel.sector===index?win.hot:win.cool
                x:330+Math.sin(angle)*202-width/2;y:330-Math.cos(angle)*202-height/2
                width:152;height:84
                opacity:wheel.available(index)?1:.32
                Canvas {
                    anchors.horizontalCenter:parent.horizontalCenter;y:5;width:42;height:42
                    property color ink:parent.tone
                    property bool pause:win.c.running && parent.index===2
                    onInkChanged:requestPaint()
                    onPauseChanged:requestPaint()
                    onPaint:{
                        const g=getContext("2d")
                        g.reset();g.strokeStyle=ink;g.lineWidth=2.6;g.lineJoin="bevel"
                        function path(...xy){
                            g.beginPath();g.moveTo(xy[0],xy[1])
                            for(let i=2;i<xy.length;i+=2)g.lineTo(xy[i],xy[i+1])
                            g.stroke()
                        }
                        function circle(x,y,r){g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.stroke()}
                        switch(parent.index){
                        case 0:path(6,21,36,21);path(21,6,21,36);break
                        case 1:path(7,35,34,8);path(11,8,34,8,34,31);break
                        case 2:if(pause){path(15,7,15,35);path(27,7,27,35)}
                               else path(12,6,35,21,12,36,12,6)
                               break
                        case 3:circle(21,22,14);path(21,12,21,22,29,25);path(16,3,26,3);break
                        case 5:path(5,14,30,14,30,26,25,31,10,31,5,26,5,14)
                               path(30,16,37,16,37,21,30,25);path(4,36,34,36);path(13,10,13,4);path(21,10,21,4);break
                        case 4:g.strokeRect(6,9,30,26);path(6,17,36,17);path(13,5,13,13);path(29,5,29,13);path(12,24,24,24);break
                        case 6:circle(18,18,12);path(26,26,37,37);break
                        case 7:path(21,5,38,34,4,34,21,5);path(21,15,21,24);path(21,27,21,30);break
                        }
                    }
                }
                T {anchors.horizontalCenter:parent.horizontalCenter;y:51;text:wheel.labels[parent.index];font.pixelSize:19;font.bold:true}
            }
        }
        Image {anchors.centerIn:parent;width:82;height:82;source:"cortex.svg";sourceSize.width:164;sourceSize.height:164}
    }
    MouseArea {
        anchors.fill:parent;hoverEnabled:true;acceptedButtons:Qt.AllButtons
        onClicked:m=>{if(m.button!==Qt.LeftButton)win.wheelOpen=false
                      else if(!wheel.held){wheel.point(m.x,m.y);wheel.finish()}}
        onWheel:e=>e.accepted=true
    }
}
