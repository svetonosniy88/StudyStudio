'use strict';
// The view owns interaction drafts; Python owns durable records and clocks.
P.desktopBoot = async () => {
  const errorBar=document.createElement('div');errorBar.id='desktop-error';errorBar.hidden=true;
  errorBar.style.cssText='position:fixed;bottom:12px;left:50%;transform:translateX(-50%);z-index:10000;max-width:90vw;padding:14px 20px;background:#422f36;border-radius:14px;color:#fff;box-shadow:0 4px 20px #0008';
  document.body.append(errorBar);
  const fail=error=>{errorBar.hidden=false;errorBar.textContent='Не сохранено: '+error.message+' ';const retry=document.createElement('button');retry.textContent='Повторить';retry.className='button small';retry.onclick=()=>P.flush().catch(fail);errorBar.append(retry);};
  try {
    const channel=await new Promise(resolve=>new QWebChannel(qt.webChannelTransport,resolve));
    const host=channel.objects.desktop;
    P.native=(name,data={})=>new Promise((resolve,reject)=>host.command(name,JSON.stringify(data),raw=>{
      try{const response=JSON.parse(raw);if(!response.ok)throw Error(response.error);resolve(response.result);}catch(error){reject(error);}
    }));
    const initial=await P.native('bootstrap',{state:P.seed(),catalogue:{topics:P.topics,materials:P.materials}});
    P.state=initial.state;P.revision=initial.revision;P.formDrafts=P.state.formDrafts||{};
    P.initJournal();
    const catalogue=data=>{P.subjects=data.subjects;P.topics=data.topics;P.materials=data.materials;};
    catalogue(initial.catalogue);
    const keys=['tasks','workouts','advice','marks','attempts','sessions','journal','diaryDrafts','openTopics','readerTabs','positions','recommendations','trainer','singleCheck','selectedTask','workoutId','meditationMinutes','analytics','formDrafts','route','dialogDraft'];
    const snapshot=()=>Object.fromEntries(keys.map(key=>[key,JSON.stringify(P.state[key]??null)]));
    let saved=snapshot(),pending=null,ready=false;
    let clockInterval;
    const clockState=timers=>{
      P.state.timers=timers;
      P.clockSample=performance.now();
      if(P.running()) clockInterval ??= setInterval(()=>P.tick(),100);
      else {
        clearInterval(clockInterval);
        clockInterval=undefined;
      }
    };
    clockState(P.state.timers);
    P.elapsed=slot=>slot?Math.min(slot.limit??Infinity,slot.elapsed+(slot.since===null?0:Math.max(0,(performance.now()-P.clockSample)/1000))):0;
    P.flush=()=>{
      if(pending)return pending;
      pending=(async()=>{
        for(;;){
          const next=snapshot(),changed=keys.filter(key=>next[key]!==saved[key]);
          if(!changed.length)break;
          const changes=Object.fromEntries(changed.map(key=>[key,JSON.parse(next[key])]));
          const knownSessions=changed.includes('sessions')?JSON.parse(saved.sessions).map(s=>s.id):undefined;
          const result=await P.native('save',{revision:P.revision,changes,knownSessions});
          P.revision=result.revision;
          for(const key of changed)saved[key]=next[key];
          if(result.timers)clockState(result.timers);
        }
        errorBar.hidden=true;
      })().finally(()=>{pending=null;});
      return pending;
    };
    P.save=()=>{if(ready)queueMicrotask(()=>P.flush().catch(fail));return true;};
    const originalCollect=P.collect;
    const restoredDialog=P.state.dialogDraft;
    P.collect=()=>{originalCollect();P.state.formDrafts=P.formDrafts;P.state.route=P.route?.path||P.path();const dialog=document.querySelector('#dialog-layer form[data-form]');P.state.dialogDraft=dialog?{form:dialog.dataset.form,value:dialog.dataset.value||'',data:Object.fromEntries(new FormData(dialog))}:null;P.save();};
    let commandBusy=false;
    const timerCommand=async(action,kind,extra={})=>{
      if(commandBusy)return null;
      commandBusy=true;
      try{
        await P.flush();
        const result=await P.native('timer',{action,kind,...extra});
        clockState(result.timers);
        if(result.sessions){
          P.state.sessions=result.sessions;
          saved.sessions=JSON.stringify(result.sessions);
        }
        return result.event;
      }finally{commandBusy=false;}
    };
    P.run=async(kind,attrs={})=>{
      const start=async()=>{await timerCommand('start',kind,{attrs,switch:true});P.refresh();};
      const other=['study','work'].find(k=>k!==kind&&P.timer(k)?.since!==null&&P.timer(k));
      if(kind!=='meditation'&&other)P.ask('Переключить занятие?','Текущий таймер останется на паузе.','Поставить на паузу и начать',()=>start().catch(fail));
      else await start();
    };
    P.pause=async kind=>{await timerCommand('pause',kind);P.refresh();};
    P.finish=async kind=>timerCommand('finish',kind);
    P.actions['toggle-timer']=async kind=>{if(P.timer(kind)?.since===null)await P.run(kind);else await P.pause(kind);};
    P.actions['start-work']=async()=>{P.ensureTask();await P.run('work');};
    P.actions['start-study']=async id=>{
      if(P.timer('study')){P.actions['study-menu']();return;}
      if(!P.subject(id)){P.dialog('Начать занятие','<div class="stack">'+P.subjects.map(s=>P.button(P.esc(s.title),'start-study',s.id)).join('')+'</div>');return;}
      P.closeDialog();await P.run('study',{subject:id});
    };
    P.actions['study-extend']=async value=>{await timerCommand('extend','study',{minutes:Number(value)});P.closeDialog();P.refresh();};
    P.actions['study-finish']=async()=>{const event=await P.finish('study');if(event){P.refresh();P.sessionSummary(P.state.sessions.find(s=>s.id===event.id));}};
    P.actions['stop-work']=async()=>{const event=await P.finish('work');if(event){P.refresh();P.sessionSummary(P.state.sessions.find(s=>s.id===event.id));}};
    P.actions['start-meditation']=async()=>{P.meditationFinished=false;await P.run('meditation');};
    P.actions['finish-meditation']=async()=>{if(await P.finish('meditation')){P.meditationFinished=true;P.refresh();}};
    P.forms['correct-time']=async(data,form)=>{
      const kind=form.dataset.value;
      if(P.timer(kind)?.id!==form.dataset.session)return;
      await timerCommand('correct',kind,{seconds:Number(data.minutes)*60+Number(data.seconds)});
      if(form.closest('.clock-pop')) P.actions['clock-editor-close']();
      P.closeDialog();P.refresh();
    };
    P.tick=()=>{
      document.querySelectorAll('[data-clock]').forEach(el=>{
        const kind=el.dataset.clock,slot=P.timer(kind),fallback=Number(el.dataset.fallback||0);
        const value=P.clock(kind==='work'?P.elapsed(slot):slot?slot.limit-P.elapsed(slot):fallback,kind==='work');
        if(el.textContent!==value)el.textContent=value;
      });
      const cue=document.querySelector('[data-breath]');
      if(cue){cue.setAttribute('aria-label',P.breath());cue.querySelectorAll('[data-breath-phase]').forEach(el=>el.style.opacity=P.breathOpacity(Number(el.dataset.breathPhase)));}
    };
    host.clocksChanged.connect(raw=>{
      const data=JSON.parse(raw);if(data.error){fail(Error(data.error));return;}
      const previous=P.timer('meditation'),prior=JSON.stringify(Object.values(P.state.timers).map(s=>s&&[s.id,s.since!==null,s.expired]));
      clockState(data.timers);
      const next=JSON.stringify(Object.values(data.timers).map(s=>s&&[s.id,s.since!==null,s.expired]));
      if(ready&&prior!==next){
        if(previous&&!P.timer('meditation')){
          P.meditationFinished=true;
          P.flush().then(()=>P.native('history')).then(sessions=>{P.state.sessions=sessions;saved.sessions=JSON.stringify(sessions);P.refresh();P.notify('Сеанс медитации завершён.');}).catch(fail);
        }else{P.refresh();if(P.timer('study')?.expired)P.studyExpiry();}
      }
    });
    P.download=async(filename,content)=>{await P.flush();await P.native('export-text',{filename,text:content});};
    const fullscreenButton=P.$('fullscreen');
    const showFullscreenState=active=>{
      const label=active?'Выйти из полноэкранного режима':'Полноэкранный режим';
      fullscreenButton.setAttribute('aria-pressed',String(active));
      fullscreenButton.setAttribute('aria-label',label);
      fullscreenButton.title=label+' (F11)';
    };
    host.fullscreenChanged.connect(showFullscreenState);
    showFullscreenState(initial.fullscreen);
    P.actions['toggle-fullscreen']=()=>P.native('toggle-fullscreen');
    P.catalogueApply=async(kind,row)=>{
      await P.flush();const result=await P.native('catalogue',{kind,row});catalogue(result.catalogue);
      P.state.marks=result.marks;saved.marks=JSON.stringify(result.marks);P.closeDialog();P.refresh({preserveBase:false});
    };
    P.installCatalogueEditor();
    // Await command failures without losing the unsaved local draft.
    for(const registry of [P.actions,P.forms])for(const [key,handler] of Object.entries(registry))registry[key]=(...args)=>{
      try{const result=handler(...args);if(result?.catch)result.catch(fail);return result;}catch(error){fail(error);}
    };
    window.desktopClose=()=>{
      if(document.activeElement?.matches('.diary-task-edit'))document.activeElement.blur();
      P.collect();P.flush().then(()=>P.native('close-ready')).catch(error=>{fail(error);P.native('close-cancel').catch(()=>{});});
      return true;
    };
    if(P.state.route)history.replaceState({sq:true},'',P.state.route);
    ready=true;P.render(P.parseRoute(location.hash));P.tick();
    document.addEventListener('input',()=>{clearTimeout(P.draftSave);P.draftSave=setTimeout(()=>{P.collect();},350);});
    if(restoredDialog){
      const actions={'advice':'edit-advice','catalogue-topic':'edit-topic','catalogue-material':'edit-material','journal-session':'journal-session','diary-task':'diary-template'};
      const action=actions[restoredDialog.form];
      let value=restoredDialog.value;
      if(action==='edit-material'&&!value)value=P.topic(restoredDialog.data.topic_id)?.subject_id||P.route.subject;
      if(restoredDialog.form==='session-density'){
        const session=P.state.sessions.find(s=>s.id===value);if(session)P.sessionSummary(session);
      }else if(action)P.actions[action](value);
      const form=document.querySelector('#dialog-layer form');
      if(form){for(const [key,value] of Object.entries(restoredDialog.data))if(form.elements[key])form.elements[key].value=value;
        form.dispatchEvent(new Event('input',{bubbles:true}));}
    }
    window.studioReady=true;
  }catch(error){fail(error);}
};

