import QtQuick
import QtQuick.Controls.Basic

Canvas {
    id: plate
    property color fillColor:win.panel
    property color borderColor:win.line
    property int cut:18
    property bool frame:false
    property color mark:win.accent
    onFillColorChanged:requestPaint()
    onBorderColorChanged:requestPaint()
    onMarkChanged:requestPaint()
    onWidthChanged:requestPaint()
    onHeightChanged:requestPaint()
    onPaint:{
        let g=getContext("2d"),w=width-1,h=height-1,r=cut
        g.reset();g.translate(.5,.5)
        g.beginPath();g.moveTo(0,r);g.lineTo(r,0);g.lineTo(w,0);g.lineTo(w,h-r)
        g.lineTo(w-r,h);g.lineTo(0,h);g.closePath()
        g.fillStyle=fillColor;g.fill();g.strokeStyle=borderColor;g.stroke()
        if(frame){
            g.lineWidth=3;g.strokeStyle=mark;g.beginPath();g.moveTo(1,r+20);g.lineTo(1,r);g.lineTo(r,1);g.lineTo(r+62,1);g.stroke()
            g.lineWidth=2;g.beginPath();g.moveTo(w-1,h-r-12);g.lineTo(w-1,h-r);g.lineTo(w-r,h-1);g.lineTo(w-r-27,h-1);g.stroke()
        }
    }
}
