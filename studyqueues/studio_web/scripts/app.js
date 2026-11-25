'use strict';

// A fragment is the whole route. Plain links still support browser Back/Forward on file://.
P.parseRoute = hash => {
  let bits;
  try {bits=hash.replace(/^#\/?/,'').split('/').filter(Boolean).map(decodeURIComponent);}catch{bits=[];}
  const [scene,id,mode,item]=bits;
  if(scene==='journal'){
    const day=P.validJournalDate(mode)?mode:P.journalDate();
    const period=id==='week'?'week':'day',path=P.path(scene,period,day);
    return {scene,view:'journal',period,day,base:path,path,parent:P.path()};
  }
  if(scene==='study') {
    const s=P.subject(id);
    if(s&&mode==='material'&&P.material(item)&&P.owner(P.material(item))===id)
      return {scene,view:'catalogue',subject:id,material:item,overlay:'material',base:P.path(scene,id),path:P.path(scene,id,mode,item),parent:P.path(scene,id)};
    if(s&&mode==='cards') {
      const single=P.material(item)?.kind==='theory'&&P.owner(P.material(item))===id?item:null;
      const path=single?P.path(scene,id,mode,single):P.path(scene,id,mode);
      return {scene,view:'cards',subject:id,single,base:path,path,parent:single?P.path(scene,id,'material',single):P.path(scene,id)};
    }
    if(s) return {scene,view:'catalogue',subject:id,base:P.path(scene,id),path:P.path(scene,id),parent:P.path(scene)};
    if(id==='cards') return {scene,view:'cards',base:P.path(scene,id),path:P.path(scene,id),parent:P.path(scene)};
    return {scene,view:scene,base:P.path(scene),path:P.path(scene),parent:P.path()};
  }
  if(scene==='advice'&&P.advice(id)) return {scene,view:scene,advice:id,overlay:'adviceDetail',base:P.path(scene),path:P.path(scene,id),parent:P.path(scene)};
  if(P.modules.some(([key])=>key===scene)) return {scene,view:scene,base:P.path(scene),path:P.path(scene),parent:P.path()};
  return {scene:'home',view:'home',base:P.path(),path:P.path(),parent:null};
};

P.views.home = () => {
  const entries=P.modules.map(([id,title],i)=>`<a class="entrance ${i<3?'large':'short'}" data-module="${id}" href="${P.path(id)}"><span class="entrance-mark">${P.icon(id)}</span><span class="entrance-title">${title}</span></a>`);
  return `<section class="home" aria-label="Главная"><div class="entrances main">${entries.slice(0,3).join('')}</div><div class="entrances other">${entries.slice(3).join('')}</div></section>`;
};

P.sceneImages={};
P.scene = scene => {
  if(P.currentScene===scene)return;
  P.currentScene=scene;
  document.body.dataset.scene=scene;

  let image=P.sceneImages[scene];
  if(!image){
    image=new Image();
    image.className='scene-image';
    image.dataset.scene=scene;
    image.alt='';
    image.decoding='async';
    image.src='assets/backgrounds/'+scene+'.png';
    P.sceneImages[scene]=image;
    P.$('scenery').append(image);
  }

  image.decode().then(()=>{
    if(P.currentScene!==scene||P.paintedScene===scene)return;
    const previous=P.sceneImages[P.paintedScene];
    const animate=previous&&!matchMedia('(prefers-reduced-motion: reduce)').matches;
    P.paintedScene=scene;
    P.sceneAnimation?.cancel();
    for(const img of Object.values(P.sceneImages)){
      img.toggleAttribute('data-outgoing',Boolean(animate&&img===previous));
      img.toggleAttribute('data-active',img===image);
    }
    if(animate){
      const time=getComputedStyle(image).getPropertyValue('--scene-motion').trim();
      const duration=parseFloat(time)*(time.endsWith('ms')?1:1000);
      P.sceneAnimation=image.animate([{opacity:0},{opacity:1}],{duration,easing:'ease'});
      P.sceneAnimation.onfinish=()=>previous.removeAttribute('data-outgoing');
    }
  }).catch(()=>{});
};

P.refreshChrome = () => {
  const r=P.route;
  P.$('navigation').innerHTML=r.scene==='home'?'':`<div class="nav-cluster"><button type="button" class="nav-control" data-action="back">${P.icon('back')} ${r.parent===P.path()?'На главную':'Назад'}</button>${r.parent!==P.path()?`<a class="nav-control" href="${P.path()}">${P.icon('home')} Главная</a>`:''}</div>`;
  P.renderClock();
  P.syncLayer();
};

P.formDrafts={};
P.details={};
P.collect = () => {
  const r=P.route;if(!r)return;
  if(!r.overlay) P.state.positions[r.base]=Math.round(window.scrollY);
  const sheet=P.$('route-layer').querySelector('[data-sheet-scroll]');
  if(r.material&&sheet) P.state.positions[r.path]=Math.round(sheet.scrollTop);
  for(const details of P.$('app').querySelectorAll('details[data-topic]')) P.state.openTopics[details.dataset.topic]=details.open;
  for(const details of P.$('app').querySelectorAll('[data-local-details]')) P.details[details.dataset.localDetails]=details.open;
  const drafts=P.formDrafts[r.base] ||= {};
  for(const form of P.$('app').querySelectorAll('form[data-form]')) {
    const key=form.dataset.form+':'+(form.dataset.value||'');
    if(form===P.submitting) delete drafts[key];
    else drafts[key]=Object.fromEntries(new FormData(form));
  }
  P.save();
};
P.restore = () => {
  for(const details of P.$('app').querySelectorAll('[data-local-details]')) if(details.dataset.localDetails in P.details) details.open=P.details[details.dataset.localDetails];
  for(const form of P.$('app').querySelectorAll('form[data-form]')) {
    const key=form.dataset.form+':'+(form.dataset.value||'');
    for(const [name,value] of Object.entries(P.formDrafts[P.route.base]?.[key]||{})) if(form.elements[name]) form.elements[name].value=value;
  }
};
P.render = (route,options={}) => {
  const old=P.route, sameBase=old?.base===route.base, samePath=old?.path===route.path;
  const app=P.$('app'), layer=P.$('route-layer');
  const active=document.activeElement;
  const marker=active?.dataset?.action?{action:active.dataset.action,value:active.dataset.value}:null;
  P.route=route;
  P.scene(route.scene);
  if(!sameBase||(options.refresh&&!(options.preserveBase??Boolean(route.overlay)))) {
    app.innerHTML=P.views[route.view](route);
    P.restore();
    if(!sameBase||options.resetPage) window.scrollTo(0,options.resetPage?0:P.state.positions[route.base]||0);
  }
  if(route.overlay) {
    if(!samePath||options.refresh) {
      if(!old?.overlay) P.returnFocus=active;
      layer.innerHTML=P.views[route.overlay](route);
      const sheet=layer.querySelector('.sheet');
      if(sheet&&old?.material) sheet.classList.add('steady');
      const scroller=layer.querySelector('[data-sheet-scroll]');
      if(scroller) scroller.scrollTop=options.resetSheet?0:P.state.positions[route.path]||0;
    }
  } else if(layer.firstElementChild) {
    const sheet=layer.querySelector('.sheet');
    if(sheet&&sameBase&&!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      sheet.classList.remove('steady');
      sheet.classList.add('is-closing');
      const closing=layer.firstElementChild;
      closing.inert=true;
      const remove=()=>{
        if(layer.firstElementChild!==closing||P.route.overlay)return;
        layer.replaceChildren();
        P.syncLayer();
        P.restoreFocus(old);
      };
      const animation=sheet.getAnimations().find(animation=>animation.animationName==='reader-leave');
      if(animation) animation.finished.then(remove,remove);
      else remove();
    } else if(layer.firstElementChild.matches('.dialog-layer')){
      P.dismissPanel(layer.firstElementChild);
    } else layer.replaceChildren();
  }
  P.refreshChrome();
  if(options.refresh&&marker) {
    [...document.querySelectorAll('[data-action]')].find(el=>el.dataset.action===marker.action&&el.dataset.value===marker.value&&!el.closest('[inert]'))?.focus({preventScroll:true});
  } else if(!samePath&&route.overlay) {
    (layer.querySelector('.reader-title')||layer.querySelector('button'))?.focus({preventScroll:true});
  } else if(!samePath&&!route.overlay&&!layer.firstElementChild) {
    if(sameBase&&old?.overlay) P.restoreFocus(old);
    else app.querySelector('h1')?.focus({preventScroll:true});
  }
};
P.restoreFocus = old => {
  const link=P.returnFocus?.isConnected?P.returnFocus:[...P.$('app').querySelectorAll('a')].find(a=>a.hash===old?.path);
  (link||P.$('app').querySelector('h1'))?.focus({preventScroll:true});P.returnFocus=null;
};
P.refresh = (options={}) => {
  P.collect();
  if(options.resetPage) P.state.positions[P.route.base]=0;
  if(options.resetSheet) P.state.positions[P.route.path]=0;
  P.render(P.route,{...options,refresh:true});
};
P.navigate = () => {
  const route=P.parseRoute(location.hash);
  if(route.path===P.route?.path) return;
  P.clockOpen=false;P.collect();P.closeDialog();P.render(route);
};
P.go = (path,{replace=false}={}) => {
  if(P.parseRoute(path).path===P.route?.path)return;
  const previous=P.route?.path;
  try {history[replace?'replaceState':'pushState']({sq:true,previous:replace?history.state?.previous:previous},'',path);P.navigate();}
  catch {location.hash=path;}
};
P.actions.back = () => {
  const parent=P.route.parent;
  if(!parent)return;
  if(history.state?.sq&&history.state.previous===parent) history.back();
  else P.go(parent);
};
P.actions['close-route'] = () => {
  const parent=P.route.parent;if(!parent)return;
  if(history.state?.sq&&history.state.previous===parent)history.back();
  else P.go(parent);
};
P.moveMaterial = direction => {
  if(!P.route.material||P.$('dialog-layer').firstElementChild)return;
  const next=P.readerLinks(P.route)[direction>0?1:0];
  if(next) P.go(P.path('study',P.route.subject,'material',next.id));
};

document.addEventListener('click',event=>{
  const action=event.target.closest('[data-action]');
  if(action&&!action.disabled&&action.dataset.action) {
    const addMenu=action.closest('.catalogue-add');
    if(addMenu){addMenu.open=false;addMenu.querySelector('summary').focus({preventScroll:true});}
    P.actions[action.dataset.action]?.(action.dataset.value,action,event);return;
  }
  const link=event.target.closest('a[href^="#/"]');
  if(link&&event.button===0&&!event.ctrlKey&&!event.shiftKey&&!event.altKey&&!event.metaKey) {event.preventDefault();P.go(link.hash);}
});
document.addEventListener('submit',event=>{
  const form=event.target, handler=P.forms[form.dataset.form];if(!handler)return;
  event.preventDefault();P.submitting=form;
  try {handler(Object.fromEntries(new FormData(form)),form);}finally{P.submitting=null;}
});
document.addEventListener('keydown',event=>{
  const dialog=P.$('dialog-layer').firstElementChild, sheet=P.$('route-layer').firstElementChild;
  if(event.key==='Escape'&&!dialog&&P.clockOpen){event.preventDefault();P.actions['clock-close']();return;}
  const menu=document.querySelector('.reader-level[open],.catalogue-add[open]');
  if(event.key==='Escape'&&!dialog&&menu){event.preventDefault();menu.open=false;menu.querySelector('summary').focus();return;}
  if(event.key==='Escape'&&(dialog||sheet)) {event.preventDefault();if(dialog)P.closeDialog();else P.actions['close-route']();return;}
  if(event.key==='Tab'&&(dialog||sheet)) {
    const containers=dialog?[dialog]:[sheet,P.$('activity')];
    const items=containers.flatMap(el=>[...el.querySelectorAll('button:not(:disabled),a[href],input,select,textarea,summary')]).filter(el=>el.getClientRects().length);
    const first=items[0],last=items.at(-1);
    if(event.shiftKey&&document.activeElement===first&&last){event.preventDefault();last.focus();}
    if(!event.shiftKey&&document.activeElement===last&&first){event.preventDefault();first.focus();}
  }
  if(event.target.closest('input, textarea, select, [contenteditable], .side-clock, .reader-level')) return;
  if((event.key==='ArrowLeft'||event.key==='ArrowRight')&&P.route.material&&!dialog&&!event.altKey&&!event.ctrlKey&&!event.metaKey){
    event.preventDefault();P.moveMaterial(event.key==='ArrowRight'?1:-1);
  }
});
let gesture;
document.addEventListener('pointerdown',event=>{
  if(event.button!==0)return;
  const addMenu=document.querySelector('.catalogue-add[open]');
  if(addMenu&&!addMenu.contains(event.target))addMenu.open=false;
  if(event.pointerType!=='mouse'&&P.route.material&&event.target.closest('[data-sheet-scroll]')&&!event.target.closest('button,a,input,select,textarea')) gesture={x:event.clientX,y:event.clientY};
});
document.addEventListener('pointerup',event=>{
  if(gesture){const dx=event.clientX-gesture.x,dy=event.clientY-gesture.y;if(Math.abs(dx)>70&&Math.abs(dx)>1.6*Math.abs(dy))P.moveMaterial(dx<0?1:-1);gesture=null;}
});
document.addEventListener('pointercancel',()=>{gesture=null;});
window.addEventListener('hashchange',P.navigate);
window.addEventListener('popstate',P.navigate);
window.addEventListener('pagehide',P.collect);
try {history.scrollRestoration='manual';if(!location.hash)history.replaceState({sq:true},'',P.path());}catch { /* local storage and browser history may be restricted */ }
P.desktopBoot();
