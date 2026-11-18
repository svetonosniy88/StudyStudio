'use strict';
const timerText = (kind,fallback=0) => {
  const slot=P.timer(kind);
  return `<span class="numeric" data-clock="${kind}" data-fallback="${fallback}">${P.clock(kind==='work'?P.elapsed(slot):slot?slot.limit-P.elapsed(slot):fallback,kind==='work')}</span>`;
};


P.task = id => P.state.tasks.find(t=>t.id===id);
P.workSegments = (slot,total=P.elapsed(slot)) => {
  let remaining=total;
  const segments=[];
  for(const segment of slot.segments||[]){
    const seconds=Math.min(segment.seconds,remaining);
    if(seconds>0)segments.push({...segment,seconds});
    remaining-=seconds;
  }
  if(remaining>0)segments.push({task:slot.task||null,label:slot.label||'Свободная работа',seconds:remaining});
  return segments.reduce((result,segment)=>{
    const previous=result.at(-1);
    if(previous&&previous.task===segment.task&&previous.label===segment.label)previous.seconds+=segment.seconds;
    else result.push(segment);
    return result;
  },[]);
};
P.chooseTask = id => {
  const task=P.task(id);
  P.state.selectedTask=task&&!task.done?task.id:null;
  P.save();
};
P.ensureTask = () => {
  const current=P.task(P.state.selectedTask);
  if(current&&!current.done)return current;
  const next=P.state.tasks.find(t=>!t.done);
  P.chooseTask(next?.id);return next;
};
P.views.work = () => {
  const task=P.ensureTask(),slot=P.timer('work'),pending=P.state.tasks.filter(t=>!t.done);
  const title=task?'<button class="task-title" data-action="edit-task" data-value="'+task.id+'">'+P.esc(task.title)+'</button>':'';
  const clock=slot?P.button(timerText('work'),'correct-time','work','big-time work-clock','aria-label="Исправить учтённое время"'):'<div class="big-time">'+timerText('work')+'</div>';
  const controls=slot?P.button(slot.since===null?'Продолжить':'Пауза','toggle-timer','work','primary')+P.button('Завершить интервал','stop-work'):P.button('Начать','start-work','','primary');
  const rows=pending.map(t=>'<div class="task-row">'+P.button(P.esc(t.title),'select-task',t.id,'task-choice','aria-pressed="'+(t.id===task?.id)+'"')+P.button(P.icon('close'),'delete-task',t.id,'icon-only quiet task-delete','aria-label="Удалить задачу"')+'</div>').join('');
  return '<section class="page work-page"><header class="page-head"><h1 tabindex="-1">Свободная работа</h1></header><div class="work-layout"><section class="glass pad work-hero"><h2>'+title+'</h2>'+clock+'<div class="row" style="justify-content:center">'+controls+'</div>'+
    (task?P.button(P.icon('check')+' Завершить задачу','complete-task',task.id,'quiet'):'')+
    '</section><aside class="glass pad work-tasks"><h3>Задачи</h3><form class="form-row" style="margin-top:12px" data-form="task"><label class="field"><input name="title" maxlength="120" required placeholder="Новая задача" aria-label="Новая задача"></label><button class="button primary icon-only" aria-label="Добавить задачу">'+P.icon('plus')+'</button></form><div class="task-list">'+rows+'</div></aside></div></section>';
};
P.forms.task = ({title}) => {
  title=title.trim();if(!title)return;
  P.state.tasks.push({id:P.uid(),title,done:false});
  P.ensureTask();P.save();P.refresh();
};
P.actions['select-task'] = id => {P.chooseTask(id);P.refresh();};
P.removeTask = (id,done) => {
  const task=P.task(id);if(!task||task.done)return;
  const index=P.state.tasks.indexOf(task),active=(P.state.selectedTask)===id;
  const previous={...task};
  if(done){task.done=true;task.completedAt=new Date().toISOString();}
  else P.state.tasks.splice(index,1);
  if(active){
    const following=P.state.tasks.slice(done?index+1:index).find(t=>!t.done)||P.state.tasks.find(t=>!t.done);
    P.chooseTask(following?.id);
  }
  const next=P.state.selectedTask;
  P.save();P.refresh();
  P.notify(done?'Задача выполнена':'Задача удалена');
  P.undoTask=()=>{
    const existing=P.task(id);
    if(existing){Object.assign(existing,previous);if(!previous.completedAt)delete existing.completedAt;}
    else P.state.tasks.splice(Math.min(index,P.state.tasks.length),0,previous);
    if(active&&P.state.selectedTask===next)P.chooseTask(id);
    P.save();P.refresh();
  };
  P.$('notification').insertAdjacentHTML('beforeend',P.button('Отмена','undo-task','','quiet small'));
  clearTimeout(P.noticeTimeout);
  P.noticeTimeout=setTimeout(()=>{P.$('notification').replaceChildren();P.undoTask=null;},8000);
};
P.actions['complete-task'] = (id,button) => {P.success(button);P.removeTask(id,true);};
P.actions['delete-task'] = id => P.removeTask(id,false);
P.actions['undo-task'] = () => {const undo=P.undoTask;P.undoTask=null;clearTimeout(P.noticeTimeout);P.$('notification').replaceChildren();undo?.();};
P.actions['reopen-task'] = id => {const task=P.task(id);if(!task)return;task.done=false;delete task.completedAt;P.ensureTask();P.save();P.refresh();};
P.actions['edit-task'] = (id,button) => {
  const task=P.task(id);if(!task)return;
  const form=document.createElement('form');form.className='task-edit';form.dataset.form='rename-task';form.dataset.value=id;
  form.innerHTML='<input name="title" aria-label="Название задачи" maxlength="120" required value="'+P.esc(task.title)+'"><button class="button quiet icon-only" aria-label="Сохранить">'+P.icon('check')+'</button>';
  button.replaceWith(form);form.querySelector('input').focus();form.querySelector('input').select();
  form.addEventListener('keydown',event=>{if(event.key==='Escape'){event.stopPropagation();P.refresh();}});
};
P.forms['rename-task'] = ({title},form) => {
  const task=P.task(form.dataset.value);if(!task||!title.trim())return;
  task.title=title.trim();
  P.save();P.refresh();
};

