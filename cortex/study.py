"""Cortex study relationships and Markdown exports."""
import re

from .pilot import PILOT

# Stable archive IDs, independent of current exam numbering.
PARENTS = {
    'demo-bolzano': ['demo-limit'],
    'demo-total': ['demo-probability'],
    'ma-archive-theory-05': ['ma-archive-theory-04'],
    'ma-archive-theory-07': ['ma-archive-theory-06'],
    'ma-archive-theory-11': ['ma-archive-theory-06'],
    'ma-archive-theory-13': ['ma-archive-theory-11'],
    'ma-archive-theory-14': ['ma-archive-theory-11', 'ma-archive-theory-13'],
    'ma-archive-theory-15': ['ma-archive-theory-06', 'ma-exam-orthogonal', 'cx-integral', 'cx-trig'],
    'ma-archive-theory-16': ['ma-archive-theory-15', 'ma-archive-theory-07'],
    'ma-archive-theory-18': ['ma-archive-theory-15'],
    'ma-archive-theory-20': ['ma-archive-theory-15', 'ma-archive-theory-18'],
    'ma-archive-theory-23': ['ma-archive-theory-18', 'ma-archive-theory-22'],
    'ma-archive-theory-56': ['ma-archive-theory-50', 'cx-integral'],
    'ma-archive-theory-61': ['ma-archive-theory-50'],
    'ma-archive-theory-74': ['ma-archive-theory-73'],
    'tv-archive-theory-05': ['tv-archive-theory-01'],
    'tv-archive-theory-06': ['tv-archive-theory-02'],
    'tv-archive-theory-11': ['tv-archive-theory-01'],
    'tv-archive-theory-16': ['tv-archive-theory-08', 'tv-archive-theory-11'],
    'tv-archive-theory-17': ['tv-archive-theory-11', 'tv-archive-theory-16'],
    'tv-archive-theory-26': ['tv-archive-theory-18', 'tv-archive-theory-25'],
    'tv-archive-theory-30': ['tv-archive-theory-04', 'tv-archive-theory-25'],
    'tv-archive-theory-40': ['tv-archive-theory-25'],
    'tv-archive-theory-41': ['tv-archive-theory-40', 'cx-integral'],
    'tv-archive-theory-44': ['tv-archive-theory-41'],
    'tv-archive-theory-62': ['tv-archive-theory-31', 'tv-archive-theory-33'],
    'sda-archive-theory-05': ['sda-archive-theory-04'],
    'sda-archive-theory-10': ['sda-archive-theory-05', 'sda-archive-theory-08'],
    'sda-archive-theory-11': ['sda-archive-theory-04'],
    'sda-archive-theory-17': ['sda-archive-theory-14'],
    'sda-archive-theory-19': ['sda-archive-theory-18'],
    'sda-archive-theory-23': ['sda-archive-theory-21', 'sda-archive-theory-22'],
    'sda-archive-theory-26': ['sda-archive-theory-25'],
    'sda-archive-theory-28': ['sda-archive-theory-23'],
    'sda-archive-theory-30': ['sda-archive-theory-29'],
    'sda-archive-theory-32': ['sda-archive-theory-30'],
    'yasp-archive-theory-08': ['yasp-archive-theory-06'],
    'yasp-archive-theory-11': ['yasp-archive-theory-07'],
    'yasp-archive-theory-12': ['yasp-archive-theory-07'],
    'yasp-archive-theory-15': ['yasp-archive-theory-07'],
    'yasp-archive-theory-21': ['yasp-archive-theory-02'],
    'yasp-archive-theory-23': ['yasp-archive-theory-11'],
    'yasp-archive-theory-30': ['yasp-archive-theory-15', 'yasp-archive-theory-29'],
    'yasp-archive-theory-45': ['yasp-archive-theory-43'],
    'yasp-archive-theory-59': ['yasp-archive-theory-56'],
    'yasp-archive-theory-76': ['yasp-archive-theory-75'],
}

