import QtQuick
import "Navigation.js" as Navigation
import QtQuick.Controls.Basic

Rectangle {
    id:box
    property string key:""
    property string fallback:""
    property string hint:""
    property alias text:editor.text
    property alias editor:editor
    property bool loading:false
    function reload(){
        loading=true
        let saved=key?cx.query("read",{id:key}):null
        editor.text=saved??fallback
        loading=false
    }
    onKeyChanged:Qt.callLater(reload)
    Component.onCompleted:reload()
    color:win.color;border.color:editor.activeFocus?win.hot:win.line
    ScrollView {
        anchors.fill:parent;anchors.margins:3;clip:true
        contentWidth:availableWidth
        TextArea {
            id:editor
            property string formField:"memo"
            Keys.onPressed:event=>{if(formField)Navigation.move(editor,event)}
            color:win.ink;font.family:"Segoe UI";font.pixelSize:18;selectByMouse:true
            placeholderText:box.hint;placeholderTextColor:win.dim
            wrapMode:TextEdit.Wrap;padding:13;background:null
            onTextChanged:if(box.key && !box.loading)cx.write(box.key,text)
        }
    }
}
