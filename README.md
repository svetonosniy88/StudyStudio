<div align="center">
  <img src="cortex/ui/cortex.svg" width="88" height="88" alt="CORTEX">
  <h1>CORTEX</h1>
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

CORTEX объединяет учебные материалы, интерактивные модели, планирование, таймер и журнал в полноэкранном приложении для Windows. Интерфейс написан на Qt Quick и QML, данные хранятся локально в SQLite.

## Запуск на Windows

Понадобятся Git, Python 3.12 x64 и интернет для установки зависимостей. В PowerShell выполните

```powershell
git clone https://github.com/svetonosniy88/StudyStudio.git
cd StudyStudio
.\Setup.cmd --dev
.\StartCortexDemo.cmd
```

Для личного профиля используйте `StartCortex.cmd`. При первом запуске приложение копирует доступную локальную базу Study Studio. Для переноса профиля CORTEX на новый компьютер запустите `ImportCortex.cmd` до первого обычного запуска и выберите снимок базы. Git хранит код и демонстрационные примеры. Дневник, личные материалы и история занятий остаются на устройстве.

[Устройство проекта и проверки](CONTRIBUTING.md) · [Руководство CORTEX](docs/CORTEX_GUIDE.md) · [История проектирования](docs/CORTEX.md)

## Управление

Зажмите **Ctrl + K** и направьте мышь из центра экрана. Отпустите клавиши для выбора. Вниз открывается запись дня, вправо запускается или приостанавливается занятие. **Ctrl + ↓** сразу открывает сегодняшний день. Стрелки перемещают фокус между полями формы на границах текста.

## Архив

Ветка [archive/study-studio](https://github.com/svetonosniy88/StudyStudio/tree/archive/study-studio) хранит предыдущие приложения, прототипы и материалы сравнения. Для запуска и разработки CORTEX достаточно ветки `main`.
