'use strict';

P.journalDate = (value=new Date()) => {
  const day=new Date(value);
  return [day.getFullYear(),String(day.getMonth()+1).padStart(2,'0'),String(day.getDate()).padStart(2,'0')].join('-');
};
P.validJournalDate = value => /^\d{4}-\d{2}-\d{2}$/.test(value||'')&&P.journalDate(value+'T12:00:00')===value;
const journalDay = value => new Date(value+'T12:00:00');
const shiftDay = (value,amount) => {
  const date=journalDay(value);date.setDate(date.getDate()+amount);return P.journalDate(date);
};
const weekStart = value => shiftDay(value,-(journalDay(value).getDay()+6)%7);
const journalNumber = value => typeof value==='string'&&!value.trim()?null:Number(String(value).replace(',','.'));
P.workCoefficient = value => {
  const density=journalNumber(value),factors=[0,.5,.8,1,1.4,2];
  if(!Number.isFinite(density)||density<1||density>5)return null;
  const lower=Math.floor(density);
  return lower===5?2:factors[lower]+(density-lower)*(factors[lower+1]-factors[lower]);
};
const productive = session => ['study','work','manual'].includes(session.kind);
P.workScore = session => {
  const coefficient=P.workCoefficient(session.density);
  return productive(session)&&coefficient!==null?session.seconds/60*coefficient:null;
};
const scoreText = value => value===null?'—':value.toLocaleString('ru-RU',{maximumFractionDigits:2});
const densityText = value => String(value).replace('.',',');
P.labels.manual='Вручную';
const dayRecord = day => P.state.journal.days[day]||{sleep:'',progress:'',bedtime:'',wake:'',tasks:[],text:''};
const mutableDay = day => P.state.journal.days[day] ||= dayRecord(day);
const weekRecord = day => P.state.journal.weeks[weekStart(day)]||{text:''};
const daySessions = day => P.state.sessions.filter(session=>productive(session)&&(session.journalDate||P.journalDate(session.startedAt||session.at))===day);
const journalScore = day => daySessions(day).reduce((sum,session)=>sum+(P.workScore(session)||0),0);
const sourceText = session => session.kind==='manual'?'Добавлено вручную':P.labels[session.kind];

