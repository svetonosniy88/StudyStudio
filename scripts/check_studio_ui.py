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
        for route in ('study','work','workout','meditation','advice','analytics'):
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
        QTest.qWait(900);capture(window,output/'reader.png')
        rect=js(window,"(()=>{const r=document.querySelector('.sheet-scroll').getBoundingClientRect();return {x:r.x+24,y:r.y+24};})()")
        shot=window.grab();scale=shot.devicePixelRatio()
        assert shot.toImage().pixelColor(round(rect['x']*scale),round(rect['y']*scale)).name()=='#111f2b','Reader foreground is invisible'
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
          document.querySelector('.reader-check').click();P.actions['reveal-card']();P.actions['grade-card']('1');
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
        async_js(window,"P.go(P.path('workout'));P.actions['new-workout']();P.forms.exercise({title:'Бег',kind:'cardio'});P.workout().exercises[0].sets[0].distance=2.5;P.save();await P.flush()")
        assert window.store.state()['workouts'][0]['exercises'][0]['sets'][0]['distance']==2.5
        QTest.qWait(400);capture(window,output/'workout.png')
        async_js(window,"P.go(P.path('analytics'));P.actions['analytics-kind']('all');await P.flush()")
        assert js(window,"!document.querySelector('.activity-strip') && !!document.querySelector('.history-time-chart') && !!document.querySelector('.history-journal')")
        assert js(window,"""(()=>{
          const at=new Date().toISOString(), root=document.createElement('div');
          root.innerHTML=P.historyChart([['study',1800],['work',600],['meditation',7200]]
            .map(([kind,seconds])=>({kind,seconds,at})),7,'all');
          const bar=root.querySelector('.history-time-bar');
          return root.querySelectorAll('.history-time-bar').length===1 &&
            bar.style.getPropertyValue('--study-share')==='75%' &&
            root.querySelector('.history-time-slot:last-child').title.endsWith('Всего: 40 мин');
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
        assert not window2.page.errors,window2.page.errors
        window2.close();wait(lambda:window2._closing)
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
