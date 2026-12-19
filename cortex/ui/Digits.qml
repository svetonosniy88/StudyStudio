import QtQuick
import QtQuick.Controls.Basic

Canvas {
    id: digits
    property string value:win.mm(win.remain)
    property color tone:win.over?win.gold:win.hot
    onValueChanged:requestPaint()
    onToneChanged:requestPaint()
    onWidthChanged:requestPaint()
    onHeightChanged:requestPaint()
    onPaint:{
        let g=getContext("2d")
        g.reset();g.scale(width/Math.max(360,82*(value.length-1)+32),height/128);g.transform(1,0,-.065,1,9,0)
        function segment(x,y,rot,len,on){
            g.save();g.translate(x,y);g.rotate(rot)
            g.beginPath();g.moveTo(0,0);g.lineTo(6,-6);g.lineTo(len-6,-6)
            g.lineTo(len,0);g.lineTo(len-6,6);g.lineTo(6,6);g.closePath()
            g.fillStyle=on?tone:Qt.alpha(tone,.065);g.fill();g.restore()
        }
        let masks=[63,6,91,79,102,109,125,7,127,111],x=0
        for(const ch of value){
            if(ch===":"){
                g.fillStyle=tone;g.fillRect(x+4,35,12,12);g.fillRect(x+4,81,12,12)
                x+=30;continue
            }
            let v=masks[Number(ch)]
            segment(x+8,7,0,56,v&1);segment(x+66,9,Math.PI/2,53,v&2)
            segment(x+66,66,Math.PI/2,53,v&4);segment(x+8,121,0,56,v&8)
            segment(x+6,66,Math.PI/2,53,v&16);segment(x+6,9,Math.PI/2,53,v&32)
            segment(x+8,64,0,56,v&64)
            x+=82
        }
    }
}