// A click selects the task. Only mouse movement while pressed starts a reorder.
let taskDrag, suppressTaskClick = false;

function drawTaskDrag(scroll=true){
  const drag = taskDrag;
  if(!drag?.preview) return;
  drag.frame = 0;
  if(!drag.row.isConnected){
    stopTaskDrag();
    return;
  }
  drag.preview.style.top = Math.max(0,Math.min(innerHeight-drag.preview.offsetHeight,drag.y-drag.grabY))+'px';
  drag.marker?.classList.remove('task-drop-before','task-drop-after');
  drag.marker = null;
  const bounds = drag.list.getBoundingClientRect();
  if(drag.x<bounds.left-32||drag.x>bounds.right+32) return;

  const targets = Array.from(drag.list.children).filter(row=>row!==drag.row);
  const before = targets.find(row=>{
    const rect = row.getBoundingClientRect();
    return drag.y<rect.top+rect.height/2;
  });
  drag.marker = before||targets.at(-1);
  drag.before = before?.querySelector('.task-choice').dataset.value;
  drag.marker?.classList.add(before?'task-drop-before':'task-drop-after');

  const edge = 72;
  const speed = drag.y<edge ? -Math.min(18,(edge-drag.y)/4)
    : drag.y>innerHeight-edge ? Math.min(18,(drag.y-innerHeight+edge)/4) : 0;
  if(scroll&&((speed<0&&bounds.top<0)||(speed>0&&bounds.bottom>innerHeight))){
    const oldTop = window.scrollY;
    window.scrollBy(0,speed);
    if(window.scrollY!==oldTop) drag.frame = requestAnimationFrame(()=>drawTaskDrag());
  }
}

