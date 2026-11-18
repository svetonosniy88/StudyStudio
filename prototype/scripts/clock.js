'use strict';

P.clockIcon = '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l3 2M9 2h6M12 2v3"/></svg>';
P.clockOpen=false;
P.clockKind = () => {
  if(P.timer(P.route.scene))return P.route.scene;
  return P.running() || (P.route.scene==='study'?'study':Object.keys(P.state.timers).find(kind=>P.timer(kind)));
};
P.renderClock = () => {
  const kind=P.clockKind(), slot=P.timer(kind);
  const ownClock=['work','meditation'].includes(P.route.scene)&&kind===P.route.scene;
  if(!kind||ownClock){P.$('activity').replaceChildren();P.clockOpen=false;return;}
  const time=slot?'<span class="numeric" data-clock="'+kind+'">'+P.clock(kind==='work'?P.elapsed(slot):slot.limit-P.elapsed(slot),kind==='work')+'</span>':'100 мин';
  let controls='';
  if(slot?.expired) controls=P.button('Итог','study-finish','','primary small')+P.button('+15','study-extend','15','small')+P.button('+20','study-extend','20','small');
  else if(slot) controls=P.button(slot.since===null?'Продолжить':'Пауза','toggle-timer',kind,'primary small')+P.button('Завершить','clock-finish',kind,'quiet small');
  else if(P.route.subject) controls=P.button('Начать','start-study',P.route.subject,'primary');
  else controls=P.subjects.map(s=>P.button(s.short,'start-study',s.id,'quiet small')).join('');
  let panel='';
  if(P.clockOpen){
    panel='<section id="clock-pop" class="clock-pop" aria-label="Управление временем"><div class="row between"><span class="subtle">'+P.labels[kind]+(slot?.since===null?' · Пауза':'')+'</span>'+P.button(P.icon('close'),'clock-close','','quiet icon-only small','aria-label="Свернуть таймер"')+'</div>';
    panel+=slot?P.button(time,'clock-edit',kind,'clock-value','title="Исправить время"'):'<div class="clock-value">'+time+'</div>';
    panel+=(slot?.label?'<p class="muted clock-caption">'+P.esc(slot.label)+'</p>':'')+'<div class="row">'+controls+'</div></section>';
  }
  const icon=kind==='work'?P.icon('work'):kind==='meditation'?P.icon('meditation'):P.clockIcon;
  const host=P.$('activity'),previous=host.querySelector('.side-clock');
  const wrapper=document.createElement('div');wrapper.innerHTML='<div class="side-clock '+(P.clockOpen?'is-open':'')+'"><button class="side-clock-tab" data-action="clock-open" aria-expanded="'+P.clockOpen+'" aria-controls="clock-pop" aria-label="Таймер">'+icon+'<span class="clock-peek">'+time+'</span></button>'+panel+'</div>';
  if(previous){previous.innerHTML=wrapper.firstElementChild.innerHTML;previous.className=wrapper.firstElementChild.className;}
  else host.replaceChildren(wrapper.firstElementChild);
  if(P.clockOpen&&!slot&&!P.route.subject)host.querySelector('.side-clock').classList.add('is-editing');
};
P.actions['clock-open'] = () => {P.clockOpen=!P.clockOpen;P.renderClock();document.querySelector('.clock-pop button,.side-clock-tab')?.focus({preventScroll:true});};
P.actions['clock-close'] = () => {P.clockOpen=false;P.renderClock();document.querySelector('.side-clock-tab')?.focus({preventScroll:true});};
P.actions['clock-finish'] = kind => {
  P.clockOpen=false;
  if(kind==='study')P.actions['study-finish']();
  else if(kind==='work')P.actions['stop-work']();
  else P.actions['finish-meditation']();
};
P.actions['clock-edit'] = kind => {
  const slot=P.timer(kind);if(!slot)return;
  const seconds=Math.floor(P.elapsed(slot)),panel=document.querySelector('.clock-pop');if(!panel)return;
  panel.parentElement.classList.add('is-editing');
  panel.innerHTML='<div class="row between"><span class="subtle">Учтённое время</span>'+P.button(P.icon('close'),'clock-editor-close','','quiet icon-only','aria-label="Назад"')+'</div>'+
    '<form data-form="correct-time" data-value="'+kind+'" data-session="'+slot.id+'" class="stack"><div class="time-fields"><label class="field">Минуты<input name="minutes" type="number" min="0" step="1" required value="'+Math.floor(seconds/60)+'"></label><label class="field">Секунды<input name="seconds" type="number" min="0" max="59" step="1" required value="'+seconds%60+'"></label></div><button class="button primary">Сохранить</button></form>';
  panel.querySelector('input').focus();
};
P.actions['clock-editor-close'] = () => P.renderClock();
document.addEventListener('pointerdown',event=>{
  if(P.clockOpen&&!event.target.closest('.side-clock,#dialog-layer')){
    P.clockOpen=false;P.renderClock();
  }
  const menu=document.querySelector('.reader-level[open]');
  if(menu&&!menu.contains(event.target))menu.open=false;
});
