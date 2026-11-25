'use strict';
const md = window.markdownit({html:false,linkify:false});
// Keep formula delimiters out of Markdown escaping and leave code fences alone.
md.inline.ruler.before('escape','math',(state,silent)=>{
  const {src,pos}=state;
  const delimiter=src.startsWith('$$',pos)?'$$':src[pos]==='$'&&!/\s/.test(src[pos+1]||' ')?'$':null;
  if(!delimiter) return false;
  const first=pos+delimiter.length;
  let end=first;
  while((end=src.indexOf(delimiter,end))>=0&&src[end-1]==='\\') end+=delimiter.length;
  if(end<=first) return false;
  if(!silent) {const token=state.push('math','',0);token.content=src.slice(first,end);token.meta=delimiter==='$$';}
  state.pos=end+delimiter.length; return true;
});
md.renderer.rules.math=(tokens,i)=>katex.renderToString(tokens[i].content,{displayMode:tokens[i].meta,trust:false,throwOnError:false,maxExpand:1000});
P.prose = text => md.render(text||'');
P.subjectCount = (items, kind) => {
  const list=items.filter(m=>m.kind===kind);
  return [list.filter(m=>P.mark(m.id).level>0).length,list.length];
};
P.stateTag = m => {
  const {level,secured}=P.mark(m.id);
  return `<span class="state-tag" data-level="${level}">${P.levels[m.kind][level]}${secured?'<span class="secure-mark" title="Закреплено" aria-label="Закреплено">◆</span>':''}</span>`;
};

