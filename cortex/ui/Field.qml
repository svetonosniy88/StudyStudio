import QtQuick
import "Navigation.js" as Navigation
import QtQuick.Controls.Basic

TextField {
    id:input
    property string formField:"text"
    Keys.onPressed:event=>{if(formField)Navigation.move(input,event)}
    height:44; font.family:"Segoe UI";font.pixelSize:19;color:win.ink
    leftPadding:12;placeholderTextColor:win.dim;selectByMouse:true
    property bool automatic:false
    property bool modifiedByUser:false
    onTextEdited:modifiedByUser=true
    background:InputFrame {}
}
