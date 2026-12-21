import QtQuick
import QtQuick.Controls.Basic

Rectangle {
    id:control
    required property var slider
    required property string label
    height:40;width:Math.max(114,value.implicitWidth+47)
    color:Qt.alpha(win.cool,handle.pressed ? .21 : handle.containsMouse ? .12 : .05)
    border.color:handle.containsMouse?win.cool:win.line
    Tag {id:value;anchors.centerIn:parent;text:control.label;font.letterSpacing:0;color:win.cool;font.pixelSize:17}
    Tag {x:5;anchors.verticalCenter:parent.verticalCenter;text:"‹";color:win.cool}
    Tag {anchors.right:parent.right;anchors.rightMargin:5;anchors.verticalCenter:parent.verticalCenter;text:"›";color:win.cool}
    MouseArea {
        id:handle
        anchors.fill:parent;hoverEnabled:true;preventStealing:true;cursorShape:Qt.SizeHorCursor
        property real startX
        property real initial
        onPressed:m=>{startX=mapToItem(null,m.x,m.y).x;initial=control.slider.value}
        onPositionChanged:m=>{
            if(!pressed)return
            const s=control.slider
            const dx=mapToItem(null,m.x,m.y).x-startX
            const steps=Math.round(dx*(s.to-s.from)/(350*s.stepSize))
            s.value=Math.min(s.to,Math.max(s.from,initial+steps*s.stepSize))
        }
    }
}
