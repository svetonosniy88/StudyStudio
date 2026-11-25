'use strict';

P.workoutDays = () => [...P.state.workouts].sort((a,b)=>P.journalDate(b.at).localeCompare(P.journalDate(a.at)));
P.workout = () => P.state.workouts.find(w=>w.id===P.state.workoutId)||P.workoutDays()[0];
P.exercise = id => P.workout()?.exercises.find(e=>e.id===id);
P.exerciseKinds = {strength:'Силовое',cardio:'Кардио',custom:'Своя запись'};
P.exerciseFields = {
  strength:[['weight','кг'],['reps','повт.']],
  cardio:[['distance','км'],['minutes','мин']],
  custom:[['value','Значение'],['unit','Единица']],
};
P.exercisePresets = [
  ['Торс','Жим лёжа','Вертикальная тяга','Горизонтальная тяга'],
  ['Ноги','Присед в Смите','Жим ногами','Румынская тяга'],
  ['Руки','Сгибание рук с гантелями','Разгибание рук на блоке'],
  ['Кардио','Бег','Ходьба','Велосипед','Гребля'],
];
P.exerciseKind = ex => ex.kind||'strength';
P.previousExercise = ex => [...P.state.workouts].filter(w=>w.id!==P.workout()?.id&&w.at<P.workout().at)
  .sort((a,b)=>new Date(b.at)-new Date(a.at)).flatMap(w=>w.exercises).find(e=>e.title.toLocaleLowerCase()===ex.title.toLocaleLowerCase()&&P.exerciseKind(e)===P.exerciseKind(ex)&&e.sets.some(row=>P.setText(e,row)));
