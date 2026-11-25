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
P.save = () => true; // Installed by the native transport before the first render.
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
  P.$('layers').querySelector(':scope > .is-leaving')?.remove();
  P.dialogFocus ||= document.activeElement;
  P.$('dialog-layer').innerHTML=`<div class="layer dialog-layer"><div class="layer-backdrop" data-action="close-dialog"></div><section class="dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title"><div class="row between"><h2 id="dialog-title">${P.esc(title)}</h2>${P.button(P.icon('close'),'close-dialog','','icon-only quiet','aria-label="Закрыть"')}</div>${body}</section></div>`;
  P.syncLayer();
  (P.$('dialog-layer').querySelector('[autofocus]')||P.$('dialog-layer').querySelector('button')).focus({preventScroll:true});
};
// Move the retiring view outside the active host so it cannot capture input or be saved as a draft.
P.dismissPanel = panel => {
  if(!panel)return;
  if(matchMedia('(prefers-reduced-motion: reduce)').matches){panel.remove();return;}
  const layers=P.$('layers');
  layers.querySelector(':scope > .is-leaving')?.remove();
  panel.inert=true;
  panel.setAttribute('aria-hidden','true');
  panel.classList.add('is-leaving');
  layers.append(panel);
  const animation=panel.getAnimations().find(item=>item.animationName==='panel-out');
  if(animation)animation.finished.then(()=>panel.remove(),()=>panel.remove());
  else panel.remove();
};
P.closeDialog = () => {
  P.dismissPanel(P.$('dialog-layer').firstElementChild);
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
  for(const id of ['app','navigation','window-tools']) P.$(id).inert=sheet||dialog;
  P.$('activity').inert=dialog;
  P.$('route-layer').inert=dialog;
};

P.timer = kind => P.state.timers[kind];
P.running = () => Object.keys(P.state.timers).find(kind=>P.timer(kind)?.since===0);
P.actions['correct-time'] = target => {
  const slot=P.timer(target);
  if(!slot) return;
  const max=slot.limit;
  const current=Math.floor(P.elapsed(slot));
  P.dialog('Учтённое время', `<form data-form="correct-time" data-value="${P.esc(target)}" data-session="${slot.id}" class="stack"><div class="time-fields"><label class="field">Минуты<input name="minutes" type="number" min="0" ${max==null?'':`max="${Math.floor(max/60)}"`} step="1" value="${Math.floor(current/60)}" required autofocus></label><label class="field">Секунды<input name="seconds" type="number" min="0" max="59" step="1" value="${current%60}" required></label></div><div class="row"><button class="button primary">Сохранить</button>${P.button('Отмена','close-dialog','','quiet')}</div></form>`);
};
P.breath = () => Math.floor(P.elapsed(P.timer('meditation'))/4)%2===0?'Вдох':'Выдох';
P.breathOpacity = phase => {
  const cycle=P.elapsed(P.timer('meditation'))%8;
  const progress=(cycle-phase*4)/4;
  return progress>=0&&progress<1?Math.min(1,progress/.25,(1-progress)/.25):0;
};
P.breathCue = () => '<span class="breath-cue" data-breath aria-label="'+P.breath()+'">'+['Вдох','Выдох'].map((word,i)=>'<span aria-hidden="true" data-breath-phase="'+i+'" style="opacity:'+P.breathOpacity(i)+'">'+word+'</span>').join('')+'</span>';