// Prototype recommendations follow visible events until factor definitions are agreed.
P.recommend = subject => {
  const items=P.items(subject),latest=new Map();
  for(const attempt of [...P.state.attempts].sort((a,b)=>b.at.localeCompare(a.at)))if(!latest.has(attempt.material))latest.set(attempt.material,attempt);
  const error=[...latest.values()].find(a=>a.grade>0&&items.some(m=>m.id===a.material));
  if(error)return {material:P.material(error.material),reason:'В последней проверке остался вопрос для повторения.',check:true};
  const practice=items.find(m=>m.kind==='practice'&&P.mark(m.id).level===0&&m.requires?.every(id=>P.mark(id).level>0));
  if(practice)return {material:practice,reason:'Теория уже отмечена как понятная — можно перейти к заданиям.'};
  const unread=items.find(m=>m.kind==='theory'&&P.mark(m.id).level===0);
  if(unread)return {material:unread,reason:'Следующий материал, который ещё предстоит изучить.'};
  const review=items.find(m=>m.kind==='theory'&&!P.mark(m.id).secured)||items.find(m=>m.kind==='theory')||items[0];
  return {material:review,reason:'Можно проверить, что осталось в памяти.',check:true};
};
P.recommendLink = recommendation => P.path('study',P.owner(recommendation.material),recommendation.check?'cards':'material',recommendation.material.id);
P.recommendSubject = () => {
  const error=[...P.state.attempts].sort((a,b)=>b.at.localeCompare(a.at)).find(a=>a.grade>0&&P.material(a.material)&&!P.state.attempts.some(later=>later.material===a.material&&later.at>a.at));
  return error?P.subject(P.owner(P.material(error.material))):P.subjects.find(s=>P.items(s.id).some(m=>P.mark(m.id).level===0))||P.subjects[0];
};
P.studyRecommendation = () => {
  const subject=P.recommendSubject();if(!subject)return '';const rec=P.recommend(subject.id);if(!rec.material)return ''; 
  return '<aside class="glass pad study-recommendation"><div><h2>'+P.esc(subject.title)+'</h2><p class="muted">'+rec.reason+'</p></div>'+P.link(rec.check?'Повторить билет':'Продолжить',P.recommendLink(rec),'primary')+'</aside>';
};
P.subjectRecommendation = subject => {
  const rec=P.recommend(subject);if(!rec.material)return ''; 
  return '<aside class="surface pad hint-card"><h3>Сейчас можно</h3><p>'+P.esc(rec.material.title)+'</p>'+P.link(rec.check?'Проверить себя':'Открыть',P.recommendLink(rec),'small')+'</aside>';
};
const searchButton = (subject='') => P.button(P.icon('search'),'study-search',subject,'icon-only study-search-button','aria-label="Поиск материалов" title="Поиск материалов"');
P.views.study = () => `<section class="page study-page"><header class="page-head"><h1 tabindex="-1">Строгий режим</h1><div class="study-header-actions">${searchButton()}${P.link(P.icon('cards')+'Карточный тренажёр',P.path('study','cards'),'trainer-entry')}</div></header><div class="subject-grid">${P.subjects.map(s=>{
  const items=P.items(s.id);
  return `<a href="${P.path('study',s.id)}" class="glass subject-tile" style="--subject:${s.color}"><span class="symbol" aria-hidden="true">${s.symbol}</span><h2>${P.esc(s.title)}</h2><div class="subject-metrics"><span>Теория <b>${P.subjectCount(items,'theory').join(' / ')}</b></span><span>Практика <b>${P.subjectCount(items,'practice').join(' / ')}</b></span></div></a>`;
}).join('')}</div>${P.studyRecommendation()}</section>`;
P.views.catalogue = route => {
  const s=P.subject(route.subject), items=P.items(s.id);
  const add=`<details class="catalogue-add"><summary class="button icon-only" aria-label="Добавить" title="Добавить">${P.icon('plus')}</summary><div class="catalogue-add-options popup-list">${P.button('Тема','edit-topic',s.id,'small quiet')}${P.button('Материал','edit-material',s.id,'small quiet')}</div></details>`;
  return `<section class="page study-page"><header class="page-head"><div><h1 tabindex="-1">${P.esc(s.title)}</h1><div class="subject-metrics"><span>Теория <b>${P.subjectCount(items,'theory').join(' / ')}</b></span><span>Практика <b>${P.subjectCount(items,'practice').join(' / ')}</b></span></div></div><div class="study-header-actions">${searchButton(s.id)}${P.link('Карточки',P.path('study',s.id,'cards'))}${add}</div></header><div class="catalogue"><div class="topics">${P.topics.filter(t=>t.subject_id===s.id).map((t,i)=>{
    const rows=items.filter(m=>m.topic_id===t.id);
    return `<details class="surface topic" data-topic="${t.id}" ${(P.state.openTopics[t.id]??i===0)?'open':''}><summary><span class="numeric subtle">${String(i+1).padStart(2,'0')}</span><strong>${P.esc(t.title)}</strong><span class="spacer"></span><span class="subtle">${P.subjectCount(rows,'theory').join('/')} · ${P.subjectCount(rows,'practice').join('/')}</span>${P.icon('down')}</summary><div class="topic-body">${['theory','practice'].map(kind=>`<h3 class="topic-group">${kind==='theory'?'Теория':'Практика'}</h3>${rows.filter(m=>m.kind===kind).map(m=>`<a class="material-link" href="${P.path('study',s.id,'material',m.id)}"><span>${P.esc(m.title)}</span>${P.stateTag(m)}</a>`).join('')}`).join('')}</div></details>`;
  }).join('')}</div>${P.subjectRecommendation(s.id)}</div></section>`;
};
const studySearchWords = text => text.toLowerCase().replaceAll('ё','е').match(/[\p{L}\p{N}]+/gu)||[];
P.actions['study-search'] = subject => {
  const entries = (subject?P.items(subject):P.materials).map(material=>{
    const topic=P.topic(material.topic_id), owner=P.subject(topic.subject_id);
    const kind=material.kind==='theory'?'Билет':'Практика';
    const label=`${kind} №${material.number}`;
    return {material,owner,label,words:studySearchWords(`${material.title} ${topic.title} ${owner.title} ${owner.short} ${kind}`)};
  });
  P.dialog('Поиск материалов','<input type="search" id="study-search" aria-label="Название или номер билета" placeholder="Название или номер билета" autocomplete="off" autofocus><div class="study-search-results"></div>');
  const input=P.$('study-search'), results=input.nextElementSibling;
  input.addEventListener('input',()=>{
    const terms=studySearchWords(input.value);
    if(!terms.length){results.replaceChildren();return;}
    const matches=entries.filter(({material,words})=>terms.every(term=>
      /^\d+$/.test(term)?material.number===Number(term):words.some(word=>word.includes(term))
    ));
    results.innerHTML=matches.slice(0,24).map(({material,owner,label})=>
      `<a class="study-search-result" href="${P.path('study',owner.id,'material',material.id)}"><strong>${P.esc(material.title)}</strong><span class="subtle">${P.esc(subject?label:owner.short+' · '+label)}</span></a>`
    ).join('')+(!matches.length?'<p class="empty">Ничего не найдено.</p>':matches.length>24?'<p class="empty">Уточните запрос.</p>':'');
    results.scrollTop=0;
  });
  input.addEventListener('keydown',event=>{
    if(event.key==='Enter'&&!event.isComposing)results.querySelector('a')?.click();
  });
};
document.addEventListener('toggle',event=>{
  if(!event.target.matches('details[data-topic]')||!event.target.isConnected) return;
  P.state.openTopics[event.target.dataset.topic]=event.target.open;P.save();
},true);

