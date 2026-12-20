import QtQuick

Item {
    id:scaleBar
    required property var subject
    required property color tone
    readonly property real fraction:subject.learned/Math.max(1,subject.total)
    readonly property real started:(subject.learned+subject.inProgress)/Math.max(1,subject.total)
    height:46
    Canvas {
        id:scaleFace
        y:5;width:parent.width-110;height:36
        property real fill:scaleBar.fraction
        property real partial:scaleBar.started
        property color tint:scaleBar.tone
        onFillChanged:requestPaint()
        onPartialChanged:requestPaint()
        onTintChanged:requestPaint()
        onWidthChanged:requestPaint()
        onPaint:{
            const g=getContext("2d"),span=width-8
            g.reset()
            const divisions=50
            function stripe(i,part,tone){
                if(part<=0)return
                const x=i*span/divisions,w=(span/divisions-2)*Math.min(1,part)
                g.fillStyle=tone
                g.beginPath();g.moveTo(x,25);g.lineTo(x+6,7);g.lineTo(x+w+6,7)
                g.lineTo(x+w,25);g.closePath();g.fill()
            }
            for(let i=0;i<divisions;i++){
                stripe(i,1,"#343939")
                stripe(i,partial*divisions-i,win.gold)
                stripe(i,fill*divisions-i,tint)
                if(i%5===0){
                    g.fillStyle=win.dim;g.fillRect(i*span/divisions,28,1,5)
                }
            }
            g.fillStyle=tint;g.fillRect(6,2,Math.max(2,span*fill),2)
            g.fillStyle=win.dim;g.fillRect(span,28,1,5)
        }
    }
    Tag {anchors.right:parent.right;height:parent.height;font.pixelSize:18;color:scaleBar.tone
        text:scaleBar.subject.learned+" / "+scaleBar.subject.total;font.letterSpacing:0}
}
