# Разработка Study Studio

## Окружение

Основная платформа — Windows. Используйте Python 3.12 и виртуальное окружение:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[test]'
.\.venv\Scripts\python.exe -m pytest -q
```

Оболочка — PySide6 / Qt Widgets. Учебный контур `--learning` использует локальный Qt WebEngine / HTML / CSS и learning.sqlite3; рабочее пространство 1.0 — workspace.sqlite3. Markdown / JSON остаются источником данных прежнего режима `--classic` и форматами импорта / экспорта. Отдельный сервер не требуется. [Архитектура 2.0](docs/LEARNING_ARCHITECTURE.md).

| Модуль | Назначение |
| --- | --- |
| `studio_window.py`, `studio_web/` | Настольный интерфейс Studio и локальный мост Qt. |
| `studio_store.py`, `studio_service.py` | SQLite, история и учёт занятий Studio. |
| `learning_store.py`, `learning_service.py` | Учебные данные, ручные статусы, проверки, время и восстановление. |
| `learning_window.py`, `learning_web/` | Нативное учебное окно, QWebChannel и локальный HTML-интерфейс. |
| `queue_store.py` | Чтение Markdown, точечные правки, резервные копии и конфликты. |
| `queue_window.py` | Ограниченные отрезки обзора. |
| `session.py` | Плановое и активное время, выполнение и восстановление. |
| `creative.py` | Отдельные Markdown-журналы и полный список творческого занятия. |
| `state_store.py` | Настройки, история и снимки занятия. |
| `ui.py`, `widgets.py`, `theme.qss` | Страницы, компоненты и оформление. |
| `native_window.py` | Оконное взаимодействие Windows. |

## Данные для разработки

Используйте `examples/` и `--demo`:

```powershell
.\.venv\Scripts\python.exe -m studyqueues --demo --data-dir .\local_data\development
```

Demo создаёт отдельную подпапку `demo` с копиями очередей. Обычные настройки не подключаются. Тесты используют временные профили; не подставляйте свои очереди в фикстуры и не публикуйте историю занятий.

## Изменения

- Сохраняйте небольшой Qt-проект и общий компонент строки задачи.
- Проверяйте переносы, выравнивание первой строки, состояния наведения и фокуса, узкое окно и системный масштаб.
- Отметка выполнения и её анимация должны следовать за успешной записью.
- Не сбрасывайте старые настройки и незавершённое занятие при обновлении.
- Меняйте только необходимые Markdown-строки и сохраняйте внешние правки при конфликте.
- Обновляйте руководство и CHANGELOG при изменении поведения.

## Проверки и снимки

Полный pytest проверяет Markdown, конфликты, учёт времени, восстановление и взаимодействие QtTest. Интерфейсные тесты используют offscreen backend. Пример проверки масштаба:

```powershell
$env:QT_SCALE_FACTOR = '1.5'
.\.venv\Scripts\python.exe -m pytest -q tests/test_ui.py
```

`scripts/product_screenshots.py` обновляет три демонстрационных снимка для README. Другие скрипты в `scripts/` проверяют геометрию и производительность; сгенерированные профили остаются в игнорируемой `local_data/`. Если системная временная папка недоступна, используйте уникальный `--basetemp local_data/pytest-<имя>` и `-p no:cacheprovider`.

GitHub Actions запускает проверки на Windows / Python 3.12. Используются официальные [actions/checkout](https://github.com/actions/checkout) и [actions/setup-python](https://github.com/actions/setup-python).

Для PR опишите конкретное изменение и проверку; для интерфейса приложите снимок на демонстрационных данных. Крупные изменения сначала обсудите в Issues.

## Учебный интерфейс 2.0

`tests/test_learning.py` проверяет транзакции, статусы, проверки, импорт и предметное время. `tests/test_learning_web.py` запускает отдельный Qt WebEngine процесс и проверяет реальный пользовательский цикл; Chromium должен иметь возможность создавать дочерние процессы. Все профили временные. `scripts/check_learning_ui.py --output local_data/learning-qa` сохраняет отчёт и снимки; `scripts/render_learning.py --screen check --output local_data/learning-qa/check.png` снимает отдельное состояние в основном цикле Qt. При проверке другого масштаба задавайте QT_SCALE_FACTOR=1.5 или 2. Не считайте наличие элемента в DOM доказательством его видимости на кадре.