P.actions['study-menu'] = P.studyExpiry = () => {P.clockOpen=true;P.renderClock();};

P.readerLinks = route => {
  const m=P.material(route.material), neighbours=P.items(route.subject).filter(x=>x.kind===m.kind),i=neighbours.findIndex(x=>x.id===m.id);
  return [neighbours[i-1],neighbours[i+1]];
};

P.secureIcon = '<svg class="icon secure-icon" viewBox="0 0 28 24" aria-hidden="true"><path d="m2 12 5 5L18 5l2 2L7 21 0 14Z"/><path d="m13 15 3 3L26 6l2 2-12 14-5-5Z"/></svg>';
P.historyIcon = '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 10a9 9 0 1 1 1 7M3 4v6h6M12 7v6l4 2"/></svg>';
P.views.material = route => {
  const m=P.material(route.material),s=P.subject(route.subject),mark=P.mark(m.id);
  const tab=P.state.readerTabs[m.id]||0, [prev,next]=P.readerLinks(route);
  const labels=m.kind==='theory'?['Ответ','Объяснение']:['Задания','Теория и примеры'];
  const related=m.kind==='theory'
    ? P.items(s.id).find(x=>x.requires?.[0]===m.id) || P.items(s.id).find(x=>x.requires?.includes(m.id))
    : P.material(m.requires?.[0]);
  const neighbour=(item,icon,label,side)=>item
    ?'<a class="button reader-step '+side+'" href="'+P.path('study',s.id,'material',item.id)+'" aria-label="'+label+'">'+P.icon(icon)+'</a>'
    :P.button(P.icon(icon),'','','reader-step '+side,'disabled aria-label="'+label+'"');
  const tabs='<div class="reader-tabs" role="tablist" aria-label="Раздел материала">'+labels.map((label,i)=>'<button type="button" role="tab" aria-selected="'+(i===tab)+'" aria-controls="reading-text" data-action="reader-tab" data-value="'+i+'">'+label+'</button>').join('')+'</div>';
  const copy=P.button(P.icon('copy'),'copy-material',m.id,'quiet icon-only reader-copy','aria-label="Скопировать материал" title="Скопировать материал"');
  const levels=P.levels[m.kind];
  const level='<details class="reader-level" data-level="'+mark.level+'"><summary aria-label="Уровень освоения">'+levels[mark.level]+P.icon('down')+'</summary><div class="reader-level-options popup-list">'+levels.map((label,i)=>P.button(label,'reader-level',i,'quiet','aria-pressed="'+(i===mark.level)+'"')).join('')+'</div></details>';
  const count=P.state.attempts.filter(a=>a.material===m.id).length;
  const secure=P.button(P.secureIcon,'secure-material',m.id,'reader-icon reader-secure','aria-pressed="'+mark.secured+'" title="'+(mark.secured?'Снять закрепление':'Закрепить')+'" aria-label="'+(mark.secured?'Снять закрепление':'Закрепить')+'"');
  const history=m.kind==='theory'?P.button(P.historyIcon+'<span class="numeric">'+count+'</span>','material-history',m.id,'reader-icon reader-history','title="История проверок" aria-label="История проверок"'):'';
  const check=m.kind==='theory'?P.link('Проверить себя',P.path('study',s.id,'cards',m.id),'primary reader-check'):'';
  const link=related?P.link(related.kind==='practice'?'К практике':'К теории',P.path('study',s.id,'material',related.id),'reader-related'):'';
  return '<div class="layer reader-layer"><div class="layer-backdrop" data-action="close-route"></div><section class="sheet" role="dialog" aria-modal="true" aria-label="'+P.esc(m.title)+'">'+
    neighbour(prev,'back','Предыдущий материал','reader-prev')+neighbour(next,'next','Следующий материал','reader-next')+
    '<div class="sheet-scroll" data-sheet-scroll><article class="reader-paper"><div class="reader-heading"><h2 class="reader-title" tabindex="-1">'+P.esc(m.title)+'</h2>'+copy+'</div>'+tabs+'<div id="reading-text" role="tabpanel" class="prose">'+P.prose(tab?m.explanation:m.main)+'</div></article></div>'+
    '<footer class="sheet-foot"><div class="reader-controls">'+level+secure+history+'</div>'+
    P.button(P.doubleChevron,'close-route','','sheet-dismiss','aria-label="Свернуть билет к каталогу"')+
    '<div class="reader-actions">'+check+link+'</div></footer></section></div>';
};
P.actions['copy-material'] = async (id,button) => {
  await P.native('copy-material',{id});
  if(!button.isConnected)return;
  clearTimeout(button.copyFeedback);
  button.innerHTML=P.icon('check');
  button.copyFeedback=setTimeout(()=>{button.innerHTML=P.icon('copy');},1200);
};
P.actions['reader-level'] = (value,button) => {const level=Number(value);if(level===2)P.success(button);P.setMark(P.route.material,{level});};
P.setMark = (id,update) => {P.state.marks[id]={...P.mark(id),...update};P.save();P.refresh({preserveBase:false});};
P.actions['secure-material'] = (id,button) => {const secured=!P.mark(id).secured;if(secured)P.success(button);P.setMark(id,{secured});};
P.actions['reader-tab'] = value => {P.state.readerTabs[P.route.material]=Number(value);P.state.positions[P.route.path]=0;P.save();P.refresh({resetSheet:true});};
P.actions['material-history'] = id => {
  const attempts=P.state.attempts.filter(a=>a.material===id);
  P.dialog('История проверок',`<p class="muted">${P.material(id).title}</p>${attempts.map(a=>`<div class="attempt"><div class="row between"><strong>${P.grades[a.grade]}</strong><span class="subtle">${P.date(a.at,true)}</span></div>${a.note?`<p class="muted">${P.esc(a.note)}</p>`:''}</div>`).join('')||'<p class="empty">Проверок пока нет.</p>'}`);
};