function journalTasks(day){
  return diaryList(dayRecord(day).tasks,'day',day);
}
P.initJournal = () => {
  P.state.journal ||= {days:{},weeks:{},template:[]};
  P.state.journal.template ||= [];
  P.diaryAdds=P.state.diaryDrafts||{};
  P.state.diaryDrafts=P.diaryAdds;
};
function diaryList(items,scope,day=''){
  return '<div class="diary-task-list" data-diary-list data-diary-scope="'+scope+'" data-day="'+day+'">'+items.map(task=>
    '<div class="diary-task'+(task.kind==='separator'?' diary-separator':'')+'" data-diary-item="'+task.id+'">'+
    (task.kind==='separator'?'<hr aria-label="Разделитель">':
      (scope==='day'?P.button(P.icon('check'),'diary-task-toggle',task.id,'diary-task-check','aria-label="Отметить задачу" aria-pressed="'+task.done+'"'):'')+
      P.button(P.esc(task.title),'diary-task-edit',task.id,'diary-task-title'))+'</div>').join('')+'</div>';
}
function diaryAdd(scope,day=''){
  const key=scope+':'+day,open=Object.hasOwn(P.diaryAdds,key);
  return '<div class="diary-add" data-diary-scope="'+scope+'" data-day="'+day+'">'+
    P.button(P.icon('plus')+'<span>Добавить задачу</span>','diary-task-new','','quiet diary-add-button',open?'hidden':'')+
    (scope==='day'?P.button(P.icon('plus')+'<span>Добавить разделитель</span>','diary-separator-add','','quiet diary-add-button diary-add-separator'):'')+
    (open?'<form data-form="diary-task" class="diary-task-new">'+P.icon('plus')+'<input name="title" required maxlength="500" aria-label="Новая задача" placeholder="Название задачи" autocomplete="off" value="'+P.esc(P.diaryAdds[key])+'"></form>':'')+'</div>';
}
function diaryItems(element){
  const root=element.closest('[data-diary-scope]');
  return root?.dataset.diaryScope==='template'?P.state.journal.template:mutableDay(root?.dataset.day||P.route.day).tasks;
}
function renderDiaryList(list){
  const scope=list.dataset.diaryScope,day=list.dataset.day;
  list.outerHTML=diaryList(diaryItems(list),scope,day);
}
function calendar(day){
  const month=P.calendarMonth||day.slice(0,7),first=month+'-01',date=journalDay(first);
  const start=shiftDay(first,-(date.getDay()+6)%7),today=P.journalDate();
  const weekly=P.route.period==='week',selectedWeek=weekStart(day);
  const dayButton=i=>{
    const value=shiftDay(start,i),record=dayRecord(value),hasNote=record.text.trim()||record.tasks.length||daySessions(value).length;
    return P.button('<span>'+journalDay(value).getDate()+'</span>'+(hasNote?'<i></i>':''),'journal-day',value,
      'calendar-day'+(value.slice(0,7)!==month?' outside':'')+(!weekly&&value===day?' selected':'')+(value===today?' today':''),
      'aria-label="'+journalDay(value).toLocaleDateString('ru-RU',{day:'numeric',month:'long',year:'numeric'})+'"'+(!weekly&&value===day?' aria-current="date"':''));
  };
  const days=Array.from({length:6},(_,row)=>{
    const index=row*7,selected=weekly&&shiftDay(start,index)===selectedWeek;
    return '<div class="calendar-week'+(selected?' selected-week':'')+'">'+
      Array.from({length:7},(_,column)=>dayButton(index+column)).join('')+'</div>';
  }).join('');
  return '<aside class="glass diary-calendar"><div class="row between calendar-head">'+
    P.button(P.icon('back'),'journal-month',-1,'quiet icon-only','aria-label="Предыдущий месяц"')+
    '<strong>'+date.toLocaleDateString('ru-RU',{month:'long',year:'numeric'})+'</strong>'+
    P.button(P.icon('next'),'journal-month',1,'quiet icon-only','aria-label="Следующий месяц"')+'</div>'+
    '<div class="calendar-grid"><div class="calendar-weekdays">'+['Пн','Вт','Ср','Чт','Пт','Сб','Вс'].map(d=>'<span>'+d+'</span>').join('')+'</div>'+days+'</div>'+
    P.button('Сегодня','journal-today','','quiet calendar-today')+'</aside>';
}
const copyIcon=()=>'<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/></svg>';
function worklog(day){
  const sessions=daySessions(day);
  return '<section class="diary-worklog surface"><div class="row between"><h2>Worklog</h2><div class="diary-score numeric"><strong data-day-score>'+scoreText(journalScore(day))+'</strong><span>WS</span></div></div>'+
    '<div class="worklog-chips">'+sessions.map(session=>P.button(
      '<span class="numeric">'+scoreText(session.seconds/60)+'<small> мин</small><i>×</i>'+densityText(session.density??'—')+'</span>'+
      '<span class="worklog-source">'+P.esc(session.label||sourceText(session))+'</span>',
      'journal-session',session.id,'worklog-chip','title="'+P.esc(sourceText(session))+'"'
    )).join('')+P.button(P.icon('plus'),'journal-session','','worklog-add icon-only quiet','aria-label="Добавить сессию"')+'</div></section>';
}
function rating(label,key,value){
  return '<label class="field diary-rating">'+label+'<select data-day-field="'+key+'"><option value="">—</option>'+
    [1,2,3,4,5].map(n=>'<option value="'+n+'" '+(Number(value)===n?'selected':'')+'>'+n+'</option>').join('')+'</select></label>';
}
P.views.journal = route => {
  const {day,period}=route,weekly=period==='week',start=weekStart(day),end=shiftDay(start,6),record=weekly?weekRecord(day):dayRecord(day);
  if(P.calendarDay!==day){P.calendarDay=day;P.calendarMonth=day.slice(0,7);}
  const format=date=>journalDay(date).toLocaleDateString('ru-RU',{day:'numeric',month:'long'});
  const title=weekly?format(start)+' — '+format(end):format(day);
  const editor='<section class="surface diary-writing"><h2>'+(weekly?'Запись недели':'Размышления')+'</h2>'+
    '<textarea class="diary-text" data-journal-text data-day="'+day+'" data-period="'+period+'" aria-label="'+(weekly?'Запись недели':'Размышления')+'" placeholder="'+
    (weekly?'Что хочется сохранить об этой неделе…':'Мысли, наблюдения, то, что хочется записать…')+'">'+P.esc(record.text)+'</textarea></section>';
  return '<section class="page diary-page"><div class="diary-content"><header class="page-head"><div><span class="subtle">'+journalDay(day).getFullYear()+'</span>'+
    '<h1 tabindex="-1">'+title+'</h1><span class="subtle">'+(weekly?'':journalDay(day).toLocaleDateString('ru-RU',{weekday:'long'}))+'</span></div>'+
    '<div class="diary-navigation"><div class="row">'+P.button(copyIcon(),'journal-copy','','quiet icon-only','aria-label="'+(weekly?'Копировать неделю':'Копировать день')+'" title="'+(weekly?'Копировать неделю':'Копировать день')+'"')+
    '<div class="segmented">'+['day','week'].map(p=>P.link(p==='day'?'День':'Неделя',P.path('journal',p,day),p===period?'diary-period-active':'')).join('')+
    '</div></div><div class="row">'+P.button(P.icon('back'),'journal-step',weekly?-7:-1,'quiet icon-only','aria-label="Предыдущий период"')+
    P.button(P.icon('next'),'journal-step',weekly?7:1,'quiet icon-only','aria-label="Следующий период"')+'</div></div></header>'+
    (weekly?editor:'<section class="glass diary-metrics">'+rating('Сон','sleep',record.sleep)+
    '<div class="diary-sleep-times"><label class="field">Отбой<input type="time" data-day-field="bedtime" value="'+record.bedtime+'"></label>'+
    '<span class="subtle">—</span><label class="field">Подъём<input type="time" data-day-field="wake" value="'+record.wake+'"></label></div>'+
    rating('Прогресс','progress',record.progress)+'</section>'+worklog(day)+
    '<section class="surface diary-tasks"><div class="row between"><h2>Задачи дня</h2>'+P.button('Шаблон','diary-template','','quiet small')+'</div>'+journalTasks(day)+
    diaryAdd('day',day)+'</section>'+editor)+'</div>'+calendar(day)+'</section>';
};
function goJournal(day){P.calendarMonth=day.slice(0,7);P.go(P.path('journal',P.route.period,day));}
P.actions['journal-day'] = goJournal;
P.actions['journal-step'] = amount => goJournal(shiftDay(P.route.day,Number(amount)));
P.actions['journal-today'] = () => {
  const today=P.journalDate();P.calendarMonth=today.slice(0,7);
  if(P.route.day===today)P.refresh();else goJournal(today);
};
P.actions['journal-month'] = amount => {
  const date=journalDay((P.calendarMonth||P.route.day.slice(0,7))+'-01');date.setMonth(date.getMonth()+Number(amount));
  P.calendarMonth=P.journalDate(date).slice(0,7);P.refresh();
};
P.actions['diary-task-new'] = (_,button) => {
  const root=button.parentElement;
  if(root.querySelector('input'))return;
  P.diaryAdds[root.dataset.diaryScope+':'+root.dataset.day]='';
  const form=document.createElement('form');form.dataset.form='diary-task';form.className='diary-task-new';
  form.innerHTML=P.icon('plus')+'<input name="title" required maxlength="500" aria-label="Новая задача" placeholder="Название задачи" autocomplete="off">';
  button.hidden=true;root.append(form);const input=form.elements.title;input.focus();
};
document.addEventListener('keydown',event=>{
  const form=event.target.closest('.diary-add [data-form="diary-task"]');
  if(!form||event.key!=='Escape')return;
  event.preventDefault();event.stopImmediatePropagation();
  const root=form.parentElement;delete P.diaryAdds[root.dataset.diaryScope+':'+root.dataset.day];
  form.dataset.closing='true';
  const button=root.querySelector('[data-action="diary-task-new"]');form.remove();button.hidden=false;button.focus();
});
document.addEventListener('focusout',event=>{
  const input=event.target,form=input.closest?.('.diary-add [data-form="diary-task"]');
  if(!form||form.dataset.closing||input.value.trim())return;
  const root=form.parentElement;delete P.diaryAdds[root.dataset.diaryScope+':'+root.dataset.day];
  form.remove();root.querySelector('[data-action="diary-task-new"]').hidden=false;
});
P.forms['diary-task'] = ({title},form) => {
  title=title.trim();if(!title)return;
  const root=form.parentElement;
  diaryItems(root).push({id:P.uid(),title,done:false});P.save();
  P.diaryAdds[root.dataset.diaryScope+':'+root.dataset.day]='';
  const list=root.parentElement.querySelector('[data-diary-list]');renderDiaryList(list);
  // Keep the empty input focused so another task only needs typing and Enter.
  form.elements.title.value='';form.elements.title.focus();
};
P.actions['diary-task-edit'] = (id,button) => {
  const task=diaryItems(button).find(t=>t.id===id);if(!task)return;
  const input=document.createElement('input');input.className='diary-task-edit';input.value=task.title;input.maxLength=500;input.ariaLabel='Название задачи';
  let cancelled=false,finished=false;
  const finish=()=>{
    if(finished)return;finished=true;
    if(!cancelled&&input.value.trim()){task.title=input.value.trim();P.save();}
    button.textContent=task.title;input.replaceWith(button);
  };
  button.replaceWith(input);input.focus();input.select();
  input.addEventListener('blur',finish);
  input.addEventListener('keydown',event=>{
    if(event.key==='Enter'||event.key==='Escape'){event.preventDefault();event.stopPropagation();cancelled=event.key==='Escape';finish();button.focus();}
  });
};
P.actions['diary-task-toggle'] = (id,button) => {
  const task=diaryItems(button).find(t=>t.id===id);
  if(task){task.done=!task.done;button.setAttribute('aria-pressed',String(task.done));P.save();}
};
function deleteDiaryItem(id,list){
  const items=diaryItems(list),index=items.findIndex(t=>t.id===id);if(index<0)return;
  const [task]=items.splice(index,1),scope=list.dataset.diaryScope,day=list.dataset.day;
  P.save();renderDiaryList(list);
  P.offerUndo(task.kind==='separator'?'Разделитель удалён':'Задача удалена',()=>{
    if(items.some(t=>t.id===task.id))return;
    items.splice(Math.min(index,items.length),0,task);P.save();
    const visible=[...document.querySelectorAll('[data-diary-list]')].find(el=>el.dataset.diaryScope===scope&&el.dataset.day===day);
    if(visible)renderDiaryList(visible);
  });
}
P.actions['diary-template'] = () => {
  P.dialog('Шаблон задач дня','<div class="diary-template">'+diaryList(P.state.journal.template,'template')+diaryAdd('template')+
    '<div class="row diary-template-footer">'+P.button(P.icon('plus')+'Разделитель','diary-separator-add','','quiet small')+
    P.button('Применить к этому дню','diary-template-apply','','primary')+'</div></div>');
};
P.actions['diary-template-apply'] = () => {
  const tasks=mutableDay(P.route.day).tasks,existing=new Set(tasks.map(t=>t.templateId));let added=0;
  for(const source of P.state.journal.template){
    if(existing.has(source.id))continue;
    tasks.push({...source,id:P.uid(),templateId:source.id,done:false});added++;
  }
  P.save();P.closeDialog();P.refresh();
  if(!added&&P.state.journal.template.length)P.notify('Шаблон уже добавлен');
};
P.actions['diary-separator-add'] = (_,button) => {
  const list=button.closest('.diary-template, .diary-tasks').querySelector('[data-diary-list]');
  diaryItems(list).push({id:P.uid(),kind:'separator'});P.save();renderDiaryList(list);
};
let diaryMenu=null;
function closeDiaryMenu(){diaryMenu?.remove();diaryMenu=null;}
document.addEventListener('contextmenu',event=>{
  const list=event.target.closest('[data-diary-list]');
  if(!list||event.target.closest('input,textarea'))return;
  event.preventDefault();closeDiaryMenu();
  const row=event.target.closest('[data-diary-item]'),id=row?.dataset.diaryItem;
  diaryMenu=document.createElement('div');diaryMenu.className='diary-context popup-list';diaryMenu.setAttribute('role','menu');
  const add=(label,handler,danger=false)=>{
    const button=document.createElement('button');button.className='button quiet'+(danger?' danger':'');button.type='button';button.role='menuitem';button.textContent=label;
    button.addEventListener('click',()=>{closeDiaryMenu();handler();});diaryMenu.append(button);
  };
  if(row&&!row.classList.contains('diary-separator'))add('Редактировать',()=>row.querySelector('[data-action="diary-task-edit"]').click());
  add(row?'Разделитель после':'Добавить разделитель',()=>{
    const items=diaryItems(list),index=id?items.findIndex(t=>t.id===id)+1:items.length;
    items.splice(index,0,{id:P.uid(),kind:'separator'});P.save();renderDiaryList(list);
  });
  if(id)add('Удалить',()=>deleteDiaryItem(id,list),true);
  document.body.append(diaryMenu);
  const box=diaryMenu.getBoundingClientRect();
  diaryMenu.style.left=Math.max(8,Math.min(event.clientX,innerWidth-box.width-8))+'px';
  diaryMenu.style.top=Math.max(8,Math.min(event.clientY,innerHeight-box.height-8))+'px';
  diaryMenu.querySelector('button').focus({preventScroll:true});
});
document.addEventListener('pointerdown',event=>{if(diaryMenu&&!diaryMenu.contains(event.target))closeDiaryMenu();});
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&diaryMenu){event.preventDefault();event.stopImmediatePropagation();closeDiaryMenu();}},true);
window.addEventListener('scroll',closeDiaryMenu,true);

