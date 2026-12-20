import QtQuick
import "Navigation.js" as Navigation
import QtQuick.Controls.Basic

Item {
    id:btn
    property string formField:""
    Keys.onPressed:event=>{if(formField)Navigation.move(btn,event)}
    property string label
    property bool filled:false
    property color tint:win.hot
    property bool selected:false
    property int size:17
    property string icon:""
    signal clicked()
    width:Math.max(46,content.width+32);height:44
    opacity:enabled?1:.45
    focusPolicy:Qt.TabFocus
    Accessible.role:Accessible.Button
    Accessible.name:label || icon
    Keys.onReturnPressed:clicked()
    Keys.onSpacePressed:clicked()
    scale:click.pressed ? .975:1
    Behavior on scale {NumberAnimation{duration:75}}
    Plate {anchors.fill:parent;cut:10
        fillColor:btn.filled?(click.containsMouse?Qt.lighter(btn.tint,1.2):btn.tint):(btn.selected||click.containsMouse?Qt.alpha(btn.tint,.13):win.color)
        borderColor:btn.activeFocus||btn.selected||click.containsMouse||btn.filled?btn.tint:win.line
    }
    Row { id:content;anchors.centerIn:parent;spacing:10
        T {text:win.glyph(btn.icon);visible:text!=="";font.family:"Segoe MDL2 Assets";font.pixelSize:btn.size;color:caption.color;anchors.verticalCenter:parent.verticalCenter}
        T {id:caption;text:btn.label;font.bold:true;font.pixelSize:btn.size;color:btn.filled?"#11121a":btn.selected?btn.tint:win.ink}
    }
    Click {id:click;onClicked:btn.clicked()}
}