P.setText = (ex,row) => {
  if(P.exerciseKind(ex)==='cardio')return [row.distance?row.distance+' км':'',row.minutes?row.minutes+' мин':''].filter(Boolean).join(' · ');
  if(P.exerciseKind(ex)==='custom')return [row.value,row.unit,row.note].filter(Boolean).join(' ');
  return [row.weight?row.weight+' кг':'',row.reps?row.reps+' повт.':''].filter(Boolean).join(' × ');
};
P.exerciseCard = ex => {
  const kind=P.exerciseKind(ex),fields=P.exerciseFields[kind],previous=P.previousExercise(ex);
  const rows=ex.sets.map((row,i)=>{
    const inputs=fields.map(([field,label])=>{
      const text=field==='unit'||kind==='custom';
      return '<label class="set-field"><span>'+label+'</span><input aria-label="'+P.esc(ex.title)+' · '+label+' · '+(i+1)+'" '+(text?'type="text" maxlength="80"':'type="number" min="0" step="'+(field==='reps'?'1':'any')+'"')+' data-set-index="'+i+'" data-set-field="'+field+'" value="'+P.esc(row[field]??'')+'"></label>';
    }).join('');
    return '<div class="set-row"><span class="subtle numeric">'+(i+1)+'</span>'+inputs+
      '<label class="set-field set-note"><span>Заметка</span><input aria-label="Заметка к записи '+(i+1)+'" maxlength="500" data-set-index="'+i+'" data-set-field="note" value="'+P.esc(row.note||'')+'"></label>'+
      P.button(P.icon('close'),'remove-set',ex.id+':'+i,'quiet icon-only small row-remove','aria-label="Удалить запись"')+'</div>';
  }).join('');
  return '<article class="surface pad exercise" data-exercise="'+ex.id+'"><header class="row between"><h3>'+P.esc(ex.title)+'</h3><div class="row">'+
    P.button(P.icon('plus')+(kind==='strength'?' Подход':' Запись'),'add-set',ex.id,'quiet small')+
    P.button(P.icon('close'),'remove-exercise',ex.id,'quiet icon-only small row-remove','aria-label="Удалить упражнение"')+'</div></header>'+
    (previous?'<p class="previous-result subtle">В прошлый раз · '+P.esc(previous.sets.map(row=>P.setText(previous,row)).filter(Boolean).join(' / '))+'</p>':'')+
    '<div class="set-list">'+rows+'</div></article>';
};
P.views.workout = () => {
  const w=P.workout();
  const picker='<details class="surface pad exercise-picker" data-local-details="exercise-picker-'+w?.id+'" ><summary>Добавить упражнение</summary><div class="exercise-catalogue">'+P.exercisePresets.map(([category,...names])=>'<section><h3>'+category+'</h3><div class="row">'+names.map(title=>P.button(title,'pick-exercise',title,'quiet small')).join('')+'</div></section>').join('')+
    '<form data-form="exercise" data-value="'+w?.id+'" class="exercise-form"><label class="field">Название<input name="title" required maxlength="100" placeholder="Своё упражнение"></label><label class="field">Запись<select name="kind">'+Object.entries(P.exerciseKinds).map(([value,label])=>'<option value="'+value+'">'+label+'</option>').join('')+'</select></label><button class="button primary">Добавить</button></form></div></details>';
  return '<section class="page workout-page"><header class="page-head"><h1 tabindex="-1">Тренировки</h1>'+P.button('Новая тренировка','new-workout','','primary')+'</header><div class="workout-layout"><div class="stack">'+
    (w?'<header class="glass pad row between"><div><h2>'+P.button(P.esc(w.title),'rename-workout',w.id,'editable-heading')+'</h2><input class="workout-date" type="date" aria-label="Дата тренировки" data-workout-date="'+w.id+'" value="'+P.journalDate(w.at)+'"></div><div class="row">'+P.button('Повторить','repeat-workout',w.id,'quiet')+P.button('Удалить','delete-workout',w.id,'quiet small')+'</div></header>'+
    w.exercises.map(P.exerciseCard).join('')+picker:'<div class="glass pad workout-empty">Здесь пока ничего нет.</div>')+
    '</div><aside class="surface pad workout-days"><h3>Дневник</h3><div class="day-list">'+P.workoutDays().map(day=>P.button('<span>'+P.esc(day.title)+'</span><span class="subtle">'+P.date(day.at)+'</span>','workout-day',day.id,'quiet','aria-pressed="'+(day.id===w?.id)+'"')).join('')+'</div></aside></div></section>';
};
function createWorkout(title, exercises){
  const w={id:P.uid(),title,at:new Date().toISOString(),exercises};
  P.state.workouts.unshift(w);
  P.state.workoutId=w.id;
  P.details['exercise-picker-'+w.id]=!exercises.length;
  P.refresh({resetPage:true});
}
P.actions['new-workout'] = () => {
  createWorkout('Тренировка',[]);
};
P.actions['workout-day'] = id => {P.state.workoutId=id;P.save();P.refresh({resetPage:true});};
P.actions['repeat-workout'] = id => {
  const source=P.state.workouts.find(w=>w.id===id);if(!source)return;
  createWorkout(source.title,source.exercises.map(ex=>({...ex,id:P.uid(),sets:[]})));
};
P.actions['delete-workout'] = id => {
  const index=P.state.workouts.findIndex(w=>w.id===id);if(index<0)return;
  const [w]=P.state.workouts.splice(index,1);P.state.workoutId=P.workoutDays()[0]?.id||null;
  P.save();P.refresh();P.offerUndo('Тренировка удалена',()=>{P.state.workouts.splice(index,0,w);P.state.workoutId=w.id;P.save();P.refresh();});
};
P.actions['rename-workout'] = (id,button) => {
  const w=P.state.workouts.find(item=>item.id===id);if(!w)return;
  const form=document.createElement('form');form.className='task-edit';form.dataset.form='rename-workout';form.dataset.value=id;
  form.innerHTML='<input name="title" value="'+P.esc(w.title)+'" required maxlength="100" aria-label="Название тренировки"><button class="button quiet">Готово</button>';
  button.replaceWith(form);form.querySelector('input').focus();form.querySelector('input').select();
  form.addEventListener('keydown',event=>{if(event.key==='Escape'){event.stopPropagation();P.refresh();}});
};
P.forms['rename-workout'] = ({title},form) => {const w=P.state.workouts.find(x=>x.id===form.dataset.value);if(w&&title.trim()){w.title=title.trim();P.save();P.refresh();}};
P.forms.exercise = ({title,kind='strength'}) => {
  if(!title.trim()||!P.exerciseFields[kind]||!P.workout())return;
  const ex={id:P.uid(),title:title.trim(),kind,sets:[]};
  const picker=document.querySelector('.exercise-picker');
  if(picker)picker.open=false;
  P.workout().exercises.push(ex);P.actions['add-set'](ex.id);
  document.querySelector('[data-exercise="'+ex.id+'"] [data-set-field]')?.focus();
};
P.actions['pick-exercise'] = title => P.forms.exercise({title,kind:P.exercisePresets.at(-1).includes(title)?'cardio':'strength'});
P.actions['add-set'] = id => {
  const ex=P.exercise(id);if(!ex)return;
  const previous=ex.sets.at(-1)||P.previousExercise(ex)?.sets.at(-1);
  const row=Object.fromEntries(P.exerciseFields[P.exerciseKind(ex)].map(([key])=>[key,previous?.[key]??'']));
  ex.sets.push({...row,note:''});P.save();P.refresh();
};
P.actions['remove-set'] = value => {
  const [id,index]=value.split(':'),ex=P.exercise(id);if(!ex)return;
  const [row]=ex.sets.splice(Number(index),1);P.save();P.refresh();
  P.offerUndo('Запись удалена',()=>{ex.sets.splice(Number(index),0,row);P.save();P.refresh();});
};
P.actions['remove-exercise'] = id => {
  const w=P.workout(),index=w?.exercises.findIndex(ex=>ex.id===id);if(index==null||index<0)return;
  const [ex]=w.exercises.splice(index,1);P.save();P.refresh();
  P.offerUndo('Упражнение удалено',()=>{w.exercises.splice(index,0,ex);P.save();P.refresh();});
};
document.addEventListener('input',event=>{
  const input=event.target;if(!input.matches('[data-set-field]')||!input.validity.valid)return;
  const ex=P.exercise(input.closest('[data-exercise]').dataset.exercise),row=ex?.sets[Number(input.dataset.setIndex)];
  if(row){row[input.dataset.setField]=input.type==='number'&&input.value!==''?Number(input.value):input.value;P.save();}
});

