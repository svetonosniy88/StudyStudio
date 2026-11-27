"""One isolated desktop journey; no mouse or personal data."""
import argparse
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu --disable-gpu-compositing --log-level=3')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from studyqueues.studio_window import StudioWindow
from check_learning_ui import wait,js,async_js,capture


def run(output):
    app=QApplication.instance() or QApplication([])
    output.mkdir(parents=True,exist_ok=True)
    profile=output/('profile-'+uuid4().hex)
    window=StudioWindow(profile,demo=True);window.show()
    try:
        wait(lambda:js(window,'window.studioReady') is True,25)
        assert not window.page.errors,window.page.errors
        assert not window.timer.isActive()
        assert js(window,"Object.keys(P.sceneImages).join()")=='home'
        assert js(window,"!document.querySelector('[data-action=data-settings]')")
        js(window,"(document.getElementById('fullscreen').click(),true)")
        wait(window.isFullScreen)
        wait(lambda:js(window,"document.getElementById('fullscreen').getAttribute('aria-pressed')")=='true')
        QTest.keyClick(window.view,Qt.Key_F11)
        wait(lambda:not window.isFullScreen())
        wait(lambda:js(window,"document.getElementById('fullscreen').getAttribute('aria-pressed')")=='false')
        window.showMaximized()
        wait(window.isMaximized)
        window.toggle_fullscreen()
        wait(window.isFullScreen)
        window.toggle_fullscreen()
        wait(window.isMaximized)
        window.showNormal()
        QTest.qWait(700);capture(window,output/'home.png')
        for route in ('study','work','journal','workout','meditation','advice','analytics'):
            js(window,"(P.go(P.path('"+route+"')),true)")
            assert js(window,'P.route.scene')==route
            assert js(window,"!document.querySelector('[data-action=data-settings]')")
            if route=='study':
                assert js(window,"""(()=>{
                  document.querySelector('[data-action=study-search]').click();
                  const input=document.querySelector('#study-search');
                  input.value='№1';input.dispatchEvent(new Event('input'));
                  const links=[...document.querySelectorAll('.study-search-result')];
                  const hasDifferentSubjects=links.some(link=>link.hash.includes('/math/'))&&links.some(link=>link.hash.includes('/prob/'));
                  P.closeDialog();return hasDifferentSubjects;
                })()""")
                assert js(window,"!!document.querySelector('.trainer-entry .icon')")
                js(window,"(document.querySelector('.trainer-entry').click(),true)")
                assert js(window,"P.route.path==='#/study/cards' && !!document.querySelector('form[data-form=train]')")
                js(window,"(P.go(P.path('study')),true)")
                js(window,"""(P.state.trainer={scope:'#/study/cards',subject:'math',mode:'random',
                    ids:['removed-card'],index:0,revealed:false,grade:null,note:'',results:[]},true)""")
                js(window,"(document.querySelector('.trainer-entry').click(),true)")
                assert js(window,"!!document.querySelector('form[data-form=train]') && P.state.trainer===null")
        movement=js(window,"""(()=>{
          P.go(P.path('study','math'));
          document.querySelector('[data-action=study-search]').click();
          const input=document.querySelector('#study-search');
          input.value='предел №1';input.dispatchEvent(new Event('input'));
          const link=document.querySelector('.study-search-result');
          if(!link?.hash.endsWith('/math/material/demo-limit'))return 0;
          input.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));
          const sheet=document.querySelector('.sheet');
          const animation=sheet?.getAnimations().find(item=>item.animationName==='reader-enter');
          if(!animation)return 0;
          animation.pause();
          animation.currentTime=0;
          const start=sheet.getBoundingClientRect().top;
          animation.currentTime=animation.effect.getTiming().duration/2;
          const middle=sheet.getBoundingClientRect().top;
          animation.currentTime=animation.effect.getTiming().duration;
          const end=sheet.getBoundingClientRect().top;
          animation.currentTime=animation.effect.getTiming().duration/2;
          animation.pause();
          return Math.min(start-middle,middle-end);
        })()""")
        assert movement>0,'Reader did not move through an intermediate position'
        middle=js(window,"(()=>{const r=document.querySelector('.sheet-scroll').getBoundingClientRect();return {x:r.x+24,y:r.y+24};})()")
        def reader_painted():
            frame=window.grab()
            scale=frame.devicePixelRatio()
            return frame.toImage().pixelColor(round(middle['x']*scale),round(middle['y']*scale)).name()=='#111f2b'
        wait(reader_painted,5)
        js(window,"(document.querySelector('.sheet').getAnimations()[0].finish(),true)")
        rect=js(window,"(()=>{const r=document.querySelector('.sheet-scroll').getBoundingClientRect();return {x:r.x+24,y:r.y+24};})()")
        def reader_settled():
            shot=window.grab();scale=shot.devicePixelRatio()
            return shot.toImage().pixelColor(round(rect['x']*scale),round(rect['y']*scale)).name()=='#111f2b'
        wait(reader_settled,5)
        capture(window,output/'reader.png')
        normal_size=window.size()
        window.resize(780,800)
        wait(lambda:js(window,'innerWidth')==780)
        assert js(window,"""(()=>{
          const box=selector=>document.querySelector(selector).getBoundingClientRect();
          const left=box('.reader-history'), right=box('.reader-check'), hide=box('.sheet-dismiss');
          return !!document.querySelector('.reader-related') && left.right<right.left &&
            hide.top>=Math.max(left.bottom,right.bottom);
        })()"""),'Reader footer controls overlap at 780 px'
        window.resize(normal_size)
        wait(lambda:js(window,'innerWidth')>960)
        assert js(window,"document.querySelectorAll('.katex').length")>0
        assert js(window,"""(()=>{
          const clock=document.querySelector('.side-clock'), panel=clock.querySelector('.clock-pop');
          P.actions['clock-open']();
          if(panel.inert||!clock.classList.contains('is-open'))return false;
          P.actions['clock-close']();
          return panel===clock.querySelector('.clock-pop')&&panel.inert&&!clock.classList.contains('is-open');
        })()""")
        js(window,"(P.go(P.path('study','math')),true)")
        assert js(window,"document.querySelector('.sheet').getAnimations().some(item=>item.animationName==='reader-leave')")
        wait(lambda:js(window,"!document.querySelector('.sheet')"))
        js(window,"(P.go(P.path('study','math','material','demo-limit')),true)")
        async_js(window,"P.setMark('demo-limit',{level:2,secured:true});await P.flush()")
        assert window.store.material('demo-limit')['secured']==1
        async_js(window,"""const ids=P.items('math').filter(m=>m.kind==='theory').map(m=>m.id);
          P.state.trainer={scope:'#/study/cards',subject:'math',mode:'random',ids,index:1,revealed:false,grade:null,note:'',results:[0]};
          await P.flush();
          document.querySelector('.reader-check').click();P.actions['reveal-card']();
          if(!document.querySelector('.flash-face.answer h2').getAnimations().some(a=>a.animationName==='answer-in'))
            throw Error('Missing answer transition');
          P.actions['grade-card']('1');
          const note=document.querySelector('[data-attempt-note]');note.value='Desktop note';note.dispatchEvent(new Event('input',{bubbles:true}));
          P.actions['save-attempt']();await P.flush()""")
        assert window.store.state()['attempts'][0]['note']=='Desktop note'
        assert window.store.pref('trainer')['index']==1 and window.store.pref('singleCheck') is None
        js(window,"(P.go(P.path('study','cards')),true)")
        assert js(window,"!!document.querySelector('.flash-face') && P.state.trainer.index===1")
        async_js(window,"P.go(P.path('work'));P.forms.task({title:'Native task'});await P.flush();await P.actions['start-work']()")
        QTest.qWait(600)
        assert window.service.timers()['work']['elapsed']>0
        assert window.timer.isActive()
        async_js(window,"const next=P.state.tasks.find(t=>t.title==='Native task');P.actions['select-task'](next.id);await P.flush()")
        assert window.service.timers()['work']['label']=='Native task'
        order=js(window,"P.state.tasks.filter(task=>!task.done).map(task=>task.id)")
        client=window.view.focusProxy()
        points=js(window,"""[...document.querySelectorAll('.task-choice')].map(button=>{
          const rect=button.getBoundingClientRect();
          return [rect.left+rect.width/2,rect.top+rect.height/3];
        })""")
        start=QPoint(*(round(v) for v in points[1]))
        end=QPoint(*(round(v) for v in points[0]))
        QTest.mousePress(client,Qt.LeftButton,Qt.NoModifier,start)
        QApplication.sendEvent(client,QMouseEvent(QEvent.MouseMove,QPointF(end),
                                QPointF(client.mapToGlobal(end)),Qt.NoButton,Qt.LeftButton,Qt.NoModifier))
        wait(lambda:js(window,"!!document.querySelector('.task-drag-preview')"))
        QTest.mouseRelease(client,Qt.LeftButton,Qt.NoModifier,end)
        async_js(window,"await P.flush()")
        assert [task['id'] for task in window.store.state()['tasks'] if not task['done']]==[order[1],order[0],*order[2:]]
        assert window.service.timers()['work']['label']=='Native task'
        assert window.service.clocks['work'][0].running
        QTest.mouseClick(client,Qt.LeftButton,Qt.NoModifier,end)
        wait(lambda:window.store.pref('selectedTask')==order[1])
        async_js(window,"P.go(P.path('meditation'));await P.actions['start-meditation']()")
        assert window.service.clocks['work'][0].running
        async_js(window,"await P.actions['finish-meditation']();P.go(P.path('work'));await P.actions['stop-work']()")
        assert not window.timer.isActive()
        assert any(e['kind']=='work' for e in window.store.history())
        # The production journal shares native sessions, SQLite and the save queue.
        async_js(window,"""const form=document.querySelector('[data-form=session-density]');
          if(!form)throw Error('Missing density summary');
          form.elements.density.value='3,7';form.elements.density.dispatchEvent(new Event('input',{bubbles:true}));
          form.requestSubmit();await P.flush();P.go(P.path('journal','day',P.journalDate()));
          const note=document.querySelector('[data-journal-text]');note.value='Native journal reflection';note.dispatchEvent(new Event('input',{bubbles:true}));
          document.querySelector('[data-day-field=sleep]').value='4';document.querySelector('[data-day-field=sleep]').dispatchEvent(new Event('input',{bubbles:true}));
          document.querySelector('[data-action=diary-task-new]').click();
          const task=document.querySelector('[data-form=diary-task]');task.elements.title.value='Day task';task.requestSubmit();
          await P.flush()""")
        day=js(window,'P.route.day')
        assert window.store.state()['journal']['days'][day]['text']=='Native journal reflection'
        assert window.store.state()['journal']['days'][day]['tasks'][0]['title']=='Day task'
        assert any(e['kind']=='work' and e['density']==3.7 for e in window.store.history())
        assert js(window,"document.querySelectorAll('.calendar-day').length")==42
        async_js(window,"""P.actions['diary-template']();
          const add=()=>document.querySelector('.diary-template [data-action=diary-task-new]').click();
          add();let form=document.querySelector('.diary-template [data-form=diary-task]');form.elements.title.value='Morning task';form.requestSubmit();
          document.querySelector('.diary-template [data-action=diary-separator-add]').click();add();form=document.querySelector('.diary-template [data-form=diary-task]');form.elements.title.value='Evening task';form.requestSubmit();
          P.actions['diary-template-apply']();P.actions['diary-template']();P.actions['diary-template-apply']();await P.flush()""")
        assert len(window.store.state()['journal']['template'])==3
        assert len(window.store.state()['journal']['days'][day]['tasks'])==4
        async_js(window,"""const list=document.querySelector('[data-diary-list]'),row=list.lastElementChild,b=row.getBoundingClientRect(),first=list.firstElementChild.getBoundingClientRect();
          row.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,button:0,pointerId:81,clientX:b.left+100,clientY:b.top+12}));
          document.dispatchEvent(new PointerEvent('pointermove',{bubbles:true,cancelable:true,pointerId:81,clientX:b.left+100,clientY:first.top-5}));
          document.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:81}));await P.flush()""")
        assert window.store.state()['journal']['days'][day]['tasks'][0]['title']=='Evening task'
        QTest.qWait(20)
        async_js(window,"""P.actions['journal-session']('');let form=document.querySelector('[data-form=journal-session]');
          if(form.elements.day)throw Error('Unexpected date field');
          form.elements.minutes.value='30';form.elements.density.value='3,7';form.elements.label.value='External learning';
          form.dispatchEvent(new Event('input',{bubbles:true}));form.requestSubmit();await P.flush()""")
        manual=next(e for e in window.store.history() if e['kind']=='manual')
        assert manual['journalDate']==day and abs(manual['workScore']-38.4)<.00001
        async_js(window,"P.actions['journal-session-delete']('"+manual['id']+"');await P.flush();P.actions['undo-action']();await P.flush()")
        assert any(e['id']==manual['id'] for e in window.store.history())
        async_js(window,"""P.go(P.path('journal','week',P.route.day));
          const input=document.querySelector('[data-journal-text]');input.value='Native week';input.dispatchEvent(new Event('input',{bubbles:true}));
          const original=P.native;P.native=async(name,data)=>{if(name==='copy-text'){window.copiedJournal=data.text;return;}return original(name,data);};
          await P.actions['journal-copy']('',document.querySelector('[data-action=journal-copy]'));P.native=original;await P.flush()""")
        assert js(window,"window.copiedJournal.includes('Native week') && window.copiedJournal.includes('Native journal reflection') && window.copiedJournal.includes('External learning')")
        QTest.qWait(500);capture(window,output/'journal.png')

        async_js(window,"""P.go(P.path('workout'));
          document.querySelector('.day-list button:last-child').click();
          document.querySelector('[data-action=new-workout]').click();
          const dateField=()=>document.querySelector('[data-workout-date]');
          const selectedFirst=()=>document.querySelector('.day-list button').dataset.value===P.workout().id;
          if(dateField().value!==P.journalDate()||!selectedFirst())throw Error('Дата или позиция новой тренировки');
          const today=dateField().value;
          for(const date of ['2020-01-02',today]){
            dateField().value=date;dateField().dispatchEvent(new Event('change',{bubbles:true}));
            if(P.journalDate(P.workout().at)!==date||selectedFirst()!==(date===today))throw Error('Смена даты тренировки');
          }
          P.forms.exercise({title:'Бег',kind:'cardio'});
          for(let i=0;i<3;i++)document.querySelector('[data-action=add-set]').click();
          const first=document.querySelector('[data-set-field=distance]'); first.focus();first.value='2.5';
          first.dispatchEvent(new Event('input',{bubbles:true}));
          for(const [key,field,row] of [['ArrowRight','minutes','0'],['ArrowDown','distance','1']]){
            document.activeElement.dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true}));
            const cell=document.activeElement.dataset;
            if(cell.setField!==field||cell.setIndex!==row)throw Error('Навигация по подходам');
          }
          await P.flush()""")
        assert window.store.state()['workouts'][0]['exercises'][0]['sets'][0]['distance']==2.5
        QTest.qWait(400);capture(window,output/'workout.png')
        async_js(window,"P.go(P.path('analytics'));P.actions['analytics-kind']('all');await P.flush()")
        assert js(window,"P.historyEvents().every(e=>['study','work','manual'].includes(e.kind)) && !!document.querySelector('.history-axis') && !!document.querySelector('.history-journal')")
        assert js(window,"""(()=>{
          const today=new Date(), previous=new Date(today);
          previous.setDate(today.getDate()-5);
          const root=document.createElement('div');
          root.innerHTML=P.historyChart([
            {kind:'study',seconds:2580,at:today.toISOString()},
            {kind:'work',seconds:1620,at:today.toISOString()},
            {kind:'manual',seconds:1800,at:today.toISOString()},
            {kind:'manual',seconds:4200,at:previous.toISOString()},
            {kind:'meditation',seconds:7200,at:previous.toISOString()},
          ],7,'all');
          const slots=root.querySelectorAll('.history-time-slot');
          return root.querySelectorAll('.history-time-bar').length===2 &&
            slots[1].querySelector('.history-time-manual').style.flexGrow==='4200' &&
            slots[1].title.endsWith('Всего: 1 ч 10 мин') &&
            slots[6].querySelector('.history-time-manual').style.flexGrow==='1800' &&
            slots[6].title.endsWith('Всего: 1 ч 40 мин');
        })()""")
        QTest.qWait(400);capture(window,output/'history.png')
        assert not window.page.errors,window.page.errors
        async_js(window,"P.go(P.path('work'));await P.actions['start-work']();document.querySelector('form[data-form=task] input').value='Unfinished draft';P.collect();await P.flush()")
        window.close();wait(lambda:window._closing)
        window2=StudioWindow(profile,demo=True);window2.show()
        wait(lambda:js(window2,'window.studioReady') is True)
        assert js(window2,"P.state.tasks.some(t=>t.title==='Native task')")
        assert js(window2,"P.state.tasks.filter(task=>!task.done).map(task=>task.id)")==[order[1],order[0],*order[2:]]
        assert js(window2,"P.state.workouts[0].exercises[0].sets[0].distance")==2.5
        assert js(window2,"P.timer('work').since") is None
        assert js(window2,"document.querySelector('form[data-form=task] input').value")=='Unfinished draft'
        assert window2.store.state()['journal']['days'][day]['tasks'][0]['title']=='Evening task'
        assert window2.store.state()['journal']['days'][day]['text']=='Native journal reflection'
        assert next(iter(window2.store.state()['journal']['weeks'].values()))['text']=='Native week'
        assert not window2.page.errors,window2.page.errors
        async_js(window2,"""await P.actions['stop-work']();const form=document.querySelector('[data-form=session-density]');
          form.elements.density.value='4,1';form.elements.density.dispatchEvent(new Event('input',{bubbles:true}));await P.flush()""")
        window2.close();wait(lambda:window2._closing)
        resumed=StudioWindow(profile,demo=True);resumed.show()
        wait(lambda:js(resumed,'window.studioReady') is True)
        assert js(resumed,"document.querySelector('[data-form=session-density] input').value")=='4,1'
        assert js(resumed,"P.timer('work')") is None
        async_js(resumed,"""const form=document.querySelector('[data-form=session-density]');form.elements.density.value='';
          form.elements.density.dispatchEvent(new Event('input',{bubbles:true}));form.requestSubmit();await P.flush()""")
        assert resumed.store.history()[0]['density']==3
        resumed.close();wait(lambda:resumed._closing)

        fresh=StudioWindow(output/('empty-'+uuid4().hex));fresh.show()
        wait(lambda:js(fresh,'window.studioReady') is True)
        js(fresh,"(P.go(P.path('workout')),true)")
        assert js(fresh,"document.querySelector('.workout-empty').textContent")=='Здесь пока ничего нет.'
        js(fresh,"(P.go(P.path('study')),true)")
        assert js(fresh,'P.state.sessions.length')==0
        assert js(fresh,'P.materials.length')==0
        js(fresh,"(document.querySelector('.trainer-entry').click(),true)")
        assert js(fresh,"!!document.querySelector('form[data-form=train]')")
        js(fresh,"(P.go(P.path('study','math')),true)")
        assert js(fresh,"!document.querySelector('[data-action=edit-subject]') && !document.querySelector('.catalogue-add').open")
        js(fresh,"(document.querySelector('.catalogue-add summary').click(), document.querySelector('[data-action=edit-topic]').click(), true)")
        async_js(fresh,"const form=document.querySelector('form[data-form=catalogue-topic]');form.elements.title.value='Моя тема';form.requestSubmit();await P.flush()")
        wait(lambda:js(fresh,"!!P.topics.find(t=>t.title==='Моя тема') && !document.querySelector('.dialog')"))
        js(fresh,"(document.querySelector('.catalogue-add summary').click(), document.querySelector('[data-action=edit-material]').click(), true)")
        async_js(fresh,"const form=document.querySelector('form[data-form=catalogue-material]');form.elements.title.value='Мой билет';form.elements.main.value='Ответ с $x^2$';form.requestSubmit();await P.flush()")
        wait(lambda:js(fresh,"!!P.materials.find(m=>m.title==='Мой билет') && !document.querySelector('.dialog')"))
        js(fresh,"(document.querySelector('.material-link').click(),true)")
        assert js(fresh,"document.querySelector('.reader-title').textContent")=='Мой билет'
        assert not fresh.page.errors,fresh.page.errors
        assert fresh.store.state()['journal']=={'days':{},'weeks':{},'template':[]}
        fresh.close();wait(lambda:fresh._closing)
        print('Desktop journey passed: all screens, Reader, status/check, parallel clocks, training, reload, empty profile/catalogue.')
    except Exception:
        print('Console:',window.page.errors)
        print('Error:',window.last_error)
        print('View:',js(window,"document.getElementById('desktop-error')?.textContent"))
        capture(window,output/'failure.png')
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