P.trainer = route => {
  // Older profiles kept the last single check in the series slot.
  if(P.state.trainer?.mode==='single'){
    P.state.singleCheck??=P.state.trainer;
    P.state.trainer=null;
    P.save();
  }
  const key=route.single?'singleCheck':'trainer';
  let run=P.state[key]?.scope===route.path?P.state[key]:null;
  if(run&&!(P.subject(run.subject)&&Array.isArray(run.ids)&&Array.isArray(run.results)&&
    Number.isInteger(run.index)&&run.index>=0&&run.index<=run.ids.length&&
    run.ids.every(id=>{
      const item=P.material(id);
      return item?.kind==='theory'&&P.topic(item.topic_id)?.subject_id===run.subject;
    }))){
    P.state[key]=run=null;
    P.save();
  }
  if(route.single&&(!run||run.index>=run.ids.length)) {
    run={scope:route.path,subject:route.subject,mode:'single',ids:[route.single],index:0,revealed:false,grade:null,note:'',results:[]};
    P.state.singleCheck=run; P.save();
  }
  return run;
};
P.views.cards = route => {
  const run=P.trainer(route), s=P.subject(run?.subject||route.subject)||P.subjects[0];
  const title=route.single?'Самопроверка':'Карточки';
  let content;
  if(!run) content=`<form class="surface pad stack trainer-setup" data-form="train"><div class="trainer-fields"><label class="field">Дисциплина<select name="subject" data-range-subject>${P.subjects.map(x=>`<option value="${x.id}" ${x.id===s.id?'selected':''}>${P.esc(x.short)}</option>`).join('')}</select></label><label class="field">С билета<input name="first" type="number" min="1" value="1" required></label><label class="field">По билет<input name="last" type="number" min="1" value="${P.lastTicket(s.id)}" required></label></div><label class="field">Режим<select name="mode"><option value="random">Случайное повторение</option><option value="targeted">По последним ошибкам</option></select></label><div class="row"><button class="button primary">Начать серию</button></div></form>`;
  else if(run.index>=run.ids.length) content=`<section class="surface pad stack trainer-setup"><h2>Итог серии</h2><p class="muted">Проверено: ${run.results.length} из ${run.ids.length}</p><div class="status-list">${P.grades.map((g,i)=>`<div class="row between"><span>${g}</span><b>${run.results.filter(r=>r===i).length}</b></div>`).join('')}</div><div class="row">${P.button('Новая серия','reset-training','','primary')}${P.link('К дисциплинам',P.path('study'),'quiet')}</div></section>`;
  else {
    const m=P.material(run.ids[run.index]);
    content=`<section class="surface trainer-surface stack"><div class="row between"><span class="muted numeric">${P.esc(s.short)}${route.single?'':` · ${run.index+1} из ${run.ids.length}`}</span>${run.mode==='targeted'?'<span class="subtle">По последним ошибкам</span>':''}</div><div class="flash-scene"><div class="flash-face ${run.revealed?'answer':'question'} ${P.flip?'is-flipping':''}"><div class="subtle">${run.revealed?'Ответ':'Вопрос'}</div><h2>${P.esc(m.title)}</h2>${run.revealed?`<div class="prose" style="margin-top:16px">${P.prose(m.main)}</div>`:`<div class="row">${P.button('Перевернуть карточку','reveal-card','','primary')}</div>`}</div></div>${run.revealed?`<div class="grade-grid">${P.grades.map((g,i)=>P.button(g,'grade-card',i,'',`aria-pressed="${run.grade===i}"`)).join('')}</div>${run.grade!==null&&run.grade!==0?`<label class="field">Что не удалось вспомнить? <textarea data-attempt-note placeholder="Необязательно">${P.esc(run.note)}</textarea></label>`:''}${!route.single||run.grade!==null?`<div class="row">${P.button(route.single?'Сохранить и к билету':run.index===run.ids.length-1?'Сохранить и подвести итог':'Сохранить и дальше','save-attempt','','primary',run.grade===null?'disabled':'')}</div>`:''}`:''}</section>`;
  }
  P.flip=false;
  return `<section class="page training-page"><header class="page-head"><h1 tabindex="-1">${title}</h1>${run&&!route.single&&run.index<run.ids.length?P.button('Закончить серию','end-training','','quiet'):''}</header>${content}</section>`;
};
P.lastTicket = id => Math.max(1,...P.items(id)
  .filter(m=>m.kind==='theory'&&m.topic_id!=='ma-archive-supplement')
  .map(m=>m.number));
