'use strict';
const P = {
  actions: {}, forms: {}, views: {},
  modules: [
    ['study', 'Строгий режим'], ['work', 'Свободный режим'], ['journal', 'Журнал'], ['workout', 'Тренировки'],
    ['meditation', 'Медитация'], ['advice', 'Советы'], ['analytics', 'Аналитика'],
  ],
  subjects: [
    {id:'math', title:'Математический анализ', short:'Матанализ', symbol:'∑', color:'#b3d9f2'},
    {id:'prob', title:'Теория вероятностей', short:'Тервер', symbol:'P(A)', color:'#acd6c5'},
    {id:'yasp', title:'Языки и системы программирования', short:'ЯСП', symbol:'{ }', color:'#c9c6e9'},
    {id:'sdia', title:'Структуры данных и алгоритмы', short:'СДиА', symbol:'O(n)', color:'#e8cea8'},
  ],
  grades: ['Правильно','Частично правильно','Неправильно','Не помню'],
  levels: {theory:['Не изучено','Понял','Воспроизвожу'], practice:['Не изучено','Решаю с опорой','Решаю самостоятельно']},
};

P.extra = [
  ['math','series','Числовые ряды','Сходимость числового ряда','Дайте определение сходимости ряда и сформулируйте необходимое условие.','Рядом $\\sum a_n$ называют последовательность частичных сумм $S_N=\\sum_{n=1}^N a_n$. Ряд сходится, когда существует конечный предел $\\lim S_N$.\n\nЕсли ряд сходится, то $a_n=S_n-S_{n-1}\\to0$. Обратное неверно: члены гармонического ряда стремятся к нулю, но его суммы не ограничены.','Условие $a_n\\to0$ позволяет быстро доказать расходимость, если оно нарушено. Для доказательства сходимости обычно нужен ещё один аргумент.','Признак сравнения','1. Сравните $\\sum 1/(n^2+1)$ с подходящим рядом.\n2. Исследуйте $\\sum 1/(2n+1)$.\n3. Придумайте расходящийся ряд, члены которого стремятся к нулю.','Для неотрицательных членов, если $a_n\\le b_n$ начиная с некоторого номера и $\\sum b_n$ сходится, сходится и $\\sum a_n$. Сравните $1/(n^2+4)$ с $1/n^2$.'],
  ['prob','variables','Случайные величины','Математическое ожидание и дисперсия','Определите ожидание и дисперсию дискретной случайной величины.','Для дискретной величины $X$ с возможными значениями $x_i$ и вероятностями $p_i$ математическое ожидание равно $\\mathbb{E}X=\\sum_i x_i p_i$, если сумма абсолютно сходится.\n\nПри конечном втором моменте $\\operatorname{Var}(X)=\\mathbb{E}[(X-\\mathbb{E}X)^2]=\\mathbb{E}X^2-(\\mathbb{E}X)^2$.','Ожидание — среднее с весами вероятностей. Дисперсия учитывает квадрат отклонения: положительные и отрицательные отклонения не сокращают друг друга.','Вычисление моментов','1. Найдите ожидание и дисперсию числа очков на честном кубике.\n2. Найдите ожидание суммы двух бросков.\n3. Сравните дисперсии двух величин с одинаковым ожиданием.','Для бернуллиевской величины $X$ со значениями 0 и 1: $\\mathbb{E}X=p$, $\\mathbb{E}X^2=p$, поэтому дисперсия равна $p(1-p)$.'],
  ['yasp','storage','Память и время жизни объектов','Автоматическая и динамическая длительность хранения','Объясните, чем длительность хранения отличается от времени жизни объекта.','Длительность хранения описывает, сколько времени доступна память объекта. Время жизни — интервал, когда объект данного типа действительно существует в этой памяти.\n\n```cpp\nvoid run() {\n    int local = 7;                 // automatic storage\n    auto owned = std::make_unique<int>(local);\n    // owned destroys the dynamically allocated int\n}\n```\n\nЛокальная переменная без `static` обычно имеет автоматическую длительность хранения. Память для динамического объекта выделяется отдельно.','Указатель и объект, на который он указывает, могут иметь разное время жизни. Не возвращайте указатель или ссылку на уже уничтоженную локальную переменную.','Анализ времени жизни','1. Отметьте момент уничтожения каждого объекта, если функция завершается через `return`.\n2. Найдите висячую ссылку в функции, которая возвращает ссылку на локальную строку.','Вместо возвращения ссылки на локальную строку можно вернуть строку по значению: вызывающий код получает собственный объект.'],
  ['sdia','sort','Сортировка и поиск','Инвариант двоичного поиска','Сформулируйте инвариант двоичного поиска первого элемента не меньше ключа.','Для полуоткрытого отрезка $[l,r)$ сохраняем: индексы до $l$ содержат элементы меньше ключа, а индексы начиная с $r$ — не меньше.\n\n```cpp\nwhile (l < r) {\n    auto m = l + (r - l) / 2;\n    if (a[m] < key) l = m + 1;\n    else r = m;\n}\n```\n\nНа каждом шаге границы сближаются. При $l=r$ возвращаем найденную границу, которая может совпасть с размером массива.','Думайте не о поиске произвольного совпадения, а о разделительной линии между ложными и истинными значениями предиката.','Поиск границы','1. Найдите первый элемент не меньше ключа в массиве с повторами.\n2. По двум границам посчитайте число вхождений ключа.\n3. Проверьте пустой массив и ключ больше всех элементов.','Протрассируйте полуоткрытые границы для массива `[1, 2, 2, 4]` и ключа `2`. Должен получиться индекс 1.'],
];
for (const [subject,id,title,theory,question,main,explanation,practice,tasks,help] of P.extra) {
  MATERIALS.topics.push({id, subject_id:subject, title, position:2});
  const number = 1 + Math.max(0,...MATERIALS.materials.filter(m=>MATERIALS.topics.find(t=>t.id===m.topic_id)?.subject_id===subject).map(m=>m.number));
  MATERIALS.materials.push({id:`${id}-theory`, topic_id:id, kind:'theory', number, title:theory, question, main, explanation});
  MATERIALS.materials.push({id:`${id}-practice`, topic_id:id, kind:'practice', number:2, title:practice, question:practice, main:tasks, explanation:help, requires:[`${id}-theory`]});
}
P.topics = MATERIALS.topics;
P.materials = MATERIALS.materials;
P.subject = id => P.subjects.find(s=>s.id===id);
P.topic = id => P.topics.find(t=>t.id===id);
P.material = id => P.materials.find(m=>m.id===id);
P.owner = m => P.topic(m.topic_id).subject_id;
P.items = id => P.topics.filter(t=>t.subject_id===id).flatMap(t=>P.materials.filter(m=>m.topic_id===t.id));
P.labels = Object.fromEntries(P.modules);
P.labels.home = 'Главная';
P.labels.cards = 'Карточки';

