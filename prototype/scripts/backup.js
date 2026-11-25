'use strict';

P.download = (name,text,type) => {
  const url=URL.createObjectURL(new Blob([text],{type})),a=document.createElement('a');
  a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
P.actions['data-settings'] = () => {
  let restore=false;try{restore=!!localStorage.getItem(P.storageKey+'-before-import');}catch{}
  P.dialog('Данные', '<div class="stack"><p class="muted">Хранятся в этом браузере. Копию можно перенести на другой компьютер.</p>'+
    P.button('Сохранить копию','export-backup','','primary')+
    '<label class="button quiet import-label">Загрузить копию<input type="file" accept=".json,application/json" data-import-backup hidden></label>'+
    (restore?P.button('Вернуть данные до последнего импорта','restore-backup','','quiet'):'')+'</div>');
};
P.backupState = () => {
  const state=structuredClone(P.state);
  for(const kind of Object.keys(state.timers)){
    const slot=state.timers[kind];if(slot){slot.elapsed=P.elapsed(P.timer(kind));slot.since=null;}
  }
  return state;
};
P.actions['export-backup'] = () => {
  P.collect();P.download('StudyQueues-'+new Date().toISOString().slice(0,10)+'.json',JSON.stringify({format:'StudyQueues.prototype',version:1,createdAt:new Date().toISOString(),state:P.backupState()},null,2),'application/json');
};
P.validateBackup = file => {
  const fail=()=>{throw Error('Файл не похож на полную копию StudyQueues.');};
  const object=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
  const text=v=>typeof v==='string';
  const number=v=>Number.isFinite(v)&&v>=0;
  const date=v=>text(v)&&Number.isFinite(new Date(v).getTime());
  const list=(v,test)=>Array.isArray(v)&&v.every(test);
  const unique=items=>new Set(items.map(x=>x.id)).size===items.length;
  const record=v=>object(v)&&text(v.id)&&/^[a-zA-Z0-9_-]+$/.test(v.id);
  const segment=v=>object(v)&&text(v.label)&&number(v.seconds)&&(v.task===null||text(v.task));
  if(!object(file)||file.format!=='StudyQueues.prototype'||file.version!==1||!object(file.state))fail();
  const s=file.state;
  for(const key of ['selectedTask','workoutId'])if(s[key]!==null&&!text(s[key]))fail();
  if(!list(s.tasks,t=>record(t)&&text(t.title)&&typeof t.done==='boolean')||!unique(s.tasks))fail();
  if(!list(s.sessions,e=>record(e)&&['study','work','manual','meditation'].includes(e.kind)&&date(e.at)&&text(e.label)&&number(e.seconds)&&(e.density===undefined||P.workCoefficient(e.density)!==null)&&(e.journalDate===undefined||P.validJournalDate(e.journalDate))&&(e.note===undefined||text(e.note))&&(e.segments===undefined||list(e.segments,segment)))||!unique(s.sessions))fail();
  const set=row=>object(row)&&Object.entries(row).every(([k,v])=>k==='note'||k==='unit'?text(v):number(v)||text(v));
  if(!list(s.workouts,w=>record(w)&&text(w.title)&&date(w.at)&&list(w.exercises,e=>record(e)&&text(e.title)&&[undefined,'strength','cardio','custom'].includes(e.kind)&&list(e.sets,set))&&unique(w.exercises))||!unique(s.workouts))fail();
  if(!list(s.advice,a=>record(a)&&text(a.title)&&text(a.text)&&text(a.category))||!unique(s.advice))fail();
  if(!list(s.attempts,a=>record(a)&&text(a.material)&&date(a.at)&&Number.isInteger(a.grade)&&a.grade>=0&&a.grade<4&&text(a.note)))fail();
  if(!object(s.marks)||!Object.values(s.marks).every(m=>object(m)&&[0,1,2].includes(m.level)&&typeof m.secured==='boolean'))fail();
  for(const key of ['openTopics','readerTabs','positions','recommendations'])if(!object(s[key]))fail();
  if(!Object.values(s.openTopics).every(v=>typeof v==='boolean')||!Object.values(s.readerTabs).every(v=>v===0||v===1)||!Object.values(s.positions).every(number))fail();
  if(!object(s.analytics)||!['all','study','work','workout','meditation'].includes(s.analytics.kind)||![7,30,90].includes(s.analytics.days))fail();
  if(!number(s.meditationMinutes)||s.meditationMinutes===0)fail();
  if(!object(s.timers))fail();
  for(const kind of ['study','work','meditation']){
    const timer=s.timers[kind];
    if(timer!==null&&(!record(timer)||!number(timer.elapsed)||!(timer.limit===null||number(timer.limit))||!text(timer.label)||(timer.segments!==undefined&&!list(timer.segments,segment))))fail();
  }
  if(s.trainer!==null){
    const t=s.trainer;
    if(!object(t)||!text(t.scope)||!text(t.subject)||!list(t.ids,id=>text(id)&&!!P.material(id))||!Number.isInteger(t.index)||t.index<0||t.index>t.ids.length||!list(t.results,n=>[0,1,2,3].includes(n))||!text(t.note)||typeof t.revealed!=='boolean'||![null,0,1,2,3].includes(t.grade))fail();
  }
  if(s.journal!==undefined){
    const j=s.journal;
    const journalItem=t=>record(t)&&(t.kind==='separator'||([undefined,'task'].includes(t.kind)&&text(t.title)&&typeof t.done==='boolean'))&&
      (t.templateId===undefined||(text(t.templateId)&&/^[a-zA-Z0-9_-]+$/.test(t.templateId)));
    if(!object(j)||!object(j.days)||!object(j.weeks))fail();
    if(j.template!==undefined&&(!list(j.template,journalItem)||!unique(j.template)))fail();
    for(const [day,entry] of Object.entries(j.days)){
      if(!P.validJournalDate(day)||!object(entry)||!text(entry.text)||!text(entry.bedtime)||!text(entry.wake)||!list(entry.tasks,journalItem)||!unique(entry.tasks))fail();
      for(const field of ['sleep','progress'])if(entry[field]!==''&&(!Number.isFinite(Number(entry[field]))||Number(entry[field])<1||Number(entry[field])>5))fail();
    }
    if(!Object.entries(j.weeks).every(([day,entry])=>P.validJournalDate(day)&&object(entry)&&text(entry.text)))fail();
  }
  const seed=P.seed();
  const state=Object.fromEntries(Object.keys(seed).map(key=>[key,structuredClone(s[key]===undefined?seed[key]:s[key])]));
  state.journal.template ||= [];
  for(const slot of Object.values(state.timers))if(slot)slot.since=null;
  return state;
};
P.importState = state => {
  try{
    localStorage.setItem(P.storageKey+'-before-import',JSON.stringify(P.backupState()));
    localStorage.setItem(P.storageKey,JSON.stringify(state));
  }catch{P.notify('Браузер не разрешил сохранить копию. Импорт не выполнен.');return;}
  P.closeDialog();
  P.state=state;P.formDrafts={};P.details={};P.historyPage=0;P.undoAction=null;P.undoTask=null;P.clockOpen=false;
  P.route=null;
  history.replaceState({sq:true},'',P.path());
  P.render(P.parseRoute(P.path()),{resetPage:true});
  P.notify('Данные загружены');
};
document.addEventListener('change',async event=>{
  if(!event.target.matches('[data-import-backup]'))return;
  const file=event.target.files[0];if(!file)return;
  try{
    const state=P.validateBackup(JSON.parse(await file.text()));
    P.ask('Загрузить копию?',state.tasks.length+' задач, '+state.sessions.length+' занятий и '+state.workouts.length+' тренировок заменят текущие данные. Текущая версия сохранится для возврата.','Загрузить',()=>P.importState(state));
  }catch{P.notify('Не удалось прочитать копию StudyQueues. Проверьте выбранный файл.');}
});
P.actions['restore-backup'] = () => {
  try{
    const state=P.validateBackup({format:'StudyQueues.prototype',version:1,state:JSON.parse(localStorage.getItem(P.storageKey+'-before-import'))});
    P.ask('Вернуть прежние данные?','Текущее состояние также сохранится для обратного переключения.','Вернуть',()=>P.importState(state));
  }catch{P.notify('Предыдущая копия недоступна.');}
};
