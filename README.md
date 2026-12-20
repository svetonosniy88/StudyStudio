<div align="center">
  <img src="cortex/ui/cortex.svg" width="88" height="88" alt="CORTEX">
  <h1>CORTEX и Study Studio</h1>
  <p>Локальное рабочее пространство для учёбы и продуктивных занятий.</p>
  <p>
    <img src="https://img.shields.io/badge/status-in_development-537e91" alt="В разработке">
    <img src="https://img.shields.io/badge/Python-3.12-3776ab?logo=python&logoColor=white" alt="Python 3.12">
    <img src="https://img.shields.io/badge/Qt-PySide6-41cd52?logo=qt&logoColor=white" alt="PySide6">
    <img src="https://img.shields.io/badge/storage-SQLite-003b57?logo=sqlite&logoColor=white" alt="SQLite">
    <a href="https://github.com/svetonosniy88/StudyStudio/actions/workflows/tests.yml"><img src="https://github.com/svetonosniy88/StudyStudio/actions/workflows/tests.yml/badge.svg" alt="Тесты Windows"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3d8060" alt="MIT"></a>
  </p>
</div>

## CORTEX

Основное направление разработки — CORTEX, полноэкранное Windows-приложение на Python и Qt Quick. Оно объединяет учебные материалы, интерактивные модели, планирование, таймер и журнал. Оба приложения находятся в этом репозитории и используют отдельные локальные профили.

[Сравнение «Было → Стало»](docs/cortex-audit/index.html) · [Исходники до аудита](https://github.com/svetonosniy88/StudyStudio/tree/8f5355469d1eec95f68fdaa151256f535889ac60) · [Разбор изменений и замеры](docs/CORTEX_AUDIT.md)

Для интерактивного сравнения скачайте HTML-файл и откройте его в браузере. Все снимки уже внутри.

### Начало разработки на Windows

Понадобятся Git, Python 3.12 x64 и интернет для установки зависимостей. В PowerShell выполните

```powershell
git clone https://github.com/svetonosniy88/StudyStudio.git
cd StudyStudio
.\Setup.cmd --dev
.\StartCortexDemo.cmd
```

Для личного профиля используйте `StartCortex.cmd`. При первом запуске приложение копирует доступную локальную базу Study Studio. Для переноса профиля CORTEX на новый компьютер запустите `ImportCortex.cmd` до первого обычного запуска и выберите снимок базы. Git хранит код и демонстрационные примеры. Дневник, личные материалы и история занятий остаются на устройстве.

[Устройство проекта и проверки](CONTRIBUTING.md) · [Руководство CORTEX](docs/CORTEX_GUIDE.md) · [История проектирования](docs/CORTEX.md)

## Study Studio

Предыдущая версия объединяет учебный каталог, самостоятельную проверку знаний и учёт продуктивного времени. Интерфейс построен на HTML, CSS и JavaScript внутри Qt WebEngine, а Python отвечает за SQLite, сохранение состояния и учёт времени.

![Главная Study Studio](docs/images/studio-home.png)

### Возможности Study Studio

- **Строгий режим.** Дисциплины, темы, теория и практика. Markdown, формулы LaTeX, изображения и код отображаются локально. Есть поиск по названию и номеру билета.
- **Самопроверка.** Карточки, серии повторения, четыре оценки и заметки об ошибках. Отметки освоения и закрепления выставляются вручную.
- **Свободный режим.** Секундомер, задачи, перетаскивание и учёт времени по переключениям между задачами.
- **Медитация и тренировки.** Дыхательные подсказки, силовые подходы, кардио и произвольные записи.
- **Журнал.** Дневные и недельные заметки, сон и прогресс, задачи с шаблоном и разделителями, Worklog и автоматический WorkScore.
- **Аналитика.** История занятий, дневные графики, правка времени, удаление с отменой и экспорт в Markdown.
- **Сохранение.** SQLite, черновики, восстановление занятия на паузе, изолированный демонстрационный профиль.

| Учебный материал | Аналитика |
| --- | --- |
| ![Чтение билета](docs/images/studio-reader.png) | ![Аналитика](docs/images/studio-history.png) |

Снимки демонстрационной сборки от 16 ноября 2026 используют примеры. Личные учебные материалы, дневники и история занятий хранятся отдельно от исходников.

### Запуск Study Studio на Windows

Понадобятся Python 3.12–3.14 и интернет для первоначальной установки зависимостей.

1. Клонируйте репозиторий или скачайте его через **Code → Download ZIP**.
2. Запустите `Setup.cmd`.
3. Откройте **`StartStudioDemo.cmd`** для знакомства на примерах или **`StartStudio.cmd`** для собственного профиля.

```powershell
git clone https://github.com/svetonosniy88/StudyStudio.git
cd StudyStudio
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m studyqueues --studio --demo
```

Собственный профиль Studio находится в `%LOCALAPPDATA%\StudyQueues\studio`. Имя Python-модуля `studyqueues` сохранено для совместимости существующих запусков. [Руководство](docs/STUDIO_GUIDE.md)

## Прототип журнала

[Веб-прототип журнала](prototype/index.html) открывается локально в браузере. В нём можно посмотреть следующий этап — дневные и недельные записи, отдельные задачи дня, Worklog, плотность занятий и автоматический WorkScore.

Прототип использует демонстрационное состояние в браузере. Перенос журнала в настольное приложение находится в разработке. [Описание прототипа](prototype/README.md)

## Устройство проекта

| Слой | Реализация |
| --- | --- |
| Нативная оболочка | Python, PySide6, одно окно Qt WebEngine |
| Интерфейс | Локальные HTML / CSS / JavaScript |
| Хранение | SQLite, транзакции и проверка изменений |
| Учёт времени | Python, монотонные часы, паузы и сохранение интервалов |
| Чтение материалов | Markdown-it и KaTeX |
| Проверки | pytest, QtTest, сценарии Qt WebEngine, GitHub Actions |

[Архитектура](docs/STUDIO_ARCHITECTURE.md) · [Разработка](CONTRIBUTING.md)

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m pytest -q
```

## История проекта

Study Studio вырос из [StudyQueues](https://github.com/svetonosniy88/StudyQueues) — завершённого приложения с Markdown-очередями и рабочим таймером. Этот репозиторий сохраняет историю разработки и продолжает развитие нового рабочего пространства.

## Лицензия

[MIT](LICENSE). Сведения о библиотеках, шрифтах и изображениях находятся в [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