const iconPaths = {
  study:'<path d="M12 6c-3.5-2.5-6-2.5-9-2v14c3-.5 5.5-.5 9 2 3.5-2.5 6-2.5 9-2V4c-3-.5-5.5-.5-9 2v14"/>',
  work:'<circle cx="12" cy="13" r="8"/><path d="M12 9v4l3 2M9 2h6m3 4 1.5-1.5"/>',
  workout:'<path d="M3 9v6m4-9v12m10-12v12m4-9v6M7 12h10"/>',
  meditation:'<path d="M2 15c4-5 7-5 10 0s6 5 10 0M2 10c4-5 7-5 10 0s6 5 10 0"/>',
  advice:'<path d="M6 3h12v18l-6-4-6 4zM9 8h6m-6 4h6"/>',
  analytics:'<path d="M4 3v17h17M8 15l4-5 4 2 5-7"/>',
  back:'<path d="m14 6-6 6 6 6m-6-6h13"/>', next:'<path d="m10 6 6 6-6 6m6-6H3"/>',
  down:'<path d="m6 9 6 6 6-6"/>',
  search:'<circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 4.5 4.5"/>',
  copy:'<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
  cards:'<rect x="6" y="4" width="14" height="16" rx="3"/><path d="M3 8v10a4 4 0 0 0 4 4m3-12h6m-6 4h4"/>',
  close:'<path d="m6 6 12 12M18 6 6 18"/>', plus:'<path d="M12 5v14M5 12h14"/>',
  check:'<path d="m5 12 4 4L19 6"/>', home:'<path d="m3 11 9-8 9 8M5 9v12h14V9M9 21v-7h6v7"/>',
};
iconPaths.journal='<rect x="5" y="3" width="15" height="18" rx="3"/><path d="M9 3v18M12 8h5m-5 4h5m-5 4h3"/>';
iconPaths.manual='<path d="m4 16 11-11 4 4L8 20H4v-4Z"/><path d="m12 8 4 4"/>';
P.icon = name => `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${iconPaths[name]||''}</svg>`;
P.doubleChevron = '<svg class="icon" viewBox="0 0 72 28" aria-hidden="true"><path d="M4 5 36 15 68 5M4 13 36 23 68 13"/></svg>';