P.installCatalogueEditor=()=>{
  const material=P.views.material;
  P.views.material=route=>material(route).replace('<div class="reader-controls">','<div class="reader-controls">'+P.button('⋯','edit-material',route.material,'quiet icon-only','title="Редактировать материал"'));
  P.actions['edit-topic']=subject=>P.dialog('Новая тема','<form class="stack" data-form="catalogue-topic" data-value="'+subject+'"><label class="field">Название<input name="title" required maxlength="500" autofocus></label><button class="button primary">Добавить</button></form>');
  P.forms['catalogue-topic']=({title},form)=>P.catalogueApply('topic',{id:P.uid(),title,subject_id:form.dataset.value});
  P.actions['edit-material']=id=>{
    const item=P.material(id),subject=item?P.owner(item):id,topics=P.topics.filter(t=>t.subject_id===subject);
    if(!topics.length){P.notify('Сначала добавьте тему.');return;}
    const theories=P.items(subject).filter(m=>m.kind==='theory');
    P.dialog(item?'Редактировать материал':'Новый материал','<form class="stack" data-form="catalogue-material" data-value="'+(item?.id||'')+'"><div class="row"><label class="field">Тема<select name="topic_id" '+(item?'disabled':'')+'>'+topics.map(t=>'<option value="'+t.id+'" '+(t.id===item?.topic_id?'selected':'')+'>'+P.esc(t.title)+'</option>').join('')+'</select></label><label class="field">Вид<select name="kind" '+(item?'disabled':'')+'><option value="theory">Теория</option><option value="practice" '+(item?.kind==='practice'?'selected':'')+'>Практика</option></select></label></div><label class="field">Название<input name="title" maxlength="500" required value="'+P.esc(item?.title||'')+'"></label><label class="field">Вопрос<textarea name="question">'+P.esc(item?.question||'')+'</textarea></label><label class="field">Ответ / задания · Markdown<textarea name="main" rows="8" required>'+P.esc(item?.main||'')+'</textarea></label><label class="field">Объяснение<textarea name="explanation" rows="4">'+P.esc(item?.explanation||'')+'</textarea></label><label class="field">Связанная теория для практики<select name="requires" multiple>'+theories.map(m=>'<option value="'+m.id+'" '+(item?.requires?.includes(m.id)?'selected':'')+'>'+P.esc(m.title)+'</option>').join('')+'</select></label><button class="button primary">Сохранить</button></form>');
  };
  P.forms['catalogue-material']=(data,form)=>{
    const old=P.material(form.dataset.value),kind=old?.kind||data.kind;
    const selected=kind==='practice'?[...form.elements.requires.selectedOptions].map(o=>o.value):[];
    const previous=old?.requires||[];
    const requires=[...previous.filter(id=>selected.includes(id)),...selected.filter(id=>!previous.includes(id))];
    return P.catalogueApply('material',{...data,id:old?.id||P.uid(),topic_id:old?.topic_id||data.topic_id,kind,requires});
  };
};
