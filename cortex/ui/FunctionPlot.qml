import QtQuick
import QtQuick.Controls.Basic
import "models.js" as Library

Item {
    id:plot
    property bool density:lab.family==="density"
    property int degree:Math.round(order.value)
    property real a:Math.min(left.value,right.value)
    property real b:Math.max(left.value,right.value)
    property real xValue:right.value
    property real approx:Library.taylor(xValue,degree)
    onDensityChanged:{
        left.value=0.25
        right.value=density?0.8:1.5
        chart.requestPaint()
    }
    T {
        width:parent.width;height:39;color:win.ink
        text:plot.density?"f(x) = 2x на [0, 1]. Меняй границы и сравнивай площадь с F(b) − F(a).":
            "Приближение exp(x) в нуле. Меняй степень и смотри, как меняется ошибка в точке x."
        font.pixelSize:17
    }
    Canvas {
        id:chart
        y:46;width:parent.width;height:parent.height-180
        onWidthChanged:requestPaint()
        onHeightChanged:requestPaint()
        onPaint:{
            const g=getContext("2d")
            const density=plot.density
            const xmin=density?0:-2, xmax=density?1:2
            const ymin=density?0:-1, ymax=density?2:8
            const X=x=>46+(width-74)*(x-xmin)/(xmax-xmin)
            const Y=y=>15+(height-48)*(ymax-y)/(ymax-ymin)
            g.reset()
            g.fillStyle="#101415";g.fillRect(0,0,width,height)
            function line(x1,y1,x2,y2,color,weight){
                g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2)
                g.lineWidth=weight;g.strokeStyle=color;g.stroke()
            }
            g.font="14px Consolas"
            g.fillStyle=win.dim
            for(let i=0;i<=4;i++){
                const x=xmin+i*(xmax-xmin)/4
                line(X(x),Y(ymin),X(x),Y(ymax),x===0?win.dim:win.line,1)
                g.fillText(String(x),X(x)-9,height-10)
                const y=i*ymax/4
                line(X(xmin),Y(y),X(xmax),Y(y),y===0?win.dim:win.line,1)
                g.fillText(String(y),9,Y(y)+5)
            }
            function curve(fn,color){
                g.beginPath()
                for(let i=0;i<=400;i++){
                    const x=xmin+i*(xmax-xmin)/400
                    if(i===0)g.moveTo(X(x),Y(fn(x)))
                    else g.lineTo(X(x),Y(fn(x)))
                }
                g.lineWidth=2.5;g.strokeStyle=color;g.stroke()
            }
            if(density){
                g.beginPath()
                g.moveTo(X(plot.a),Y(0));g.lineTo(X(plot.a),Y(2*plot.a))
                g.lineTo(X(plot.b),Y(2*plot.b));g.lineTo(X(plot.b),Y(0))
                g.closePath();g.fillStyle="#235346";g.fill()
                curve(x=>2*x,win.cool)
                curve(x=>x*x,win.hot)
                for(const x of [plot.a,plot.b])
                    line(X(x),Y(0),X(x),Y(2*x),win.gold,2)
            } else {
                curve(x=>Math.exp(x),win.cool)
                curve(x=>Library.taylor(x,plot.degree),win.hot)
                const x=plot.xValue
                line(X(x),Y(ymin),X(x),Y(ymax),win.gold,1)
                for(const y of [plot.approx,Math.exp(x)]){
                    g.beginPath();g.arc(X(x),Y(y),5,0,Math.PI*2);g.fillStyle=win.gold;g.fill()
                }
            }
        }
    }
    Row {
        y:parent.height-122;spacing:32
        Tag {color:win.cool;text:plot.density?"Плотность  f(x) = 2x":"Функция  exp(x)"}
        Tag {color:win.hot;text:plot.density?"Распределение  F(x) = x²":"Многочлен  Pₙ(x)"}
        Tag {color:win.gold;text:plot.density?"Площадь на [a, b]":"Точка сравнения"}
    }
    Row {
        y:parent.height-90;spacing:12
        Scrub {width:120;slider:plot.density?left:order;label:plot.density?"a = "+plot.a.toFixed(2):"n = "+plot.degree}
        Slider {id:order;visible:!plot.density;from:0;to:12;value:3;stepSize:1;snapMode:Slider.SnapAlways
            width:plot.width/2-145;height:40;onValueChanged:chart.requestPaint()}
        Slider {id:left;visible:plot.density;from:0;to:right.value;value:0.25;stepSize:0.01
            width:plot.width/2-145;height:40;onValueChanged:chart.requestPaint()}
        Scrub {width:120;slider:right;label:plot.density?"b = "+plot.b.toFixed(2):"x = "+plot.xValue.toFixed(2)}
        Slider {id:right;from:plot.density?left.value:-2;to:plot.density?1:2;value:plot.density?0.8:1.5
            width:plot.width/2-145;height:40;stepSize:0.01;onValueChanged:chart.requestPaint()}
    }
    T {
        y:parent.height-42;width:parent.width;height:36;color:win.gold
        text:plot.density?
            "P(a < X < b) = b² − a² = "+(plot.b*plot.b-plot.a*plot.a).toFixed(4):
            "exp(x) = "+Math.exp(plot.xValue).toFixed(5)+"     Pₙ(x) = "+plot.approx.toFixed(5)+
            "     |Ошибка| = "+Math.abs(Math.exp(plot.xValue)-plot.approx).toFixed(5)
    }
}
