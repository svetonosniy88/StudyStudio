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
  if(remaining>0)segments.push({task:slot.task||null,label:slot.label||'Свободный режим',seconds:remaining});
  return segments.reduce((result,segment)=>{
    const previous=result.at(-1);
    if(previous&&previous.task===segment.task&&previous.label===segment.label)previous.seconds+=segment.seconds;
    else result.push(segment);
    return result;
  },[]);
};
P.chooseTask = id => {
  const task=P.task(id), next=task&&!task.done?task:null, slot=P.timer('work');
  if(slot&&slot.task!==(next?.id||null)){
    slot.segments=P.workSegments(slot);
    slot.task=next?.id||null;slot.label=next?.title||'Свободный режим';
  }
  P.state.selectedTask=next?.id||null;P.save();
};
P.ensureTask = () => {
  const current=P.task(P.timer('work')?.task||P.state.selectedTask);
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
  return '<section class="page work-page"><header class="page-head"><h1 tabindex="-1">Свободный режим</h1></header><div class="work-layout"><section class="glass pad work-hero"><h2>'+title+'</h2>'+clock+'<div class="row" style="justify-content:center">'+controls+'</div>'+
    (task?P.button(P.icon('check')+' Завершить задачу','complete-task',task.id,'quiet'):'')+
    '</section><aside class="glass pad work-tasks"><h3>Задачи</h3>'+(P.workTaskAddOpen?
    '<form class="diary-task-new" data-form="task">'+P.icon('plus')+'<input name="title" maxlength="120" required placeholder="Название задачи" aria-label="Новая задача"></form>':
    P.button(P.icon('plus')+'Добавить задачу','work-task-new','','quiet work-add-button'))+'<div class="task-list">'+rows+'</div></aside></div></section>';
};
P.actions['work-task-new'] = () => {
  P.workTaskAddOpen=true;P.refresh();
  document.querySelector('[data-form="task"] input')?.focus();
};
document.addEventListener('keydown',event=>{
  if(event.key==='Escape'&&event.target.closest('[data-form="task"]')){
    event.preventDefault();event.stopImmediatePropagation();P.workTaskAddOpen=false;
    P.refresh();delete P.formDrafts[P.route.base]?.['task:'];
  }
});
P.forms.task = ({title}) => {
  title=title.trim();if(!title)return;
  P.state.tasks.push({id:P.uid(),title,done:false});
  P.ensureTask();P.save();P.refresh();document.querySelector('[data-form="task"] input')?.focus();
};
P.actions['select-task'] = id => {P.chooseTask(id);P.refresh();};
P.actions['start-work'] = () => {const task=P.ensureTask();P.run('work',{task:task?.id||null,label:task?.title||'Свободный режим',segments:[]});};
P.actions['stop-work'] = () => {const session=P.finish('work');if(session){P.refresh();P.sessionSummary(session);}};
P.removeTask = (id,done) => {
  const task=P.task(id);if(!task||task.done)return;
  const index=P.state.tasks.indexOf(task),active=(P.timer('work')?.task||P.state.selectedTask)===id;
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
  if(P.timer('work')?.task===task.id)P.timer('work').label=task.title;
  P.save();P.refresh();
};

P.views.meditation = () => {
  const slot=P.timer('meditation');
  const durations=[1,5,10,15,20,30];
  return `<section class="page meditation-page"><div class="glass pad meditation-panel"><h1 tabindex="-1">Медитация</h1>${slot?slot.since===null?'<span class="subtle">Пауза</span>':`${P.breathCue()}`:P.meditationFinished?'<span class="subtle">Сеанс завершён</span>':''}<div class="big-time">${timerText('meditation',P.meditationFinished?0:P.state.meditationMinutes*60)}</div><div class="segmented" aria-label="Длительность медитации">${durations.map(n=>`<button type="button" aria-pressed="${n===P.state.meditationMinutes}" data-action="meditation-duration" data-value="${n}" ${slot?'disabled':''}>${n} мин</button>`).join('')}</div><div class="row">${slot?P.button(slot.since===null?'Продолжить':'Пауза','toggle-timer','meditation','primary')+P.button('Завершить','finish-meditation','','quiet'):P.button('Начать','start-meditation','','primary')}</div></div></section>`;
};
P.actions['meditation-duration'] = value => {if(P.timer('meditation'))return;P.state.meditationMinutes=Number(value);P.meditationFinished=false;P.save();P.refresh();};
P.actions['start-meditation'] = () => {P.meditationFinished=false;P.run('meditation',{limit:P.state.meditationMinutes*60,label:'Медитация'});};
P.actions['finish-meditation'] = () => {if(P.finish('meditation')){P.meditationFinished=true;P.refresh();}};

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
P.actions['delete-advice'] = id => P.ask('Удалить совет?','Совет будет удалён из этого демонстрационного каталога.','Удалить',()=>{P.state.advice=P.state.advice.filter(a=>a.id!==id);P.save();P.go(P.path('advice'),{replace:true});P.refresh({preserveBase:false});});

