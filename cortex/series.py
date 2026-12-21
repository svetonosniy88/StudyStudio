"""Persistent self-check rounds. The caller owns the SQLite transaction."""
from uuid import uuid4

from cortex.data.learning_store import GRADES, stamp
from .study import exercises


def draft_key(series, index):
    return f"round/{series['key']}/{index}/"


def clear_draft(store, series):
    prefix = draft_key(series, len(series['answers']))
    store.db.executemany('DELETE FROM cx_kv WHERE key=?',
                         [('draft:' + prefix + field,) for field in ('answer', 'error')])


def begin(store, subject, mode, cards, replace=None):
    if mode not in ('Экзамен', 'Ошибки', 'Тренажёр', 'Повтор') or not cards:
        raise ValueError('Выберите набор для проверки.')
    previous = store.get('round:' + subject)
    if previous and replace != previous['key']:
        raise ValueError('Сначала продолжите или замените текущую серию.')
    seen = set()
    queue = []
    for card in cards:
        key, index = card['id'], card.get('exercise')
        item = store.material(key)
        if item['subject_id'] != subject or item['topic_id'] == 'cx-review' or (key, index) in seen:
            raise ValueError('Проверьте состав серии.')
        if item['kind'] == 'practice':
            if type(index) is not int or not 0 <= index < len(exercises(item['main'])):
                raise ValueError('Проверьте номер задачи.')
        elif index is not None:
            raise ValueError('В теоретическом билете нельзя выбрать номер задачи.')
        seen.add((key, index))
        queue.append(dict(id=key, exercise=index, title=item['title'], number=item['number']))
    if previous:
        clear_draft(store, previous)
    store.put('round:' + subject, dict(key=uuid4().hex, subject=subject, mode=mode,
                                      cards=queue, answers=[], started=stamp()))


def record(store, args, practical):
    key, grade, note = args['id'], args['grade'], args['note']
    item = store.material(key)
    subject = item['subject_id']
    index = args['exercise'] if practical else None
    if grade not in GRADES or not isinstance(note, str) or len(note) > 20000:
        raise ValueError('Некорректная оценка или слишком длинная заметка.')
    if practical != (item['kind'] == 'practice') or (practical and (
            type(index) is not int or not 0 <= index < len(exercises(item['main'])))):
        raise ValueError('Проверьте тип билета и номер задачи.')
    at = stamp()
    confident = args.get('confident') is True and grade in ('wrong', 'partial')
    if args.get('round'):
        series = store.get('round:' + subject)
        if not series or args['round'] != series['key'] or args['step'] != len(series['answers']):
            raise ValueError('Эта попытка уже завершена или заменена.')
        card = series['cards'][args['step']]
        if (card['id'], card['exercise']) != (key, index):
            raise ValueError('Карточка изменилась. Откройте серию заново.')
        reply = store.get('draft:' + draft_key(series, args['step']) + 'answer', '')
        clear_draft(store, series)
        series['answers'].append(dict(grade=grade, note=note.strip(), reply=reply, at=at, confident=confident))
        if len(series['answers']) == len(series['cards']):
            series['finished'] = at
            store.put('report:' + subject, series)
            store.put('round:' + subject, None)
        else:
            store.put('round:' + subject, series)
    else:
        suffix = f'/{index+1}' if practical else ''
        store.put('draft:error' + key + suffix, '')
    if practical:
        note = f"Задача {index+1} · {note}".rstrip(' ·')
        retry = set(store.get('retry:' + key, []))
        if grade == 'correct':
            retry.discard(index)
        else:
            retry.add(index)
        store.put('retry:' + key, sorted(retry))
    check_id = uuid4().hex
    if confident:
        store.put('confident:' + check_id, True)
    store.db.execute('INSERT INTO checks(id,material_id,grade,note,at) VALUES (?,?,?,?,?)',
                     (check_id, key, grade, note.strip(), at))


def practice_changed(store, item):
    """Do not redirect an old attempt to a different exercise after renumbering."""
    subject = item['subject_id']
    for prefix in ('round:', 'report:'):
        saved = store.get(prefix + subject)
        if not saved:
            continue
        for card in saved['cards']:
            if card['id'] == item['id']:
                card['changed'] = True
        if prefix == 'round:':
            pos = len(saved['answers'])
            pending = [card for card in saved['cards'][pos:] if not card.get('changed')]
            if saved['cards'][pos].get('changed'):
                clear_draft(store, saved)
            saved['cards'][pos:] = pending
            if not pending:
                saved = None
        store.put(prefix + subject, saved)