function stopTaskDrag(commit=false){
  const drag = taskDrag;
  taskDrag = null;
  if(!drag?.preview) return;
  cancelAnimationFrame(drag.frame);
  drag.marker?.classList.remove('task-drop-before','task-drop-after');
  drag.row.classList.remove('task-drag-source');
  drag.preview.remove();
  document.body.classList.remove('task-drag-active');
  if(drag.button.hasPointerCapture(drag.pointer)) drag.button.releasePointerCapture(drag.pointer);
  if(!commit||!drag.marker||!drag.row.isConnected) return;

  const pending = P.state.tasks.filter(task=>!task.done);
  const from = pending.findIndex(task=>task.id===drag.button.dataset.value);
  if(from<0) return;
  const [moved] = pending.splice(from,1);
  const to = drag.before ? pending.findIndex(task=>task.id===drag.before) : pending.length;
  if(to<0||to===from) return;
  pending.splice(to,0,moved);
  let index = 0;
  P.state.tasks = P.state.tasks.map(task=>task.done?task:pending[index++]);
  P.refresh();
}

document.addEventListener('pointerdown',event=>{
  suppressTaskClick = false;
  const button = event.target.closest('.task-list .task-choice');
  if(!button||event.pointerType!=='mouse'||event.button!==0) return;
  const row = button.closest('.task-row');
  if(row.parentElement.children.length<2) return;
  taskDrag = {button,row,list:row.parentElement,pointer:event.pointerId,startX:event.clientX,startY:event.clientY};
},true);

document.addEventListener('pointermove',event=>{
  const drag = taskDrag;
  if(!drag||drag.pointer!==event.pointerId) return;
  if(!(event.buttons&1)||!drag.row.isConnected){
    stopTaskDrag();
    return;
  }
  drag.x = event.clientX;
  drag.y = event.clientY;
  if(!drag.preview){
    if(Math.hypot(drag.x-drag.startX,drag.y-drag.startY)<6) return;
    const box = drag.button.getBoundingClientRect();
    drag.grabY = drag.startY-box.top;
    drag.preview = document.createElement('div');
    drag.preview.className = 'button task-choice task-drag-preview';
    drag.preview.setAttribute('aria-hidden','true');
    drag.preview.textContent = drag.button.textContent;
    drag.preview.style.left = box.left+'px';
    drag.preview.style.width = box.width+'px';
    drag.preview.style.minHeight = box.height+'px';
    document.body.append(drag.preview);
    drag.row.classList.add('task-drag-source');
    document.body.classList.add('task-drag-active');
    drag.button.setPointerCapture(drag.pointer);
    suppressTaskClick = true;
  }
  if(!drag.frame) drag.frame = requestAnimationFrame(()=>drawTaskDrag());
},true);

document.addEventListener('pointerup',event=>{
  const drag = taskDrag;
  if(!drag||drag.pointer!==event.pointerId) return;
  if(drag.preview){
    cancelAnimationFrame(drag.frame);
    drag.x = event.clientX;
    drag.y = event.clientY;
    drawTaskDrag(false);
  }
  stopTaskDrag(true);
},true);
document.addEventListener('pointercancel',event=>{
  if(taskDrag?.pointer===event.pointerId) stopTaskDrag();
},true);
window.addEventListener('blur',()=>stopTaskDrag());
document.addEventListener('keydown',event=>{
  if(event.key==='Escape'&&taskDrag?.preview) stopTaskDrag();
});
document.addEventListener('click',event=>{
  if(!suppressTaskClick||event.detail===0) return;
  suppressTaskClick = false;
  event.preventDefault();
  event.stopImmediatePropagation();
},true);

P.views.meditation = () => {
  const slot=P.timer('meditation');
  const durations=[1,5,10,15,20,30];
  return `<section class="page meditation-page"><div class="glass pad meditation-panel"><h1 tabindex="-1">Медитация</h1>${slot?slot.since===null?'<span class="subtle">Пауза</span>':`${P.breathCue()}`:P.meditationFinished?'<span class="subtle">Сеанс завершён</span>':''}<div class="big-time">${timerText('meditation',P.meditationFinished?0:P.state.meditationMinutes*60)}</div><div class="segmented" aria-label="Длительность медитации">${durations.map(n=>`<button type="button" aria-pressed="${n===P.state.meditationMinutes}" data-action="meditation-duration" data-value="${n}" ${slot?'disabled':''}>${n} мин</button>`).join('')}</div><div class="row">${slot?P.button(slot.since===null?'Продолжить':'Пауза','toggle-timer','meditation','primary')+P.button('Завершить','finish-meditation','','quiet'):P.button('Начать','start-meditation','','primary')}</div></div></section>`;
};
P.actions['meditation-duration'] = value => {if(P.timer('meditation'))return;P.state.meditationMinutes=Number(value);P.meditationFinished=false;P.save();P.refresh();};

