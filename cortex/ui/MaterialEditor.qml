import QtQuick
import QtQuick.Controls.Basic

Item {
    id:editor
    required property var entry
    height:585
    property int tab:entry.editTab??1
    property var parents:entry.parents.slice()
    property var candidates:win.lib.items.filter(t=>t.kind==="theory" && t.id!==entry.id)
    function save(){
        const update={id:entry.id,title:titleField.text,question:question.text,
                      main:main.text,explanation:explanation.text,parents:parents}
        if(entry.challenge.length)update.challenge=[prompt.text,solution.text]
        if(cx.act("editMaterial",update)){
            win.revision++
            win.closeForm()
        }
    }
    Field {id:titleField;objectName:"editTitle";width:parent.width;text:editor.entry.title;Component.onCompleted:cursorPosition=0}
    Row {
        y:60;spacing:8
        Repeater {
            model:["Вопрос","Материал","Разбор","Предыдущие темы"].concat(editor.entry.challenge.length?["Задача"]:[])
            Btn {
                required property int index
                required property string modelData
                label:modelData;selected:editor.tab===index
                onClicked:editor.tab=index
            }
        }
    }
    Item {
        y:120;width:parent.width;height:394
        Memo {id:question;anchors.fill:parent;visible:editor.tab===0;fallback:editor.entry.question}
        Memo {id:main;objectName:"editBody";anchors.fill:parent;visible:editor.tab===1;fallback:editor.entry.main}
        Memo {id:explanation;anchors.fill:parent;visible:editor.tab===2;fallback:editor.entry.explanation}
        Column {
            anchors.fill:parent;spacing:8;visible:editor.tab===4
            Tag {text:"УСЛОВИЕ";color:win.cool}
            Memo {id:prompt;objectName:"editChallenge";width:parent.width;height:158;fallback:editor.entry.challenge[0]||""}
            Tag {text:"РЕШЕНИЕ";color:win.cool}
            Memo {id:solution;width:parent.width;height:170;fallback:editor.entry.challenge[1]||""}
        }
        Item {
            anchors.fill:parent;visible:editor.tab===3
            Field {id:search;width:parent.width;placeholderText:"Предмет, номер или название"}
            ListView {
                y:55;width:parent.width;height:parent.height-55;clip:true
                model:editor.candidates.filter(t=>(win.sub(t.sub)+" "+t.number+" "+t.title).toLowerCase().includes(search.text.toLowerCase()))
                    .sort((a,b)=>Number(editor.entry.parents.includes(b.id))-Number(editor.entry.parents.includes(a.id)))
                delegate:Item {
                    required property var modelData
                    width:ListView.view.width;height:52
                    property bool checked:editor.parents.includes(modelData.id)
                    T {x:6;height:52;color:parent.checked?win.cool:win.dim;text:parent.checked?"☑":"☐";font.pixelSize:25}
                    T {x:42;height:52;width:parent.width-60;font.pixelSize:17
                        text:win.sub(parent.modelData.sub)+"  ·  "+parent.modelData.number+"   "+parent.modelData.title}
                    Click {onClicked:{
                        const key=parent.modelData.id
                        editor.parents=parent.checked?editor.parents.filter(id=>id!==key):editor.parents.concat(key)
                    }}
                }
                ScrollBar.vertical:ScrollBar {}
            }
        }
    }
    T {y:536;height:42;color:win.dim;font.pixelSize:16
        text:tab===3?"Выбрано тем  "+parents.length:"Markdown  ·  Формулы в $…$ или $$…$$"}
    Row {anchors.right:parent.right;y:535;spacing:12
        Btn {label:"Отмена";onClicked:win.closeForm()}
        Btn {objectName:"saveMaterial";label:"Сохранить";filled:true;onClicked:editor.save()}
    }
}
