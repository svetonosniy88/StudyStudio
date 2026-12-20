import pytest

from cortex import series
from cortex.storage import Store


DAY = '2026-12-16'
THEORY = 'demo-limit'
PRACTICE = 'demo-limits-practice'


@pytest.fixture()
def store(tmp_path):
    db = Store(tmp_path, DAY, True)
    yield db
    db.close()


def test_incomplete_round_resumes_with_own_draft_and_exact_index(store, tmp_path):
    with store.db:
        store.edit_material(dict(store.material(PRACTICE), parents=[], main='1. Один\n2. Два'))
        series.begin(store, 'math', 'Ошибки', [
            dict(id=THEORY), dict(id=PRACTICE,exercise=1), dict(id=PRACTICE,exercise=0)])
        run = store.get('round:math')
        store.put('draft:answer'+THEORY, 'Личная запись')
        store.put('draft:'+series.draft_key(run,0)+'answer', 'Мой ответ')
        first = dict(id=THEORY,grade='partial',note='Уточнить',step=0,round=run['key'])
        series.record(store,first,False)
        store.put('draft:'+series.draft_key(run,1)+'answer', 'Мой код')
    with pytest.raises(ValueError):
        series.record(store,first,False)
    other = Store(tmp_path, DAY)
    try:
        saved = other.get('round:math')
        assert saved['key']==run['key'] and len(saved['answers'])==1
        assert saved['cards'][1]['exercise']==1
        assert saved['answers'][0]['reply']=='Мой ответ'
        assert other.get('draft:answer'+THEORY)=='Личная запись'
        with other.db:
            for pos, index, grade in [(1,1,'forgot'),(2,0,'correct')]:
                series.record(other,dict(id=PRACTICE,exercise=index,step=pos,grade=grade,note='',round=run['key']),True)
        assert not other.get('round:math')
        report = other.get('report:math')
        assert report['answers'][1]['reply']=='Мой код'
        assert report['answers'][2]['reply']==''
        assert other.get('retry:'+PRACTICE)==[1]
        assert other.db.execute('SELECT COUNT(*) FROM checks').fetchone()[0]==3
        with other.db:
            series.begin(other,'math','Повтор',[dict(id=PRACTICE,exercise=1)])
        assert other.get('report:math')==report
        assert other.get('round:math')['key']!=report['key']
    finally:
        other.close()


def test_replace_requires_current_key_and_keeps_history(store):
    with store.db:
        series.begin(store,'math','Тренажёр',[dict(id=THEORY),dict(id='demo-bolzano')])
        prior = store.get('round:math')
        series.record(store,dict(id=THEORY,step=0,round=prior['key'],grade='wrong',note=''),False)
        draft = 'draft:'+series.draft_key(prior,1)+'answer'
        store.put(draft,'Текст')
    for key in (None,'older'):
        with pytest.raises(ValueError):
            series.begin(store,'math','Экзамен',[dict(id=THEORY)],key)
        assert store.get(draft)=='Текст'
    with store.db:
        series.begin(store,'math','Экзамен',[dict(id=THEORY)],prior['key'])
    assert store.get(draft) is None
    assert store.db.execute('SELECT grade FROM checks').fetchone()[0]=='wrong'


def test_editing_practice_does_not_assign_answer_to_new_question(store):
    with store.db:
        series.begin(store,'math','Ошибки',[dict(id=PRACTICE,exercise=0),dict(id=THEORY)])
        prior = store.get('round:math')
        draft = 'draft:'+series.draft_key(prior,0)+'answer'
        store.put(draft,'Не относится к следующему вопросу')
        store.edit_material(dict(store.material(PRACTICE), parents=[], main='Другое условие'))
    assert store.get(draft) is None
    assert [r['id'] for r in store.get('round:math')['cards']]==[THEORY]


def test_reject_foreign_or_invalid_cards(store):
    for cards in ([], [dict(id='demo-probability')], [dict(id=PRACTICE,exercise=-1)],
                  [dict(id=THEORY),dict(id=THEORY)], [dict(id=THEORY,exercise=0)]):
        with pytest.raises(ValueError):
            series.begin(store,'math','Ошибки',cards)
    assert not store.get('round:math')