P.advice = id => P.state.advice.find(a=>a.id===id);
P.adviceCards = query => {
  const words=query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const groups=new Map();
  for(const advice of P.state.advice){
    const searchable=`${advice.title} ${advice.text} ${advice.category}`.toLowerCase();
    if(!words.every(word=>searchable.includes(word)))continue;
    const key=advice.category.toLocaleLowerCase('ru');
    if(!groups.has(key))groups.set(key,{title:advice.category,cards:[]});
    groups.get(key).cards.push(advice);
  }
  return [...groups.values()].map(({title,cards})=>`<section class="advice-group"><h2>${P.esc(title)}</h2><div class="advice-grid">
    ${cards.map(a=>`<a class="surface pad advice-card" href="${P.path('advice',a.id)}"><h3>${P.esc(a.title)}</h3><p class="muted advice-copy">${P.esc(a.text)}</p></a>`).join('')}
  </div></section>`).join('')||'<div class="surface pad empty">Советов не найдено.</div>';
};
P.views.advice = () => `<section class="page advice-page"><header class="page-head"><h1 tabindex="-1">Советы</h1><div class="advice-tools"><input type="search" id="advice-search" aria-label="Поиск советов" placeholder="Найти совет" value="${P.esc(P.adviceQuery||'')}">${P.button(`${P.icon('plus')} Добавить совет`,'edit-advice','','primary')}</div></header><div class="advice-groups" id="advice-results">${P.adviceCards(P.adviceQuery||'')}</div></section>`;
P.views.adviceDetail = route => {
  const a=P.advice(route.advice);
  return `<div class="layer dialog-layer"><div class="layer-backdrop" data-action="close-route"></div><section class="dialog" style="width:min(690px,100%)" role="dialog" aria-modal="true" aria-label="${P.esc(a.title)}"><div class="row between"><span class="advice-category">${P.esc(a.category)}</span>${P.button(P.icon('close'),'close-route','','quiet icon-only','aria-label="Закрыть совет"')}</div><h2 style="margin-top:14px">${P.esc(a.title)}</h2><p class="prose advice-sheet-copy">${P.esc(a.text)}</p><div class="row">${P.button('Изменить','edit-advice',a.id)}${P.button('Удалить','delete-advice',a.id,'quiet danger')}</div></section></div>`;
};
document.addEventListener('input',event=>{
  if(event.target.id==='advice-search'){P.adviceQuery=event.target.value;P.$('advice-results').innerHTML=P.adviceCards(P.adviceQuery);}
});
P.actions['edit-advice'] = id => {
  const a=P.advice(id);
  const maxLength=Math.max(600,a?.text.length||0);
  P.dialog(a?'Изменить совет':'Новый совет',`<form class="stack" data-form="advice" data-value="${P.esc(id)}"><label class="field">Заголовок<input name="title" required maxlength="120" value="${P.esc(a?.title)}" autofocus></label><label class="field">Тема<input name="category" required maxlength="35" value="${P.esc(a?.category)}"></label><label class="field">Текст<textarea name="text" required maxlength="${maxLength}">${P.esc(a?.text)}</textarea></label><button class="button primary">Сохранить</button></form>`);
};
P.forms.advice = ({title,category,text},form) => {
  if(!title.trim()||!category.trim()||!text.trim())return;
  const existing=P.advice(form.dataset.value), a=existing||{id:P.uid()};
  Object.assign(a,{title:title.trim(),category:category.trim(),text:text.trim()});
  if(!existing) P.state.advice.unshift(a);
  P.save();P.closeDialog();P.refresh({preserveBase:false});if(!existing)P.go(P.path('advice',a.id));
};
P.actions['delete-advice'] = id => P.ask('Удалить совет?','Совет будет удалён из каталога.','Удалить',()=>{P.state.advice=P.state.advice.filter(a=>a.id!==id);P.save();P.go(P.path('advice'),{replace:true});P.refresh({preserveBase:false});});

