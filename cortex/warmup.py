"""A timed sequence, independent of the lifetime of the QML page."""

DEFAULT = 'Разминка плеч\nПриседания\nПотягивания'


def parse(text):
    steps = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        title, sep, value = line.rpartition('|')
        if not sep:
            title, value = line, '30'
        value = value.strip()
        if not title.strip():
            raise ValueError(f'Строка {number} · укажите упражнение.')
        if not value.isdecimal() or len(value) > 4 or not 1 <= int(value) <= 3600:
            raise ValueError(f'Строка {number} · укажите от 1 до 3600 секунд после |.')
        steps.append(dict(title=title.strip(), seconds=int(value)))
    if not steps:
        raise ValueError('Добавьте хотя бы одно упражнение.')
    return steps


def begin(steps, auto, now):
    return dict(steps=steps, auto=auto, index=0, since=now, elapsed=0, remaining=steps[0]['seconds'])


def elapsed(state, now):
    if state['since'] is None:
        return 0
    return min(state['remaining'], max(0, now - state['since']))


def view(state, now):
    left = state['remaining'] - elapsed(state, now)
    return dict(steps=state['steps'], index=state['index'], auto=state['auto'],
                paused=state['since'] is None, left=left)


def advance(state, now):
    """Catch up on late ticks. Return the actual finish time only at automatic completion."""
    while state['since'] is not None and now >= state['since'] + state['remaining']:
        end = state['since'] + state['remaining']
        state['elapsed'] += state['remaining']
        state.update(remaining=0, since=None)
        if not state['auto']:
            return None
        if state['index'] + 1 == len(state['steps']):
            return end
        state['index'] += 1
        state.update(remaining=state['steps'][state['index']]['seconds'], since=end)


def control(state, command, now):
    """Apply a user action after advance(). Return True to finish the sequence."""
    if command not in ('pause', 'resume', 'next', 'back'):
        raise ValueError('Неизвестная команда разминки.')
    if command == 'resume':
        if state['since'] is None and state['remaining']:
            state['since'] = now
        return False
    spent = elapsed(state, now)
    state['elapsed'] += spent
    state['remaining'] -= spent
    state['since'] = None
    if command == 'pause':
        return False
    index = state['index'] + (1 if command == 'next' else -1)
    if index == len(state['steps']):
        return True
    index = max(0, index)
    state.update(index=index, remaining=state['steps'][index]['seconds'], since=now)
    return False
