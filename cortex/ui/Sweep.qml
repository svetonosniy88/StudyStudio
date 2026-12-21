import QtQuick

// Keep the list stable until release. Fill skipped rows when pointer events coalesce.
MouseArea {
    id:strip
    required property var view
    property bool tickets:false
    property var chosen:[]
    property var touched:[]
    property bool marking:false
    property int last:-1
    signal selected(var ids)
    preventStealing:true
    cursorShape:Qt.PointingHandCursor
    function checked(t){
        return touched.includes(t.id)?marking:tickets?chosen.includes(t.id):t.status==="done"
    }
    function eligible(t){
        return tickets?t.topic_id!=="cx-review":["plan","done"].includes(t.status)
    }
    function row(y){
        const p=mapToItem(view.contentItem,5,Math.max(0,Math.min(height-1,y)))
        return view.indexAt(p.x,p.y)
    }
    function cross(y){
        const next=row(y)
        if(next<0 || last<0 || next===last)return
        const added=[]
        for(let i=Math.min(last,next);i<=Math.max(last,next);i++){
            const t=view.model[i]
            if(t && eligible(t) && !touched.includes(t.id))added.push(t.id)
        }
        last=next
        if(added.length)touched=touched.concat(added)
    }
    onPressed:m=>{
        last=row(m.y)
        if(last<0 || !eligible(view.model[last])){m.accepted=false;return}
        const t=view.model[last]
        marking=!checked(t)
        touched=[t.id]
    }
    onPositionChanged:m=>{if(pressed)cross(m.y)}
    Timer {
        interval:36;repeat:true
        running:strip.pressed && (strip.mouseY<0 || strip.mouseY>strip.height)
        onTriggered:{
            const v=strip.view
            v.contentY=v.originY+Math.max(0,Math.min(v.contentHeight-v.height,v.contentY-v.originY+(strip.mouseY<0?-14:14)))
            strip.cross(strip.mouseY)
        }
    }
    onCanceled:{last=-1;touched=[]}
    onReleased:m=>{
        cross(m.y)
        if(tickets)selected(chosen.filter(id=>!touched.includes(id)).concat(marking?touched:[]))
        else if(touched.length)cx.act("sweep",{ids:touched,status:marking?"done":"plan"})
        last=-1
        touched=[]
    }
}
