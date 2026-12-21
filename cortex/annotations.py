"""Offline term hints and per-material bookmarks in the existing profile."""
import re
from uuid import uuid4

from PySide6.QtGui import QTextDocument


TERMS = {
    'triangle': (r'неравенств[а-я]* треугольника', 'Для любых чисел a и b выполняется |a + b| ≤ |a| + |b|.'),
    'limit': (r'предел[а-я]* последовательности', 'Число a, к которому члены последовательности становятся сколь угодно близки и остаются такими с некоторого номера.'),
    'cauchy': (r'критери[а-я]+ Коши', 'Для сходимости вещественной последовательности необходимо и достаточно, чтобы при любом ε > 0 разность любых двух достаточно поздних членов по модулю была меньше ε. Для ряда проверяют его частичные суммы.'),
    'geometric': (r'геометрическ[а-я]+ ряд[а-я]*', 'В ряде 1 + q + q² + … каждый следующий член получают умножением на q. При |q| < 1 сумма равна 1/(1 − q).'),
    'absolute': (r'абсолютн[а-я]+ сходимост[а-я]*', 'Ряд сходится абсолютно, когда сходится ряд из модулей его членов.'),
    'conditional': (r'условн[а-я]+ вероятност[а-я]*', 'Вероятность A при известном B равна P(A ∩ B) / P(B), если P(B) > 0.'),
    'expectation': (r'математическ[а-я]+ ожидани[а-я]+', 'Для дискретной величины это сумма значений, умноженных на их вероятности, при абсолютной сходимости суммы.'),
    'variance': (r'дисперси[а-я]+', 'Средний квадрат отклонения от математического ожидания. D(X) = E((X − E(X))²).'),
    'pointer': (r'указател(?:ь|я|ей|ем|ю|ям|ями|ях|е|и)', 'Значение указателя может обозначать адрес объекта или функции. Разыменование даёт доступ к объекту.'),
    'tree': (r'(?:двоичн|бинарн)[а-я]+ дерев[а-я]+', 'Дерево, где у каждого узла есть не более двух потомков первого уровня, левого и правого.'),
}
PATTERN = re.compile(r'\b(?:' + '|'.join(f'(?P<{k}>{v[0]})' for k, v in TERMS.items()) + r')\b', re.I)
SKIP = re.compile(r'</?(?:pre|code|a|h[1-6])\b', re.I)


def annotate(html):
    """Only link plain prose. Never replace markup, existing links or code."""
    parts = re.split(r'(<[^>]+>)', html)
    depth = 0
    for i, part in enumerate(parts):
        if i % 2:
            if SKIP.match(part):
                depth += -1 if part.startswith('</') else 1
        elif not depth:
            parts[i] = PATTERN.sub(lambda m: f'<a href="term:{m.lastgroup}">{m[0]}</a>', part)
    return ''.join(parts)


def headings(html):
    doc = QTextDocument()
    doc.setHtml(html)
    result = []
    block = doc.begin()
    while block.isValid():
        if block.blockFormat().headingLevel():
            result.append(dict(offset=block.position(), quote=block.text()))
        block = block.next()
    return result


def bookmark(store, data, remove=False):
    ticket = data['ticket']
    store.material(ticket)
    key = 'marks:' + ticket
    marks = store.get(key, [])
    identifier = data.get('id') or uuid4().hex
    marks = [m for m in marks if m['id'] != identifier]
    if not remove:
        if not data['quote'].strip() or len(data['quote']) > 5000 or len(data.get('note', '')) > 20000:
            raise ValueError('Выделите фрагмент до 5000 символов. Заметка ограничена 20 000 символами.')
        mark = {k: data[k] for k in ('ticket', 'tab', 'exercise', 'source', 'offset', 'quote', 'prefix', 'suffix')}
        mark.update(id=identifier, note=data.get('note', '').strip())
        marks.append(mark)
    store.put(key, marks)
    return identifier
