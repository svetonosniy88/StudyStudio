import QtQuick
import QtQuick.Controls.Basic

Item {
    id:gauge
    property real base:win.db.ws
    property real score:win.db.ws+win.provisional
    property real goal:win.db.settings.goal
    property real portion:Math.min(1,score/goal)
    Behavior on portion {NumberAnimation{duration:480;easing.type:Easing.OutCubic}}
    Behavior on base {NumberAnimation{duration:450}}
    Canvas {
        anchors.fill:parent
        property color tone:win.cool
        property real val:gauge.portion
        property real fixed:gauge.base/gauge.goal
        onFixedChanged:requestPaint()
        onValChanged:requestPaint()
        onToneChanged:requestPaint()
        onWidthChanged:requestPaint()
        onPaint:{
            let g=getContext("2d"), n=6, r=width*.44
            g.reset();g.translate(width/2,height/2)
            function point(f,rad){
                let i=Math.floor(f*n),k=f*n-i,a=i*2*Math.PI/n-Math.PI/2,b=a+2*Math.PI/n
                return [rad*((1-k)*Math.cos(a)+k*Math.cos(b)),rad*((1-k)*Math.sin(a)+k*Math.sin(b))]
            }
            function line(p,q,w,c){
                g.beginPath();g.moveTo(...p);g.lineTo(...q);g.lineWidth=w;g.strokeStyle=c;g.stroke()
            }
            for(let i=0;i<120;i++){
                line(point(i/120,r*1.07),point(i/120,r*(i%10?1.1:1.135)),i%10?1:2,i%10?win.line:win.dim)
                line(point(i/120,r*.86),point((i+1.05)/120,r*.86),1,win.line)
                let f=Math.min(1,Math.max(0,val*120-i))
                line(point(i/120,r),point((i+.82)/120,r),Math.max(3,width*.032),win.line)
                if(f>0) line(point(i/120,r),point((i+.82*f)/120,r),Math.max(3,width*.032),i<fixed*120?tone:win.gold)
            }
        }
    }
    T {anchors.horizontalCenter:parent.horizontalCenter;y:parent.height*.29;text:Math.floor(gauge.score);font.family:win.display;font.pixelSize:parent.height*.26;font.bold:true}
    Tag {anchors.horizontalCenter:parent.horizontalCenter;y:parent.height*.61;visible:gauge.width>120;text:"из "+gauge.goal+" WS";font.letterSpacing:0;color:win.cool}
}