P.forms.train = ({subject,first,last,mode}) => {
  const items=P.items(subject).filter(m=>m.kind==='theory'&&m.number>=Number(first)&&m.number<=Number(last));
  if(!items.length){P.notify('В этом диапазоне нет билетов.');return;}
  if(mode==='random') for(let i=items.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[items[i],items[j]]=[items[j],items[i]];}
  else {
    const priority=m=>P.state.attempts.find(a=>a.material===m.id)?.grade||0;
    items.sort((a,b)=>priority(b)-priority(a)||a.number-b.number);
  }
  P.state.trainer={scope:P.route.path,subject,mode,ids:items.map(m=>m.id),index:0,revealed:false,grade:null,note:'',results:[]};
  P.save();
  if(!P.timer('study')&&!P.running()) return P.run('study',{limit:6000,subject,label:P.subject(subject).title});
  else P.refresh({resetPage:true});
};
P.actions['reveal-card'] = () => {const run=P.trainer(P.route);if(!run)return;run.revealed=true;P.flip=true;P.save();P.refresh();};
P.actions['grade-card'] = (value,button) => {const run=P.trainer(P.route);if(!run)return;run.grade=Number(value);if(run.grade===0){P.success(button);if(P.route.single){P.actions['save-attempt']();return;}}P.save();P.refresh();document.querySelector('[data-attempt-note]')?.focus();};
P.actions['save-attempt'] = () => {
  const run=P.trainer(P.route);if(!run||!run.revealed||run.grade===null||!run.ids[run.index])return;
  P.state.attempts.unshift({id:P.uid(),material:run.ids[run.index],grade:run.grade,note:run.grade===0?'':run.note.trim(),at:new Date().toISOString()});
  if(P.route.single){P.state.singleCheck=null;P.save();P.actions.back();return;}
  run.results.push(run.grade);run.index++;run.revealed=false;run.grade=null;run.note='';P.save();P.refresh({resetPage:true});
};
P.actions['reset-training'] = () => {P.state.trainer=null;P.save();P.refresh({resetPage:true});};
P.actions['end-training'] = () => {
  const run=P.trainer(P.route);if(!run)return;
  P.ask('Закончить серию?','Сохранённые ответы останутся в истории. Учебное занятие управляется отдельно.','Закончить',()=>{run.index=run.ids.length;P.save();P.refresh({resetPage:true});});
};
document.addEventListener('change',event=>{
  const target=event.target;
  if(target.matches('[data-material-mark]')) {const level=Number(target.value);if(level===2&&P.mark(target.dataset.materialMark).level!==2)P.success(target);P.setMark(target.dataset.materialMark,{level});document.querySelector('[data-material-mark]')?.focus({preventScroll:true});}
  if(target.matches('[data-range-subject]')) target.form.elements.last.value=P.lastTicket(target.value);
});
document.addEventListener('input',event=>{
  if(!event.target.matches('[data-attempt-note]'))return;
  const run=P.trainer(P.route);
  if(run){run.note=event.target.value;P.save();}
});