document.addEventListener('keydown',event=>{
  const input=event.target;
  if(!input.matches('[data-set-field]')||event.altKey||event.ctrlKey||event.metaKey||event.shiftKey)return;
  const row=input.closest('.set-row');
  const fields=[...row.querySelectorAll('[data-set-field]')];
  const col=fields.indexOf(input);
  let target;
  switch(event.key){
    case 'ArrowRight':
    case 'ArrowLeft': {
      const right=event.key==='ArrowRight';
      if(input.type==='text' && (input.selectionStart!==input.selectionEnd ||
          (right?input.selectionEnd<input.value.length:input.selectionStart>0)))return;
      target=fields[col+(right?1:-1)];
      break;
    }
    case 'ArrowDown':
    case 'ArrowUp': {
      const next=event.key==='ArrowDown'?row.nextElementSibling:row.previousElementSibling;
      target=next?.querySelector('[data-set-field]');
      break;
    }
    default:return;
  }
  event.preventDefault();
  if(target){target.focus();target.select();}
});

document.addEventListener('change',event=>{
  const input=event.target;if(!input.matches('[data-workout-date]')||!input.value||!input.validity.valid)return;
  const w=P.state.workouts.find(item=>item.id===input.dataset.workoutDate);if(!w)return;
  const date=new Date(w.at),[year,month,day]=input.value.split('-').map(Number);
  date.setFullYear(year,month-1,day);w.at=date.toISOString();
  P.save();P.refresh();
});
