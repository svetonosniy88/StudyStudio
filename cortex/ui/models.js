.pragma library

var models = [
    {title:"Предел последовательности", match:/предел.*последовательност/i, symbol:"ε",max:40,start:12,
     label:function(k){return (k/100).toFixed(2)}, hint:"Для aₙ = 1/n найди первый член в открытой ε-окрестности нуля. Что меняется при уменьшении ε?",
     evaluate:function(k){
         var eps=k/100, n=Math.floor(100/k)+1
         return {values:Array.from({length:50},(_,i)=>1/(i+1)),band:eps,range:1,active:n-1,
                 result:"Все члены с n ≥ "+n+" лежат в окрестности.  1/"+n+" < "+eps}
     }},
    {title:"Геометрический ряд",match:/ряд|прогресси/i,symbol:"q",max:24,start:16,
     label:function(k){return ((k-10)/10).toFixed(1)},hint:"Сравни частичные суммы 1 + q + … + qⁿ при разных знаменателях. Когда у сумм есть конечный предел?",
     evaluate:function(k){
         var q=(k-10)/10, a=Array.from({length:24},(_,i)=>q===1?i+1:(1-Math.pow(q,i+1))/(1-q))
         return {values:a,range:Math.max(...a),band:Math.abs(q)<1?1/(1-q):0,
             result:"S₂₄ = "+a[23].toFixed(3)+(Math.abs(q)<1?"     Предел = "+(1/(1-q)).toFixed(3):"     Ряд расходится")}
     }},
    {title:"Биномиальное распределение",match:/вероятност|биномиал|случайн/i,symbol:"p",max:20,start:8,
     label:function(k){return (k/20).toFixed(2)},hint:"20 независимых испытаний. Меняй вероятность успеха p и следи за положением максимума и разбросом.",
     evaluate:function(k){
         var p=k/20,c=1,a=[]
         for(var i=0;i<=20;i++){a.push(c*Math.pow(p,i)*Math.pow(1-p,20-i));c*=((20-i)/(i+1))}
         return {values:a,range:Math.max(...a),active:a.indexOf(Math.max(...a)),zero:true,
             result:"E(X) = "+k+"     D(X) = "+(20*p*(1-p)).toFixed(2)+"     Максимум при k = "+a.indexOf(Math.max(...a))}
     }},
    {title:"Интегральные суммы",match:/интеграл|площад/i,symbol:"n",max:60,start:10,
     hint:"Площадь под y = x² на отрезке от 0 до 1. Увеличивай число прямоугольников, построенных по правому краю.",
     evaluate:function(k){
         var a=Array.from({length:k},(_,i)=>Math.pow((i+1)/k,2)),s=a.reduce((x,y)=>x+y,0)/k
         return {values:a,range:1,curve:true,result:"Сумма = "+s.toFixed(5)+"     Интеграл = 1/3     Погрешность = "+(s-1/3).toFixed(5)}
     }},
    {title:"Двоичный поиск",match:/поиск|массив|алгоритм/i,symbol:"Шаг",max:5,start:1,
     hint:"Найди число 44 в массиве чётных чисел от 0 до 62. На каждом шаге сравнивай середину с искомым числом.",
     evaluate:function(k){
         var l=0,r=31,m=0,i=0
         for(i=1;i<=k;i++){m=Math.floor((l+r)/2);if(m===22||i===k)break;if(m<22)l=m+1;else r=m-1}
         return {values:Array.from({length:32},(_,j)=>j*2),range:62,active:m,lo:l,hi:r,zero:true,
             result:"Индексы от "+l+" до "+r+"     Середина = "+2*m+(m===22?"     Найдено на шаге "+i:"     Оставь "+(m<22?"правую":"левую")+" половину")}
     }}
]
function pick(title){
    return Math.max(0,models.findIndex(m=>m.match.test(title)))
}