REFRESHERS = [
    ('cx-trig', 'Тригонометрия для рядов Фурье',
     r'Как вычислить интеграл произведения синусов на $[-\pi,\pi]$?',
     r"""Для целых $m,n\ge 1$ заменим произведение суммой:
$$2\sin(mx)\sin(nx)=\cos((m-n)x)-\cos((m+n)x).$$

Если $m\ne n$, оба косинуса за полный период дают нулевой интеграл. Если $m=n$, первый косинус равен единице, поэтому интеграл произведения равен $\pi$.""",
     r"""У $\cos(kx)$ при целом $k\ne 0$ первообразная $\sin(kx)/k$ обращается в ноль на обеих границах. При $k=0$ подынтегральная функция равна единице.

**Проверь себя.** Сравни пары частот $(2,3)$ и $(3,3)$. Почему деление на $k$ во втором случае требует отдельного разбора?"""),
    ('cx-integral', 'Определённый интеграл',
     r'Как вычислить интеграл по первообразной и что означает знак результата?',
     r"""Если $f$ непрерывна на $[a,b]$ и $F'=f$, то
$$\int_a^b f(x)\,dx=F(b)-F(a).$$

Вклад участка ниже оси отрицателен. Участки с противоположными знаками могут взаимно компенсироваться.""",
     r"""Для $f(x)=x$ на $[-1,1]$ берём $F(x)=x^2/2$. На обоих концах значение равно $1/2$, интеграл равен нулю. Геометрическая площадь двух треугольников равна единице.

**Проверь себя.** Как изменится ответ, если заменить $x$ на $|x|$? Разбей интеграл в нуле."""),
]


def exercises(markdown):
    """Keep shared instructions, ignoring numbered lines inside fenced code."""
    starts = []
    offset = 0
    fence = None
    for line in markdown.splitlines(keepends=True):
        marker = re.match(r'^ {0,3}([\x60]{3,}|~{3,})', line)
        if marker:
            if not fence:
                fence = marker[1]
            elif marker[1].startswith(fence) and not line[marker.end():].strip():
                fence = None
        if not fence:
            number = re.match(r'^(?:\*\*)?(\d+)\.(?:\*\*)?(?:\s|$)', line)
            if number:
                if int(number[1]) != len(starts) + 1:
                    return [markdown]
                starts.append(offset)
        offset += len(line)
    if len(starts) < 2:
        return [markdown]
    prefix = markdown[:starts[0]]
    return [prefix + markdown[start:end].rstrip() for start, end in zip(starts, starts[1:] + [len(markdown)])]


def export_text(ticket, subject, exercise=None, challenge=False):
    title = ticket['title'].strip()
    kind = 'Практика' if ticket['kind'] == 'practice' else 'Билет'
    header = f"# {subject} · {kind} № {ticket['number']}\n\n{title}"
    if ticket.get('topic_id') == 'cx-review':
        header = f"# {subject} · Повторение основ\n\n{title}"
    question = ticket['question'].strip()
    parts = [header]
    if question and question != title:
        parts.append(question)
    task = ticket.get('challenge', PILOT.get(ticket.get('id')))
    if challenge and not task:
        raise ValueError('У этого билета нет дополнительной задачи.')
    if challenge and task:
        parts.append(task[0])
    elif exercise is None:
        parts.append(ticket['main'])
        if ticket['explanation'].strip():
            parts.append('## Разбор\n\n' + ticket['explanation'])
        if task:
            parts.extend(['## Задача\n\n' + task[0], '## Проверка\n\n' + task[1]])
    else:
        tasks = exercises(ticket['main'])
        if ticket['kind'] != 'practice' or not 0 <= exercise < len(tasks):
            raise ValueError('Выберите задачу.')
        parts.append(tasks[exercise])
    if challenge or exercise is not None:
        parts.extend(['Проверь моё решение. Если есть ошибка, объясни первый неверный шаг.', 'Моё решение:\n\n'])
    return re.sub(r'!\[([^\]\n]*)\]\(data:image/[\w+.-]+;base64,[\w+/=]+\)',
                  lambda m: '[Иллюстрация — ' + (m[1] or 'см. оригинал') + ']', '\n\n'.join(parts))
