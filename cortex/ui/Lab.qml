import QtQuick
import QtQuick.Controls.Basic

import "models.js" as Library
Plate {
    id:lab
    frame:true
    property var selectedModel:Library.models[Math.max(0,choose.currentIndex)]
    property var model:selectedModel.view?Library.models[0]:selectedModel
    property string family:selectedModel.family||""
    Loader {
        x:28;y:87;width:parent.width-56;height:parent.height-112
        source:lab.selectedModel.view||""
    }
    property int value:Math.round(slider.value)
    property var values:model.evaluate(Math.max(1,value))
    Pick {id:choose;x:26;y:24;width:454;model:Library.models.map(m=>m.title)
        currentIndex:Math.max(0,Library.pick(win.ticket))
        onActivated:slider.value=lab.model.start}
    Item {
        anchors.fill:parent
        visible:!lab.selectedModel.view
    Row {
        x:500;y:26;spacing:12
        Tag {height:40;font.letterSpacing:0;visible:!!text;text:lab.model.formula||""}
        Scrub {objectName:"labParameter";slider:slider;label:lab.model.symbol+" = "+(lab.model.label?lab.model.label(lab.value):lab.value)}
    }
    T {x:29;y:88;width:parent.width-60;height:68;wrapMode:Text.WordWrap;elide:Text.ElideNone;text:lab.model.hint;font.pixelSize:18}
    Canvas {
        x:31;y:164;width:parent.width-62;height:parent.height-334
        property var series:lab.values
        onSeriesChanged:requestPaint()
        onVisibleChanged:requestPaint()
        onPaint:{
            const g=getContext("2d"),a=series.values,n=a.length,dx=(width-12)/n,h=height-38,scale=h/Math.max(series.range,series.band||0)
            g.reset()
            g.fillStyle="#111415";g.fillRect(0,0,width,height)
            for(let j=1;j<=4;j++){g.fillStyle="#313636";g.fillRect(0,10+h*j/4,width,1)}
            if(series.band){
                g.fillStyle="#1e3c36";g.fillRect(0,10+h-series.band*scale,width,series.band*scale)
                g.fillStyle=win.cool;g.fillRect(0,10+h-series.band*scale,width,2)
            }
            for(let i=0;i<n;i++){
                let x=6+i*dx,y=a[i]*scale
                g.fillStyle=i===series.active?win.hot:i<series.lo||i>series.hi?win.line:win.cool
                g.fillRect(x+dx*.09,10+h-y,dx*.82,Math.max(1,y))
                if(i%Math.ceil(n/13)===0){g.fillStyle=win.dim;g.font="14px Consolas";g.fillText(String(i+(series.zero?0:1)),x+3,height-7)}
            }
            if(series.curve){
                g.beginPath();g.strokeStyle=win.hot;g.lineWidth=3
                for(let l=0;l<=100;l++)g.lineTo(6+(width-12)*(l/100),10+h-h*Math.pow(l/100,2))
                g.stroke()
            }
        }
    }
    Slider {id:slider;x:30;y:parent.height-145;width:parent.width-60;from:1;to:lab.model.max;value:lab.model.start;stepSize:1;snapMode:Slider.SnapAlways
        background:Rectangle {x:slider.leftPadding;y:slider.height/2;width:slider.availableWidth;height:4;color:win.line
            Rectangle {width:parent.width*slider.visualPosition;height:4;color:win.hot}}
        handle:Rectangle {x:slider.leftPadding+slider.visualPosition*(slider.availableWidth-width);y:slider.height/2-9;width:20;height:20;rotation:45;color:win.hot}}
    T {x:30;y:parent.height-88;width:parent.width-60;height:65;wrapMode:Text.Wrap;text:lab.values.result;color:win.gold;font.pixelSize:20}
    }
}
