'use strict';
P.$ = id => document.getElementById(id);
P.esc = value => String(value??'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
P.uid = () => crypto.randomUUID?.() || `${Date.now()}-${Math.random().toString(36).slice(2)}`;
P.clock = (seconds, upward=false) => {
  const n=Math.max(0,upward?Math.floor(seconds):Math.ceil(seconds));
  return `${String(Math.floor(n/60)).padStart(2,'0')}:${String(n%60).padStart(2,'0')}`;
};
P.duration = seconds => seconds<60 ? `${Math.round(seconds)} с` : seconds<3600 ? `${Math.round(seconds/60)} мин` : `${Math.floor(seconds/3600)} ч ${Math.floor(seconds/60)%60} мин`;
P.date = (iso, withTime=false) => new Date(iso).toLocaleDateString('ru-RU', {day:'numeric',month:'short',...(withTime?{hour:'2-digit',minute:'2-digit'}:{})});
P.dayKey = date => `${date.getFullYear()}-${date.getMonth()}-${date.getDate()}`;
P.storageKey = 'studyqueues-journal-prototype-20261120-v1';
P.state = P.seed();
try { const raw=localStorage.getItem(P.storageKey); if(raw) P.state={...P.state,...JSON.parse(raw)}; } catch { /* file:// storage may be disabled */ }
P.save = () => {
  try {localStorage.setItem(P.storageKey,JSON.stringify(P.state));P.storageUnavailable=false;return true;}
  catch {
    if(!P.storageUnavailable)P.notify?.('Не удалось сохранить изменения в браузере.');
    P.storageUnavailable=true;return false;
  }
};
P.mark = id => P.state.marks[id] || {level:0,secured:false};
P.path = (...parts) => '#/'+parts.map(encodeURIComponent).join('/');
P.button = (text, action, data='', style='', extra='') => `<button type="button" class="button ${style}" data-action="${action}" data-value="${P.esc(data)}" ${extra}>${text}</button>`;
P.link = (text, path, style='') => `<a class="button ${style}" href="${P.esc(path)}">${text}</a>`;
P.notify = message => {
  clearTimeout(P.noticeTimeout);
  P.$('notification').textContent=message;
  P.noticeTimeout=setTimeout(()=>P.$('notification').textContent='',3700);
};
P.offerUndo = (message,callback) => {
  P.notify(message);P.undoAction=callback;
  P.$('notification').insertAdjacentHTML('beforeend',P.button('Отмена','undo-action','','quiet small'));
  clearTimeout(P.noticeTimeout);
  P.noticeTimeout=setTimeout(()=>{P.$('notification').replaceChildren();P.undoAction=null;},8000);
};
P.actions['undo-action'] = () => {
  const undo=P.undoAction;P.undoAction=null;clearTimeout(P.noticeTimeout);P.$('notification').replaceChildren();undo?.();
};
P.success = target => {
  if(!target||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
  const box=target.getBoundingClientRect();
  for(let i=0;i<7;i++) {
    const spark=document.createElement('span');spark.className='success-spark';spark.textContent=i%2?'·':'✦';spark.ariaHidden='true';
    spark.style.left=`${box.left+box.width/2}px`;spark.style.top=`${box.top+box.height/2}px`;
    spark.style.setProperty('--spark-x',`${(i-3)*13}px`);spark.style.setProperty('--spark-y',`${-32-(3-Math.abs(i-3))*11}px`);
    spark.style.setProperty('--spark-color',i%2?'#ecd7ab':'#c3e2f1');spark.style.setProperty('--spark-size',`${i%2?15:12}px`);
    document.body.append(spark);setTimeout(()=>spark.remove(),650);
  }
};
P.dialog = (title, body) => {
  P.dialogFocus ||= document.activeElement;
  P.$('dialog-layer').innerHTML=`<div class="layer dialog-layer"><div class="layer-backdrop" data-action="close-dialog"></div><section class="dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title"><div class="row between"><h2 id="dialog-title">${P.esc(title)}</h2>${P.button(P.icon('close'),'close-dialog','','icon-only quiet','aria-label="Закрыть"')}</div>${body}</section></div>`;
  P.syncLayer();
  (P.$('dialog-layer').querySelector('[autofocus]')||P.$('dialog-layer').querySelector('button')).focus({preventScroll:true});
};
P.closeDialog = () => {
  P.$('dialog-layer').replaceChildren();
  P.syncLayer();
  if(P.dialogFocus?.isConnected) P.dialogFocus.focus({preventScroll:true});
  P.dialogFocus=null;
};
P.ask = (title, description, label, callback) => {
  P.confirm = callback;
  P.dialog(title,`<p class="muted">${P.esc(description)}</p><div class="row">${P.button(label,'confirm','','primary')}${P.button('Отмена','close-dialog','','quiet')}</div>`);
};
P.actions.confirm = () => { const fn=P.confirm; P.confirm=null; P.closeDialog(); fn?.(); };
P.actions['close-dialog'] = P.closeDialog;
P.syncLayer = () => {
  const sheet=!!P.$('route-layer').firstElementChild, dialog=!!P.$('dialog-layer').firstElementChild;
  document.body.classList.toggle('layer-open',sheet||dialog);
  for(const id of ['app','navigation','data-tools']) P.$(id).inert=sheet||dialog;
  P.$('activity').inert=dialog;
  P.$('route-layer').inert=dialog;
};

P.timer = kind => P.state.timers[kind];
P.elapsed = (slot, now=Date.now()) => slot ? Math.min(slot.limit??Infinity,slot.elapsed+(slot.since===null?0:Math.max(0,(now-slot.since)/1000))) : 0;
P.running = () => Object.entries(P.state.timers).find(([,slot])=>slot&&slot.since!==null)?.[0];
P.pause = (kind) => {
  const slot=P.timer(kind);
  if(!slot||slot.since===null) return;
  slot.elapsed=P.elapsed(slot); slot.since=null; P.save();
};
P.run = (kind, attrs={}) => {
  const start = () => {
    const slot=P.timer(kind) || (P.state.timers[kind]={id:P.uid(),elapsed:0,since:null,limit:null,startedAt:new Date().toISOString(),doneAtStart:P.state.tasks.filter(t=>t.done).map(t=>t.id),marksAtStart:structuredClone(P.state.marks),checksAtStart:P.state.attempts.length,...attrs});
    if(slot.expired||slot.since!==null) return;
    slot.since=Date.now(); P.save(); P.refresh();
  };
  const other=P.running();
  if(other&&other!==kind&&kind!=='meditation'&&other!=='meditation') {
    P.ask('Переключить занятие?',`Сейчас идёт ${P.labels[other].toLowerCase()}. Поставить текущий таймер на паузу и запустить новый?`,'Поставить на паузу и начать',()=>{P.pause(other);start();});
  } else start();
};
P.finish = kind => {
  const slot=P.timer(kind); if(!slot) return null;
  const seconds=P.elapsed(slot);
  const item={id:slot.id,kind,at:new Date().toISOString(),startedAt:slot.startedAt,seconds,label:slot.label,subject:slot.subject,task:slot.task};
  if(kind==='study'||kind==='work'){
    item.journalDate=P.journalDate(slot.startedAt||item.at);item.density=3;
    item.completedTasks=P.state.tasks.filter(t=>t.done&&!(slot.doneAtStart||[]).includes(t.id)).length;
    item.markedMaterials=Object.entries(P.state.marks).filter(([id,m])=>m.level>(slot.marksAtStart?.[id]?.level||0)).length;
    item.checks=Math.max(0,P.state.attempts.length-(slot.checksAtStart||0));
  }
  if(kind==='work'){item.segments=P.workSegments(slot,seconds);if(item.segments.length>1)item.label='Свободный режим';}
  if(seconds>0) P.state.sessions.unshift(item);
  P.state.timers[kind]=null; P.save();
  return item;
};
P.actions['toggle-timer'] = kind => {
  const slot=P.timer(kind);
  if(slot&&slot.since!==null) { P.pause(kind); P.refresh(); }
  else if(slot&&!slot.expired) P.run(kind);
};
P.actions['correct-time'] = target => {
  const isKind=Object.hasOwn(P.state.timers,target), slot=isKind?P.timer(target):P.state.sessions.find(x=>x.id===target);
  if(!slot) return;
  const elapsed=isKind?P.elapsed(slot):slot.seconds;
  const kind=isKind?target:slot.kind, max=kind==='work'?null:isKind?slot.limit:null;
  const current=Math.floor(elapsed);
  P.dialog('Учтённое время', `<form data-form="correct-time" data-value="${P.esc(target)}" data-session="${slot.id}" class="stack"><div class="time-fields"><label class="field">Минуты<input name="minutes" type="number" min="0" ${max==null?'':`max="${Math.floor(max/60)}"`} step="1" value="${Math.floor(current/60)}" required autofocus></label><label class="field">Секунды<input name="seconds" type="number" min="0" max="59" step="1" value="${current%60}" required></label></div><div class="row"><button class="button primary">Сохранить</button>${P.button('Отмена','close-dialog','','quiet')}</div></form>`);
};
P.forms['correct-time'] = ({minutes,seconds},form) => {
  const target=form.dataset.value, slot=P.timer(target), event=P.state.sessions.find(x=>x.id===target);
  const value=Number(minutes)*60+Number(seconds);
  if(!Number.isSafeInteger(value)||value<0)return;
  if(slot&&slot.id===form.dataset.session) {
    if(slot.limit!==null&&value>slot.limit){P.notify('Время превышает длительность занятия.');return;}
    if(target==='work')slot.segments=P.workSegments(slot,value);
    slot.elapsed=value; slot.expired=slot.limit!==null&&value===slot.limit;
    if(slot.since!==null)slot.since=slot.expired?null:Date.now();
  } else if(event) {event.seconds=value;if(event.kind==='work'&&event.segments)event.segments=P.workSegments({...event,segments:event.segments,task:null,label:'Коррекция времени'},value);}
  else return;
  P.save(); P.closeDialog(); P.refresh(); P.notify('Время исправлено.');
};
P.breath = () => Math.floor(P.elapsed(P.timer('meditation'))/4)%2===0?'Вдох':'Выдох';
P.breathOpacity = phase => {
  const cycle=P.elapsed(P.timer('meditation'))%8;
  const progress=(cycle-phase*4)/4;
  return progress>=0&&progress<1?Math.min(1,progress/.25,(1-progress)/.25):0;
};
P.breathCue = () => '<span class="breath-cue" data-breath aria-label="'+P.breath()+'">'+['Вдох','Выдох'].map((word,i)=>'<span aria-hidden="true" data-breath-phase="'+i+'" style="opacity:'+P.breathOpacity(i)+'">'+word+'</span>').join('')+'</span>';
P.tick = () => {
  for(const [kind,slot] of Object.entries(P.state.timers)) {
    if(!slot||slot.since===null||slot.limit===null||P.elapsed(slot)<slot.limit) continue;
    P.pause(kind); slot.expired=true; P.save();
    if(kind==='meditation') { P.finish(kind); P.meditationFinished=true; if(P.route?.scene===kind)P.refresh();else P.refreshChrome();P.notify('Сеанс медитации завершён.'); }
    else if(kind==='study') { if(P.route?.scene==='study'){P.refresh();if(!P.$('dialog-layer').firstElementChild)P.studyExpiry();}else {P.refreshChrome();P.notify('Учебный блок завершён.');} }
  }
  document.querySelectorAll('[data-clock]').forEach(el=>{
    const kind=el.dataset.clock, slot=P.timer(kind), fallback=Number(el.dataset.fallback||0);
    const value=P.clock(kind==='work'?P.elapsed(slot):slot?slot.limit-P.elapsed(slot):fallback,kind==='work');
    if(el.textContent!==value) el.textContent=value;
  });
  const cue=document.querySelector('[data-breath]');
  if(cue){cue.setAttribute('aria-label',P.breath());cue.querySelectorAll('[data-breath-phase]').forEach(el=>{el.style.opacity=P.breathOpacity(Number(el.dataset.breathPhase));});}
};
window.addEventListener('pagehide',()=>{for(const kind of Object.keys(P.state.timers))P.pause(kind);});
