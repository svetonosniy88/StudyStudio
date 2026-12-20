# Сторонние компоненты

Лицензия MIT в корне репозитория относится к исходникам и материалам CORTEX. Зависимости устанавливаются отдельно и сохраняют собственные лицензии.

| Компонент | Использование | Лицензия / источник |
| --- | --- | --- |
| Python | Среда выполнения | [Python Software Foundation License](https://docs.python.org/3/license.html) |
| PySide6 6.11.2 / Shiboken6 | Интерфейс и Python-привязки Qt | Метаданные установленного PySide6: `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only`; [лицензии Qt for Python](https://doc.qt.io/qtforpython-6/licenses.html). |
| Qt | Виджеты и оконная система | [Лицензирование Qt](https://www.qt.io/licensing/) и тексты лицензий в поставке Qt / PySide6. |
| pytest | Только проверка проекта | [MIT](https://github.com/pytest-dev/pytest/blob/main/LICENSE) |
| markdown-it 14.3.3 | Локальное чтение Markdown в учебном интерфейсе | [MIT](cortex/assets/vendor/markdown-it-LICENSE.txt) |
| KaTeX 0.16.27 | Разбор математических формул | [MIT](cortex/assets/vendor/katex-LICENSE.txt) |

PySide6 и Qt устанавливаются как зависимости. Для разбора формул и Markdown используются JavaScript-библиотеки из `cortex/assets/vendor/`. Версии, источники и контрольные суммы архивов указаны в [manifest.json](cortex/assets/vendor/manifest.json). Лицензии находятся рядом с библиотеками.
