.pragma library

var models = [
    {title:"Предел последовательности",  symbol:"ε",formula:"|1/n| < ε",max:40,start:12,
     label:function(k){return (k/100).toFixed(2)}, hint:"Для aₙ = 1/n найди первый член в открытой ε-окрестности нуля. Что меняется при уменьшении ε?",
     evaluate:function(k){
         var eps=k/100, n=Math.floor(100/k)+1
         return {values:Array.from({length:50},(_,i)=>1/(i+1)),band:eps,range:1,active:n-1,
                 result:"Все члены с n ≥ "+n+" лежат в окрестности.  1/"+n+" < "+eps}
     }},
    {title:"Геометрический ряд",symbol:"q",formula:"S₂₄ = 1 + q + … + q²³",max:231,start:151,
     label:function(k){return ((k-91)/100).toFixed(2)},hint:"Сравни частичные суммы 1 + q + … + qⁿ при разных знаменателях. Когда у сумм есть конечный предел?",
     evaluate:function(k){
         var q=(k-91)/100, a=Array.from({length:24},(_,i)=>q===1?i+1:(1-Math.pow(q,i+1))/(1-q))
         return {values:a,range:Math.max(...a),band:Math.abs(q)<1?1/(1-q):0,
             result:"S₂₄ = "+a[23].toFixed(3)+(Math.abs(q)<1?"     Предел = "+(1/(1-q)).toFixed(3):"     Ряд расходится")}
     }},
    {title:"Биномиальное распределение",symbol:"p",formula:"X ∼ Bin(20, p)",max:101,start:41,
     label:function(k){return ((k-1)/100).toFixed(2)},hint:"20 независимых испытаний. Меняй вероятность успеха p и следи за положением максимума и разбросом.",
     evaluate:function(k){
         var p=(k-1)/100,c=1,a=[]
         for(var i=0;i<=20;i++){a.push(c*Math.pow(p,i)*Math.pow(1-p,20-i));c*=((20-i)/(i+1))}
         return {values:a,range:Math.max(...a),active:a.indexOf(Math.max(...a)),zero:true,
             result:"E(X) = "+(20*p).toFixed(2)+"     D(X) = "+(20*p*(1-p)).toFixed(2)+"     Максимум при k = "+a.indexOf(Math.max(...a))}
     }},
    {title:"Интегральные суммы",symbol:"n",formula:"Δx = 1/n",max:60,start:10,
     hint:"Площадь под y = x² на отрезке от 0 до 1. Увеличивай число прямоугольников, построенных по правому краю.",
     evaluate:function(k){
         var a=Array.from({length:k},(_,i)=>Math.pow((i+1)/k,2)),s=a.reduce((x,y)=>x+y,0)/k
         return {values:a,range:1,curve:true,result:"Сумма = "+s.toFixed(5)+"     Интеграл = 1/3     Погрешность = "+(s-1/3).toFixed(5)}
     }},
    {title:"Двоичный поиск",symbol:"Шаг",max:5,start:1,
     hint:"Найди число 44 в массиве чётных чисел от 0 до 62. На каждом шаге сравнивай середину с искомым числом.",
     evaluate:function(k){
         var l=0,r=31,m=0,i=0
         for(i=1;i<=k;i++){m=Math.floor((l+r)/2);if(m===22||i===k)break;if(m<22)l=m+1;else r=m-1}
         return {values:Array.from({length:32},(_,j)=>j*2),range:62,active:m,lo:l,hi:r,zero:true,
             result:"Индексы от "+l+" до "+r+"     Середина = "+2*m+(m===22?"     Найдено на шаге "+i:"     Оставь "+(m<22?"правую":"левую")+" половину")}
     }}
]
models.push(
    {title:"Многочлен Тейлора", view:"FunctionPlot.qml", family:"taylor"},
    {title:"Плотность и вероятность", view:"FunctionPlot.qml", family:"density"},
    {title:"Обход бинарного дерева", view:"Traversal.qml"},
    {title:"Указатель и адрес", view:"Pointer.qml"}
)

function taylor(x, degree) {
    let term=1, sum=1
    for (let i=1;i<=degree;i++) {
        term*=x/i
        sum+=term
    }
    return sum
}

function traversal(nodes, order) {
    const steps=[]
    const stack=[]
    function visit(i) {
        steps.push({index:i,path:stack.slice()})
    }
    function walk(i) {
        if (i>=nodes.length || nodes[i]===null) return
        stack.push(nodes[i])
        if (order===0) visit(i)
        walk(2*i+1)
        if (order===1) visit(i)
        walk(2*i+2)
        if (order===2) visit(i)
        stack.pop()
    }
    if (order===3) {
        const queue=[0]
        while (queue.length) {
            const i=queue.shift()
            for (const child of [2*i+1,2*i+2])
                if (child<nodes.length && nodes[child]!==null) queue.push(child)
            steps.push({index:i,path:queue.map(j=>nodes[j])})
        }
    } else walk(0)
    return steps
}

var assignments = {
    "demo-limit": 0,
    "demo-limits-practice": 0,
    "ma-archive-theory-03": 1,
    "ma-archive-theory-11": 1,
    "tv-archive-theory-18": 2,
    "tv-archive-theory-19": 2,
    "tv-archive-theory-26": 2,
    "ma-archive-theory-14": 5,
    "ma-archive-practice-15": 5,
    "tv-archive-theory-41": 6,
    "tv-archive-theory-40": 6,
    "sda-archive-theory-23": 7,
    "sda-archive-practice-24": 7,
    "sda-archive-practice-26": 7,
    "cx-integral": 3,
    "yasp-archive-theory-11": 8
}
function pick(id){
    return assignments[id] ?? -1
}