P.dateAgo = (days, hours=12) => { const d=new Date(); d.setDate(d.getDate()-days); d.setHours(hours,0,0,0); return d.toISOString(); };
const examples = [
  {id:'close-the-book', category:'Учёба', title:'Воспроизвести, прежде чем перечитать', text:'После первого чтения закрой билет. За две минуты запиши определения и ход доказательства по памяти. Только потом сравни конспект с эталоном.\n\nНачни повторение с конкретного пропущенного шага, а не с начала всего билета.'},
  {id:'one-step', category:'Работа', title:'Начать с видимого результата', text:'Замени «заняться проектом» на действие, у которого есть наблюдаемый результат: «собрать три примера» или «написать первый запрос».\n\nЕсли неясно, с чего начать, запиши, какого решения не хватает. Это уже конкретная задача.'},
  {id:'error-log', category:'Практика', title:'Сохранять причину ошибки', text:'Запиши не только правильный ответ, но и момент, в котором изменил направление: перепутал условие, применил формулу вне её предпосылок или пропустил крайний случай.\n\nПридумай один короткий пример, на котором эта же ошибка сразу станет видна.'},
  {id:'first-set', category:'Тренировки', title:'Сравнивать одинаковые подходы', text:'Записывай вес и повторения сразу после подхода. Если поменял упражнение, технику или темп, коротко отметь это рядом.\n\nПри сравнении оставь только подходы с сопоставимыми условиями: одинаковое название само по себе ещё не делает их равными.'},
  {id:'next-day', category:'Работа', title:'Оставлять точку входа', text:'Перед завершением интервала запиши, на чём остановился и какое первое действие сделаешь при возвращении.\n\nДостаточно одной строки: «Проверить случай пустого входа в тесте чтения». Это избавляет от повторного разгона.'},
];

P.seed = () => {
  const session = (kind,id,days,seconds,label,subject) => ({kind,id,at:P.dateAgo(days),seconds,label,subject});
  const workout = (id,days,weight) => ({id,at:P.dateAgo(days,18),title:'Зал',exercises:[
    {id:'press',title:'Жим лёжа',sets:[{weight,reps:8,note:''},{weight,reps:7,note:''},{weight,reps:6,note:''}]},
    {id:'row',title:'Горизонтальная тяга',sets:[{weight:32.5,reps:12,note:''},{weight:35,reps:10,note:''}]},
  ]});
  return {
    marks:{'demo-limit':{level:1,secured:false},'demo-probability':{level:2,secured:true},'demo-reference':{level:1,secured:false}},
    openTopics:{}, readerTabs:{}, positions:{}, recommendations:{},
    attempts:[{id:'example-check',material:'demo-limit',grade:1,note:'Сформулировать порядок кванторов без подсказки.',at:P.dateAgo(2)}],
    trainer:null, advice:structuredClone(examples), journal:{days:{},weeks:{},template:[]},
    tasks:[{id:'plan',title:'Подготовить черновик проекта',done:false},{id:'sources',title:'Разобрать список источников',done:false},{id:'review',title:'Проверить заметки после встречи',done:true}],
    selectedTask:'plan', workoutId:'workout-now', meditationMinutes:10,
    workouts:[workout('workout-now',0,50),workout('workout-last',4,47.5),workout('workout-older',11,45),workout('workout-old',19,42.5)],
    sessions:[
      session('study','study1',0,2880,'Математический анализ','math'),session('study','study2',2,4980,'Теория вероятностей','prob'),session('study','study3',4,2340,'Языки и системы программирования','yasp'),session('study','study4',9,6000,'Структуры данных и алгоритмы','sdia'),session('study','study5',14,3600,'Математический анализ','math'),
      session('work','work1',1,3120,'Разобрать список источников'),session('work','work2',3,1740,'Подготовить черновик проекта'),session('work','work3',6,2520,'Проверить заметки после встречи'),session('work','work4',16,5400,'Написать конспект'),
      session('meditation','med1',0,600,'Медитация'),session('meditation','med2',2,900,'Медитация'),session('meditation','med3',5,480,'Медитация'),session('meditation','med4',10,1200,'Медитация'),
    ],
    timers:{study:null,work:null,meditation:null}, analytics:{kind:'study',days:7},
  };
};
