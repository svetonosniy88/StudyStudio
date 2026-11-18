# Сторонние компоненты

Лицензия MIT в корне репозитория относится к исходникам и материалам StudyQueues. Зависимости устанавливаются отдельно и сохраняют собственные лицензии.

| Компонент | Использование | Лицензия / источник |
| --- | --- | --- |
| Python | Среда выполнения | [Python Software Foundation License](https://docs.python.org/3/license.html) |
| PySide6 6.11.2 / Shiboken6 | Интерфейс и Python-привязки Qt | Метаданные установленного PySide6: `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only`; [лицензии Qt for Python](https://doc.qt.io/qtforpython-6/licenses.html). |
| Qt | Виджеты и оконная система | [Лицензирование Qt](https://www.qt.io/licensing/) и тексты лицензий в поставке Qt / PySide6. |
| pytest | Только проверка проекта | [MIT](https://github.com/pytest-dev/pytest/blob/main/LICENSE) |
| markdown-it 14.3.3 | Локальное чтение Markdown в учебном интерфейсе | [MIT](studyqueues/learning_web/vendor/markdown-it-LICENSE.txt) |
| KaTeX 0.16.27 | Локальные математические формулы и шрифты | [MIT](studyqueues/learning_web/vendor/katex-LICENSE.txt) |
| highlight.js / cdn-assets 11.11.1 | Подсветка C++ | [BSD-3-Clause](studyqueues/learning_web/vendor/cdn-assets-LICENSE.txt) |

PySide6 и Qt не включены в исходники этого репозитория. JavaScript-библиотеки учебного интерфейса и шрифты формул находятся в `studyqueues/learning_web/vendor/`; версии, источники и контрольные суммы архивов сохранены в manifest.json. Лицензии поставляются рядом. Для обычного текста используется системный Segoe UI. Иконка StudyQueues, иконки действий и стили приложения находятся в `studyqueues/`.
