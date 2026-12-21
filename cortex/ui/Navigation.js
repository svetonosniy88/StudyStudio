.pragma library

// Compare rectangles in one coordinate space, even across nested Rows and Columns.
function move(current, event) {
    const key=event.key
    if((current.formField==="text" || current.formField==="memo") && !current.inputMethodComposing){
        const z=key===Qt.Key_Z || key===0x42f
        const y=key===Qt.Key_Y || key===0x41d
        if(event.modifiers===Qt.ControlModifier && (z||y)){
            if(z)current.undo()
            else current.redo()
            event.accepted=true
            return
        }
        if(event.modifiers===(Qt.ControlModifier|Qt.ShiftModifier) && z){
            current.redo()
            event.accepted=true
            return
        }
    }
    const horizontal=key===Qt.Key_Left || key===Qt.Key_Right
    if(!horizontal && key!==Qt.Key_Up && key!==Qt.Key_Down)return
    if(event.modifiers & (Qt.ShiftModifier|Qt.ControlModifier|Qt.AltModifier|Qt.MetaModifier))return
    const forward=key===Qt.Key_Right || key===Qt.Key_Down
    const type=current.formField
    if(type==="pick" && current.popup.visible)return
    if(type==="text" || type==="memo"){
        if(current.inputMethodComposing || current.selectionStart!==current.selectionEnd)return
        const edge=forward?current.length:0
        if(horizontal && current.cursorPosition!==edge)return
        if(!horizontal && type==="memo" &&
                Math.abs(current.cursorRectangle.y-current.positionToRectangle(edge).y)>1)return
    }
    let scope=current.parent
    while(scope && !scope.navigationScope)scope=scope.parent
    if(!scope)return
    const origin=current.mapToItem(scope,0,0,current.width,current.height)
    const anchor=origin.x+(type==="text" || type==="memo"?current.cursorRectangle.x:origin.width/2)
    let best=null, score=Infinity
    function visit(item){
        if(!item.visible || !item.enabled || item===current)return
        if(!item.formField){
            for(let child of item.children)visit(child)
            return
        }
        const box=item.mapToItem(scope,0,0,item.width,item.height)
        const dx=forward?box.left-origin.right:origin.left-box.right
        const dy=forward?box.top-origin.bottom:origin.top-box.bottom
        if(horizontal){
            if(dx < -1 || box.bottom<=origin.top || box.top>=origin.bottom)return
        }else if(dy < -1 || box.right<=origin.left || box.left>=origin.right)return
        const distance=horizontal?dx:dy+Math.max(0,box.left-anchor,anchor-box.right)
        if(distance<score){score=distance;best=item}
    }
    visit(scope)
    if(!best){if(type==="pick")event.accepted=true;return}
    event.accepted=true
    best.forceActiveFocus(Qt.TabFocusReason)
    if(best.formField==="text" || best.formField==="memo"){
        best.deselect()
        if(horizontal)best.cursorPosition=forward?0:best.length
        else if(best.formField==="memo")best.cursorPosition=forward?0:best.length
        else best.cursorPosition=best.positionAt(anchor-best.mapToItem(scope,0,0).x)
    }
    // A template can extend below the visible list.
    for(let parent=best.parent;parent && parent!==scope;parent=parent.parent){
        if(parent.contentItem && parent.contentY!==undefined && parent.contentHeight>parent.height){
            const y=best.mapToItem(parent.contentItem,0,0).y
            if(best.height<=parent.height)
                parent.contentY=Math.min(y,Math.max(parent.contentY,y+best.height-parent.height))
        }
    }
}
