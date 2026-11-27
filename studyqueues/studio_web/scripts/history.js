'use strict';

P.historyPage=0;
P.historyEvents = () => {
  const {kind,days}=P.state.analytics;
  const from=new Date();from.setHours(0,0,0,0);from.setDate(from.getDate()-days+1);
  const to=new Date();to.setHours(23,59,59,999);
  const events=[...P.state.sessions,...P.state.workouts.map(w=>({...w,kind:'workout',label:w.title}))].map(event=>{
    if(!event.journalDate)return event;
    const date=new Date(event.at),day=new Date(event.journalDate+'T12:00:00');
    day.setHours(date.getHours(),date.getMinutes(),date.getSeconds(),date.getMilliseconds());
    return {...event,at:day.toISOString()};
  });
  return events.filter(e=>(kind==='all'?productive(e):kind===e.kind)&&new Date(e.at)>=from&&new Date(e.at)<=to)
    .sort((a,b)=>new Date(b.at)-new Date(a.at));
};
P.actions['delete-session'] = id => {
  const index=P.state.sessions.findIndex(e=>e.id===id);if(index<0)return;
  const [session]=P.state.sessions.splice(index,1);P.save();P.refresh();
  P.offerUndo('Занятие удалено',()=>{P.state.sessions.splice(Math.min(index,P.state.sessions.length),0,session);P.save();P.refresh();});
};
P.localDateInput = iso => {
  const date=new Date(iso);
  return new Date(date-date.getTimezoneOffset()*60000).toISOString().slice(0,16);
};
P.historyRecord = event => {
  const workout=event.kind==='workout';
  const title=workout?event.title:event.kind==='study'?P.subject(event.subject)?.title||event.label:event.label;
  const meta=workout?event.exercises.length+' упражн.':P.duration(event.seconds);
  let detail;
  if(workout){
    detail='<div class="history-exercises">'+event.exercises.map(ex=>'<div><strong>'+P.esc(ex.title)+'</strong><p class="muted">'+P.esc(ex.sets.map(row=>P.setText(ex,row)).filter(Boolean).join(' / ')||'Записей пока нет')+'</p></div>').join('')+'</div>'+P.button('Открыть тренировку','history-workout',event.id,'quiet');
  }else{
    const segments=event.segments?.length?'<div class="session-segments">'+event.segments.map(part=>'<div class="row between"><span>'+P.esc(part.label)+'</span><span class="numeric subtle">'+P.duration(part.seconds)+'</span></div>').join('')+'</div>':'';
    detail=segments+'<form data-form="history-edit" data-value="'+event.id+'" class="stack"><div class="history-fields"><label class="field">Дата и время<input name="at" type="datetime-local" value="'+P.localDateInput(event.at)+'" required></label><label class="field">Учтено, минут<input name="minutes" type="number" min="0" step="any" value="'+Number((event.seconds/60).toFixed(4))+'" required></label></div>'+(event.kind!=='meditation'?'<label class="field">Плотность<input name="density" type="text" inputmode="decimal" placeholder="3" value="'+P.esc(event.density??3)+'"></label>':'')+'<label class="field">Заметка<textarea name="note" maxlength="3000" placeholder="Что получилось, на чём остановился">'+P.esc(event.note||'')+'</textarea></label><div class="row"><button class="button primary small">Сохранить</button>'+P.button('Сохранить Markdown','export-session',event.id,'quiet small')+'<span class="spacer"></span>'+P.button('Удалить','delete-session',event.id,'quiet danger small')+'</div></form>';
  }
  return '<details class="history-record" data-local-details="history-'+event.id+'"><summary><span class="history-kind">'+P.icon(event.kind)+'</span><span class="history-label"><strong>'+P.esc(title)+'</strong><span class="subtle">'+new Date(event.at).toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'})+' · '+P.labels[event.kind]+'</span></span><span class="history-duration numeric">'+meta+'</span>'+P.icon('down')+'</summary><div class="history-detail">'+detail+'</div></details>';
};
P.trainingTotals = events => {
  const totals={distance:0,minutes:0,volume:0};
  for(const workout of events.filter(e=>e.kind==='workout')){
    for(const exercise of workout.exercises){
      for(const row of exercise.sets){
        if(P.exerciseKind(exercise)==='cardio'){totals.distance+=Number(row.distance)||0;totals.minutes+=Number(row.minutes)||0;}
        if(P.exerciseKind(exercise)==='strength')totals.volume+=(Number(row.weight)||0)*(Number(row.reps)||0);
      }
    }
  }
  return [['distance','Кардио, км'],['minutes','Кардио, мин'],['volume','Силовой объём, кг']]
    .filter(([key])=>totals[key]>0).map(([key,label])=>'<div><span class="subtle">'+label+'</span><strong class="numeric">'+totals[key].toLocaleString('ru-RU',{maximumFractionDigits:1})+'</strong></div>').join('');
};
function historyScale(peak, time){
  const unit=time?(peak>=3*3600?3600:peak>=60||!peak?60:1):1;
  const wanted=Math.max(1,peak/unit/4);
  const magnitude=10**Math.floor(Math.log10(wanted));
  const steps=time&&unit===60?[1,2,5,10,15,30,60]:[1,2,5,10].map(n=>n*magnitude);
  const step=(steps.find(n=>n>=wanted)||steps.at(-1))*unit;
  const divisions=Math.max(1,Math.ceil(peak/step));
  const suffix=time?(unit===3600?' ч':unit===60?' мин':' с'):'';
  const labels=Array.from({length:divisions+1},(_,i)=>(divisions-i)*step/unit+suffix);
  return {limit:divisions*step,divisions,labels};
}
function scaledChart(bars,scale,days,description,dates){
  return '<div class="history-plot" style="--divisions:'+scale.divisions+';--days:'+days+'"><div class="history-axis numeric" aria-hidden="true">'+
    scale.labels.map(label=>'<span>'+label+'</span>').join('')+'</div><div class="history-time-chart" role="group" aria-label="'+description+'">'+bars+'</div>'+dates+'</div>';
}
const timeSeries = [
  ['study','Строгий режим'],
  ['work','Свободный режим'],
  ['manual','Вручную'],
];
P.historyChart = (events, days, kind) => {
  const today = new Date();
  const byDay = new Map();
  const buckets = Array.from({length:days}, (_,index) => {
    const day = new Date(today.getFullYear(), today.getMonth(), today.getDate()-days+1+index);
    const bucket = {day, count:0, total:0, study:0, work:0, manual:0};
    byDay.set(P.dayKey(day), bucket);
    return bucket;
  });
  for(const event of events){
    const bucket = byDay.get(P.dayKey(new Date(event.at)));
    if(!bucket) continue;
    bucket.count++;
    if(productive(event)){
      const seconds = Number(event.seconds)||0;
      bucket[event.kind] += seconds;
      bucket.total += seconds;
    }
  }
  const dates = '<div class="row between subtle"><span>'+P.date(buckets[0].day.toISOString())+'</span><span>Сегодня</span></div>';
  if(kind!=='all'){
    const scale=historyScale(Math.max(...buckets.map(bucket=>bucket.count)),false);
    const bars=buckets.map(({day,count})=>'<div class="history-time-slot" title="'+P.date(day.toISOString())+' · '+count+'">'+
      (count?'<div class="history-time-bar count-bar" style="--time-height:'+100*count/scale.limit+'%"></div>':'')+'</div>').join('');
    return '<p class="history-time-key subtle">Занятий за день</p>'+scaledChart(bars,scale,days,'Количество занятий по дням',dates);
  }

  const max = Math.max(...buckets.map(bucket=>bucket.total));
  const scale=historyScale(max,true);
  const bars = buckets.map(bucket=>{
    const {day,total}=bucket;
    const breakdown=timeSeries.filter(([key])=>bucket[key]>0);
    const label = [P.date(day.toISOString()),...breakdown.map(([key,name])=>name+': '+P.duration(bucket[key])),
      'Всего: '+P.duration(total)].join(' · ');
    const height = 100*total/scale.limit;
    return '<div class="history-time-slot" title="'+P.esc(label)+'" role="img" aria-label="'+P.esc(label)+'">'+
      (total?'<div class="history-time-bar" style="--time-height:'+height+'%">'+
        breakdown.map(([key])=>'<span class="history-time-'+key+'" style="flex-grow:'+bucket[key]+'"></span>').join('')+
        '</div>':'')+'</div>';
  }).join('');
  return '<div class="row history-time-key">'+timeSeries.map(([key,label])=>
    '<span><i class="history-time-'+key+'"></i>'+label+'</span>').join('')+'</div>'+
    scaledChart(bars,scale,days,'Продуктивное время по дням',dates);
};
P.views.analytics = () => {
  const events=P.historyEvents(),{kind,days}=P.state.analytics;
  const pages=Math.max(1,Math.ceil(events.length/20));P.historyPage=Math.min(P.historyPage,pages-1);
  const shown=events.slice(P.historyPage*20,P.historyPage*20+20);
  const seconds=events.reduce((n,e)=>n+(e.seconds||0),0);
  const manualSeconds=kind==='all'?events.reduce((sum,e)=>sum+(e.kind==='manual'?e.seconds:0),0):0;
  const manualTime=manualSeconds?'<span class="subtle">Из них вручную · '+P.duration(manualSeconds)+'</span>':'';
  let date='',journal='';
  for(const event of shown){
    const key=P.dayKey(new Date(event.at));
    if(key!==date){date=key;journal+='<h3 class="history-date">'+P.date(event.at)+'</h3>';}
    journal+=P.historyRecord(event);
  }
  const categories=['all','study','work','workout','meditation'];
  return '<section class="page analytics-page"><header class="page-head"><h1 tabindex="-1">Аналитика</h1></header><div class="analytics-controls"><div class="segmented">'+categories.map(c=>P.button(c==='all'?'Всё':P.labels[c],'analytics-kind',c,'','aria-pressed="'+(kind===c)+'"')).join('')+'</div><div class="segmented">'+[7,30,90].map(n=>P.button(n+' дней','analytics-days',n,'','aria-pressed="'+(days===n)+'"')).join('')+'</div></div>'+
    '<section class="glass pad history-overview"><div class="history-totals"><div><span class="subtle">Занятий</span><strong class="numeric">'+events.length+'</strong></div><div><span class="subtle">'+(kind==='workout'?'Упражнений':kind==='all'?'Продуктивное время':'Время занятий')+'</span><strong class="numeric">'+(kind==='workout'?events.reduce((n,w)=>n+w.exercises.length,0):P.duration(seconds))+'</strong>'+manualTime+'</div>'+(kind==='workout'?P.trainingTotals(events):'')+'</div>'+P.historyChart(events,days,kind)+'</section>'+
    '<section class="surface pad history-journal"><div class="row between"><h2>Журнал</h2><span class="subtle">'+(events.length?events.length+' записей':'')+'</span></div>'+(journal||'<p class="empty">За этот период занятий пока нет.</p>')+
    (pages>1?'<div class="row between history-pagination">'+P.button('Раньше','history-page',P.historyPage+1,'quiet',P.historyPage===pages-1?'disabled':'')+'<span class="subtle">'+(P.historyPage+1)+' / '+pages+'</span>'+P.button('Позже','history-page',P.historyPage-1,'quiet',P.historyPage===0?'disabled':'')+'</div>':'')+'</section>'+
    (kind==='work'?'<details class="surface pad completed-history"><summary>Выполненные задачи</summary>'+P.state.tasks.filter(t=>t.done).map(t=>'<div class="log-item"><span>'+P.esc(t.title)+'</span>'+P.button('Вернуть','reopen-task',t.id,'quiet small')+'</div>').join('')+'</details>':'')+'</section>';
};
P.actions['analytics-kind'] = kind => {P.state.analytics.kind=kind;P.historyPage=0;P.save();P.refresh();};
P.actions['analytics-days'] = days => {P.state.analytics.days=Number(days);P.historyPage=0;P.save();P.refresh();};
P.actions['history-page'] = page => {P.historyPage=Number(page);P.refresh({resetPage:true});};
P.actions['history-workout'] = id => {P.state.workoutId=id;P.save();P.go(P.path('workout'));};
P.forms['history-edit'] = ({at,minutes,note,density},form) => {
  const event=P.state.sessions.find(e=>e.id===form.dataset.value),date=new Date(at),seconds=Number(minutes)*60;
  if(!event||!Number.isFinite(date.getTime())||!Number.isFinite(seconds)||seconds<0)return;
  if(form.elements.density){
    const value=String(density).trim()?Number(String(density).replace(',','.')):3;
    form.elements.density.setCustomValidity(P.workCoefficient(value)===null?'Введите плотность от 1 до 5.':'');
    if(!form.reportValidity())return;event.density=value;
  }
  if(at!==P.localDateInput(event.at)){event.at=date.toISOString();if(['study','work','manual'].includes(event.kind))event.journalDate=P.journalDate(date);}
  event.note=note.trim();
  if(Math.abs(event.seconds-seconds)>.01){event.seconds=seconds;if(event.segments)event.segments=P.workSegments({...event,task:null,label:'Коррекция времени'},seconds);}
  P.save();P.refresh();P.notify('Запись сохранена');
};
document.addEventListener('input',event=>{
  if(event.target.matches('[data-form="history-edit"] [name="density"]'))event.target.setCustomValidity('');
});
P.actions['export-session'] = id => {
  const e=P.state.sessions.find(event=>event.id===id);if(!e)return;
  const lines=['# '+e.label,'',P.date(e.at,true)+' · '+P.duration(e.seconds),''];
  for(const part of e.segments||[])lines.push('- '+part.label+' — '+P.duration(part.seconds));
  if(e.note)lines.push('',e.note);
  P.download('StudyQueues-'+e.at.slice(0,10)+'.md',lines.join('\n'),'text/markdown;charset=utf-8');
};
