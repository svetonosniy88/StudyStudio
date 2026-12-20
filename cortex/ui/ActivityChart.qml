import QtQuick

Plate {
    id:chart
    objectName:"activityChart"
    required property var report
    property bool minutes:false
    property int hover:-1
    readonly property int count:win.db.period
    readonly property int goal:win.db.settings.goal
    readonly property var samples:{
        const points=[]
        for(let i=0;i<count;i++){
            const date=win.shift(win.db.today,i-count+1)
            const day=report.days[date] || {ws:0,seconds:0}
            const value=minutes?day.seconds/60:day.ws
            const mean=i<2?null:(points[i-2].value+points[i-1].value+value)/3
            points.push({date,value,mean,other:minutes?Math.round(day.ws)+" WS":win.elapsed(day.seconds)})
        }
        return points
    }
    readonly property real peak:Math.max(minutes?1:goal,...samples.map(s=>s.value))
    readonly property real step:Math.max(4,Math.pow(10,Math.floor(Math.log10(peak)))/2)
    readonly property real ceiling:Math.ceil(peak*1.15/step)*step
    readonly property var current:samples[hover]
    function format(v){return v>0 && v<1?"<1":String(Math.floor(v))}
    function level(v){return 224-209*v/ceiling}
    width:804;height:370;frame:true
    onSamplesChanged:{hover=-1;plot.requestPaint();reveal.restart()}
    Row {
        x:24;y:20;spacing:7
        Btn {width:138;height:38;label:"WorkScore";selected:!chart.minutes;onClicked:chart.minutes=false}
        Btn {objectName:"chartMinutes";width:105;height:38;label:"Минуты";selected:chart.minutes;onClicked:chart.minutes=true}
    }
    Heading {x:297;y:17;height:42;width:182;font.pixelSize:31;color:win.ink
        text:chart.format(chart.minutes?chart.report.seconds/60:chart.report.ws)}
    Row {
        visible:!chart.current && chart.count>2
        anchors.right:parent.right;anchors.rightMargin:27;y:31;spacing:10
        Rectangle {width:28;height:3;y:8;color:win.cool}
        Tag {text:"Среднее за 3 дня";color:win.cool;font.letterSpacing:0}
    }
    Tag {
        visible:!!chart.current;anchors.right:parent.right;anchors.rightMargin:25;y:29;color:win.cool
        font.letterSpacing:0;font.pixelSize:17
        text:chart.current?win.date(chart.current.date)+"    "+chart.format(chart.current.value)+
            (chart.minutes?" мин":" WS")+"    "+chart.current.other:""
    }
    Tag {
        visible:chart.current?.mean!=null
        anchors.right:parent.right;anchors.rightMargin:25;y:53;color:win.cool
        font.letterSpacing:0;font.pixelSize:14
        text:visible?"Среднее  "+win.date(chart.samples[chart.hover-2].date)+" – "+
            win.date(chart.current.date)+"    "+chart.current.mean.toFixed(1).replace(".",",")+
            (chart.minutes?" мин":" WS"):""
    }
    Item {
        x:24;y:77;width:754;height:271
        readonly property real pitch:680/chart.count
        id:area
        Item {
            id:curtain;clip:true;height:parent.height;width:parent.width
            NumberAnimation {id:reveal;target:curtain;property:"width";from:0;to:754;duration:370;easing.type:Easing.OutCubic}
            Canvas {
                id:plot;width:754;height:238
                onPaint:{
                    const g=getContext("2d"),pitch=area.pitch,baseline=224
                    const target=chart.level(chart.goal)
                    const points=chart.samples
                    g.reset()
                    function line(x,y,toX,toY,tone,thickness){
                        g.strokeStyle=tone;g.lineWidth=thickness||1
                        g.beginPath();g.moveTo(x,y);g.lineTo(toX,toY);g.stroke()
                    }
                    if(!chart.minutes){
                        g.fillStyle="#30271e";g.fillRect(64,14,680,target-14)
                        for(let x=65;x<744;x+=10)line(x,target-1,Math.min(744,x+5),Math.max(14,target-6),"#68442b")
                    }
                    for(let j=0;j<=8;j++){
                        const y=Math.round(chart.level(chart.ceiling*j/8))+.5
                        line(57,y,744,y,j%2?"#292d2d":"#383c3c")
                        line(57,y,64,y,win.dim)
                    }
                    for(let i=0;i<chart.count;i++){
                        const left=chart.count===1?360:64+Math.round(i*pitch)
                        const right=chart.count===1?448:64+Math.round((i+1)*pitch)
                        const y=chart.level(points[i].value)
                        line(left,14,left,229,"#303434")
                        if(!points[i].value)continue
                        const grad=g.createLinearGradient(0,y,0,baseline)
                        grad.addColorStop(0,"#ed6d2c");grad.addColorStop(1,"#672f1b")
                        g.fillStyle=grad
                        g.fillRect(left,y,right-left,baseline-y)
                        if(!chart.minutes && y<target){
                            g.fillStyle=win.gold
                            g.fillRect(left,y,right-left,target-y)
                        }
                        // Align the horizontal segments across adjacent days.
                        const step=7
                        g.fillStyle="#17191c"
                        for(let sy=baseline-step;sy>y+2;sy-=step)
                            g.fillRect(left,sy,right-left,1.6)
                        line(left,y,right,y,"#ffdaa2",2)
                    }
                    if(!chart.minutes){
                        for(let x=55;x<744;x+=12)line(x,target,x+7,target,win.gold,1.5)
                    }
                    if(points.length>=3){
                        g.beginPath()
                        g.lineJoin="round";g.lineCap="round"
                        for(let i=2;i<points.length;i++){
                            const x=64+(i+.5)*pitch,y=chart.level(points[i].mean)
                            if(i===2)g.moveTo(x,y)
                            else g.lineTo(x,y)
                        }
                        g.strokeStyle="#172524";g.lineWidth=5;g.stroke()
                        g.strokeStyle=win.cool;g.lineWidth=2.5;g.stroke()
                    }
                }
            }
        }
        Repeater {
            model:5
            Tag {
                required property int index
                readonly property real tick:chart.ceiling*index/4
                visible:(!index || tick>=1) && (chart.minutes || Math.abs(chart.level(tick)-chart.level(chart.goal))>19)
                y:chart.level(tick)-10;width:51;height:20;horizontalAlignment:Text.AlignRight
                font.letterSpacing:0;text:Math.round(tick);font.pixelSize:14
            }
        }
        Tag {
            visible:!chart.minutes;y:chart.level(chart.goal)-10;width:51;height:20
            horizontalAlignment:Text.AlignRight;text:chart.goal;color:win.gold;font.letterSpacing:0;font.pixelSize:16
        }
        Repeater {
            model:chart.samples
            Item {
                required property int index
                required property var modelData
                width:area.pitch;height:261;x:64+index*width
                Rectangle {
                    visible:chart.current?.mean!=null && parent.index<=chart.hover && parent.index>=chart.hover-2
                    y:228;width:parent.width;height:3;color:win.cool
                }
                Rectangle {
                    visible:chart.hover===parent.index
                    height:217;y:10;width:parent.width;color:"#19fff1d8"
                    Rectangle {anchors.horizontalCenter:parent.horizontalCenter;width:1;height:parent.height;color:win.ink}
                }
                Tag {
                    visible:chart.count<=7 && parent.modelData.value>0
                    y:chart.level(parent.modelData.value)-24;anchors.horizontalCenter:parent.horizontalCenter
                    color:win.ink;text:chart.format(parent.modelData.value);font.pixelSize:16;font.letterSpacing:0
                    style:Text.Outline;styleColor:win.color
                }
                Tag {
                    visible:chart.count<=7 || (chart.count-1-parent.index)%Math.ceil(chart.count/8)===0
                    y:239;width:54;x:Math.min(parent.width/2-27,area.width-parent.x-54);horizontalAlignment:Text.AlignHCenter
                    color:parent.index===chart.count-1?win.hot:win.dim
                    text:win.date(parent.modelData.date);font.pixelSize:15;font.letterSpacing:0
                }
            }
        }
        MouseArea {
            x:64;width:680;height:parent.height;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
            onPositionChanged:m=>chart.hover=Math.min(chart.count-1,Math.floor(m.x/area.pitch))
            onExited:chart.hover=-1
            onClicked:m=>win.day(chart.samples[Math.min(chart.count-1,Math.floor(m.x/area.pitch))].date)
        }
    }
}