// Drag the row itself. Text fields keep their normal selection and context menu.
let diaryDrag=null,blockDiaryClick=false;
document.addEventListener('pointerdown',event=>{
  if(event.button!==0||event.target.closest('input,textarea,[data-action="diary-task-toggle"]'))return;
  const row=event.target.closest('[data-diary-item]');if(!row)return;
  diaryDrag={row,list:row.parentElement,x:event.clientX,y:event.clientY,pointer:event.pointerId,started:false};
});
document.addEventListener('pointermove',event=>{
  const drag=diaryDrag;if(!drag||drag.pointer!==event.pointerId)return;
  if(!drag.started){
    if(Math.hypot(event.clientX-drag.x,event.clientY-drag.y)<7)return;
    drag.started=true;blockDiaryClick=true;
    const box=drag.row.getBoundingClientRect();drag.offset=drag.y-box.top;
    drag.original=[...drag.list.children].map(row=>row.dataset.diaryItem);
    drag.ghost=drag.row.cloneNode(true);drag.ghost.classList.add('diary-drag-ghost');
    Object.assign(drag.ghost.style,{left:box.left+'px',width:box.width+'px',top:box.top+'px'});document.body.append(drag.ghost);
    drag.row.classList.add('diary-drag-slot');document.body.classList.add('diary-dragging');
    if(event.isTrusted)drag.row.setPointerCapture?.(event.pointerId);
  }
  event.preventDefault();drag.ghost.style.top=(event.clientY-drag.offset)+'px';
  const siblings=[...drag.list.querySelectorAll('[data-diary-item]')].filter(row=>row!==drag.row);
  const before=siblings.find(row=>{const box=row.getBoundingClientRect();return event.clientY<box.top+box.height/2;})||null;
  if(drag.row.nextElementSibling===before)return;
  const oldPositions=new Map(siblings.map(row=>[row,row.getBoundingClientRect().top]));
  for(const row of siblings)row.getAnimations().forEach(animation=>animation.cancel());
  drag.list.insertBefore(drag.row,before);
  if(!matchMedia('(prefers-reduced-motion: reduce)').matches)for(const row of siblings){
    const dy=oldPositions.get(row)-row.getBoundingClientRect().top;
    if(dy)row.animate([{transform:'translateY('+dy+'px)'},{transform:'translateY(0)'}],{duration:160,easing:'ease-out'});
  }
});
function finishDiaryDrag(cancel=false){
  const drag=diaryDrag;diaryDrag=null;if(!drag?.started)return;
  drag.ghost.remove();drag.row.classList.remove('diary-drag-slot');document.body.classList.remove('diary-dragging');
  const items=diaryItems(drag.list),byId=new Map(items.map(item=>[item.id,item]));
  const order=cancel?drag.original:[...drag.list.children].map(row=>row.dataset.diaryItem);
  items.splice(0,items.length,...order.map(id=>byId.get(id)));P.save();
  if(cancel)renderDiaryList(drag.list);
  setTimeout(()=>{blockDiaryClick=false;},0);
}
document.addEventListener('pointerup',()=>finishDiaryDrag());
document.addEventListener('pointercancel',()=>finishDiaryDrag(true));
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&diaryDrag?.started){event.preventDefault();event.stopImmediatePropagation();finishDiaryDrag(true);}},true);
document.addEventListener('click',event=>{if(blockDiaryClick){event.preventDefault();event.stopImmediatePropagation();}},true);
document.addEventListener('input',event=>{
  const input=event.target;
  if(input.matches('[data-day-field]'))mutableDay(P.route.day)[input.dataset.dayField]=input.value;
  else if(input.matches('.diary-add [data-form="diary-task"] input')){
    const root=input.closest('.diary-add');P.diaryAdds[root.dataset.diaryScope+':'+root.dataset.day]=input.value;return;
  }
  else if(input.matches('[data-journal-text]')){
    const day=input.dataset.day;
    const record=input.dataset.period==='week'?(P.state.journal.weeks[weekStart(day)] ||= {text:''}):mutableDay(day);
    record.text=input.value;growDiaryText(input);
  }else return;
  P.save();
});
function growDiaryText(input){input.style.height='auto';input.style.height=Math.max(220,input.scrollHeight)+'px';}
// Size restored notes as well as notes currently being typed.
new MutationObserver(records=>{
  for(const record of records)for(const node of record.addedNodes){
    if(node.nodeType!==1)continue;
    if(node.matches('[data-journal-text]'))growDiaryText(node);
    node.querySelectorAll('[data-journal-text]').forEach(growDiaryText);
  }
}).observe(document.getElementById('app'),{childList:true,subtree:true});
P.journalMarkdown = (day,period='day') => {
  const daily=date=>{
    const record=dayRecord(date),sessions=daySessions(date);
    const lines=['# '+journalDay(date).toLocaleDateString('ru-RU',{day:'numeric',month:'long',year:'numeric'}),'',
      'Сон: '+(record.sleep||'—')+'/5 · Отбой: '+(record.bedtime||'—')+' · Подъём: '+(record.wake||'—'),
      'Прогресс: '+(record.progress||'—')+'/5','','## Worklog'];
    for(const session of sessions)lines.push('- '+(session.label||sourceText(session))+': '+scoreText(session.seconds/60)+' мин × '+densityText(session.density??'—')+' · '+scoreText(P.workScore(session))+' WS');
    lines.push('','**WorkScore: '+scoreText(journalScore(date))+'**','','## Задачи дня');
    for(const task of record.tasks)lines.push(task.kind==='separator'?'\n---\n':'- ['+(task.done?'x':' ')+'] '+task.title);
    lines.push('','## Размышления','',record.text);return lines.join('\n');
  };
  if(period!=='week')return daily(day);
  const start=weekStart(day),end=shiftDay(start,6);
  return '# Неделя '+start+' — '+end+'\n\n'+Array.from({length:7},(_,i)=>daily(shiftDay(start,i)).replace(/^# /,'## ').replace(/^## (Worklog|Задачи дня|Размышления)$/gm,'### $1')).join('\n\n---\n\n')+'\n\n## Запись недели\n\n'+weekRecord(day).text;
};
P.actions['journal-copy'] = async (_,button) => {
  const text=P.journalMarkdown(P.route.day,P.route.period);
  try{
    try{await P.native('copy-text',{text});}catch{
      const field=document.createElement('textarea');field.value=text;field.className='diary-clipboard';document.body.append(field);field.select();
      try{if(!document.execCommand('copy'))throw Error('Clipboard unavailable');}finally{field.remove();button.focus({preventScroll:true});}
    }
    if(!button.isConnected)return;
    button.innerHTML=P.icon('check');button.classList.add('copied');button.ariaLabel='Скопировано';
    setTimeout(()=>{if(button.isConnected){button.innerHTML=copyIcon();button.classList.remove('copied');button.ariaLabel=P.route.period==='week'?'Копировать неделю':'Копировать день';}},1600);
  }catch{P.notify('Не удалось скопировать запись.');}
};

function densityField(value=''){
  return '<label class="field">Плотность<input name="density" type="text" inputmode="decimal" placeholder="3" value="'+P.esc(value)+'" autocomplete="off"></label>';
}
function updateScore(form){
  const densityInput=form.elements.density;
  const density=densityInput.value.trim()?journalNumber(densityInput.value):3;
  const coefficient=P.workCoefficient(density);
  densityInput.setCustomValidity(coefficient===null?'Введите плотность от 1 до 5.':'');
  const minutesInput=form.elements.minutes;
  const minutes=minutesInput?journalNumber(minutesInput.value):Number(form.dataset.seconds)/60;
  if(minutesInput)minutesInput.setCustomValidity(!Number.isFinite(minutes)||minutes<=0?'Введите время больше нуля.':'');
  form.querySelector('[data-score-preview]').textContent=scoreText(coefficient===null||!Number.isFinite(minutes)||minutes<=0?null:minutes*coefficient);
  return {density,minutes};
}
P.actions['journal-session'] = id => {
  const session=P.state.sessions.find(session=>session.id===id);
  if(id&&!session)return;
  const day=session?.journalDate||P.journalDate(session?.startedAt||session?.at||journalDay(P.route.day));
  P.dialog(session?'Сессия':'Добавить сессию',
    '<form data-form="journal-session" data-value="'+(session?.id||'')+'" data-day="'+day+'" class="stack"><div class="diary-session-fields">'+
    '<label class="field">Минуты<input name="minutes" type="text" inputmode="decimal" required value="'+(session?Number((session.seconds/60).toFixed(4)):'')+'" autofocus></label>'+
    densityField(session?.density??'')+'</div>'+
    '<label class="field">Название<input name="label" maxlength="160" placeholder="Необязательно" value="'+P.esc(session?.label||'')+'"></label>'+
    (session?'<span class="subtle">'+P.esc(sourceText(session))+'</span>':'')+
    '<div class="diary-preview-score"><span>WorkScore</span><strong class="numeric" data-score-preview>—</strong></div>'+
    '<div class="row"><button class="button primary">Сохранить</button>'+(session?P.button('Удалить','journal-session-delete',session.id,'quiet danger'):'')+'</div></form>');
  const form=document.querySelector('form[data-form="journal-session"]');
  form.addEventListener('input',()=>updateScore(form));updateScore(form);
};
P.forms['journal-session'] = (data,form) => {
  const {density,minutes}=updateScore(form),day=form.dataset.day;
  if(!form.reportValidity()||!P.validJournalDate(day))return;
  const session=P.state.sessions.find(session=>session.id===form.dataset.value);
  if(session){
    const seconds=minutes*60;
    if(Math.abs(seconds-session.seconds)>.01&&session.segments)
      session.segments=P.workSegments({...session,task:null,label:'Коррекция времени'},seconds);
    Object.assign(session,{seconds,density,journalDate:day,label:data.label.trim()||P.labels[session.kind]});
  }else P.state.sessions.push({id:P.uid(),kind:'manual',seconds:minutes*60,density,journalDate:day,
    at:journalDay(day).toISOString(),label:data.label.trim()||'Продуктивная деятельность'});
  P.save();P.closeDialog();P.refresh();
};
P.actions['journal-session-delete'] = id => {P.closeDialog();P.actions['delete-session'](id);};

P.sessionSummary = session => {
  const outcome=session.kind==='work'?'Выполнено задач · '+(session.completedTasks||0):
    'Отмечено материалов · '+(session.markedMaterials||0)+' · Проверок · '+(session.checks||0);
  P.dialog('Итог занятия','<p class="muted">'+P.esc(session.label||P.labels[session.kind])+'</p>'+
    '<div class="session-summary-time numeric">'+P.duration(session.seconds)+'</div><p class="subtle">'+outcome+'</p>'+
    '<form class="stack" data-form="session-density" data-value="'+session.id+'" data-seconds="'+session.seconds+'">'+densityField()+
    '<div class="diary-preview-score"><span>WorkScore</span><strong class="numeric" data-score-preview>'+scoreText(P.workScore(session))+'</strong></div>'+
    '<div class="row"><button class="button primary">Готово</button>'+P.link('В журнал',P.path('journal','day',session.journalDate),'quiet')+'</div></form>');
  const form=document.querySelector('form[data-form="session-density"]');
  form.addEventListener('input',()=>{
    const {density}=updateScore(form);
    const current=P.state.sessions.find(s=>s.id===session.id);
    if(current&&form.checkValidity()){current.density=density;P.save();}
  });
};
P.forms['session-density'] = (_,form) => {
  const {density}=updateScore(form);if(!form.reportValidity())return;
  const current=P.state.sessions.find(s=>s.id===form.dataset.value);
  if(current)current.density=density;
  P.save();P.closeDialog();P.refresh();
};

