
# HTML to DOCX API

**Тема курсовой работы:** «Веб-приложение с HTTP API для
асинхронного преобразования файлов из формата HTML в формат Docx».

**Практическая работа № 3, вариант № 1.**

## Описание проекта

Веб-приложение на Python для асинхронного преобразования
HTML-файлов в документы DOCX.

HTTP API принимает запросы на преобразование и сохраняет
их в базе данных SQLite. Фоновый процесс извлекает задачи,
запускает преобразователь и сохраняет результаты обработки.

## Возможности

- Преобразование HTML в DOCX.
- Поддержка заголовков, абзацев, списков и форматирования.
- Утилита командной строки.
- HTTP API на Bottle.
- Асинхронное выполнение задач.
- Хранение данных в SQLite через PonyORM.
- Настройка интервала опроса базы данных.
- Журналирование работы фонового процесса.
- Обработка ошибок преобразования.
- Формирование отчётов.
- Модельное тестирование с Hypothesis.
- Измерение покрытия кода и ветвей выполнения.

## Структура проекта

```text
html-to-docx-api/
├── src/
│   ├── api.py
│   ├── cli.py
│   ├── client.py
│   ├── config.py
│   ├── logger.py
│   ├── models.py
│   ├── pony_storage.py
│   ├── storage.py
│   └── worker.py
├── tests/
├── data/
├── config.ini
├── example1.html
├── example2.html
├── example3.html
├── example4.html
├── example5.html
├── requirements.txt
├── run.bat
├── .gitignore
└── README.md
```

## Назначение модулей

| Модуль | Назначение |
|---|---|
| api.py | Обработчики HTTP API |
| cli.py | Преобразование HTML в DOCX |
| client.py | HTTP-клиент |
| config.py | Загрузка конфигурации |
| logger.py | Настройка журналирования |
| models.py | Модели данных |
| pony_storage.py | Хранилище SQLite |
| storage.py | Файловое хранилище |
| worker.py | Фоновый процесс |

## Требования

- Python 3.11.
- Зависимости из requirements.txt.

Основные библиотеки: Bottle, PonyORM, python-docx, lxml,
requests, websockets.

## Установка

Создание виртуального окружения:

```powershell
py -3.11 -m venv .venv
```

Активация виртуального окружения:

```powershell
.\.venv\Scripts\Activate.ps1
```

Установка зависимостей:

```powershell
python -m pip install -r requirements.txt
```

Установка инструментов тестирования:

```powershell
python -m pip install pytest hypothesis coverage ruff
```

## Запуск CLI

```powershell
python -m src.cli example1.html result.docx
```

Альтернативный запуск:

```powershell
.\run.bat example1.html result.docx
```

Первый аргумент определяет исходный HTML-файл,
второй — результирующий DOCX-файл.

## Запуск HTTP API

```powershell
python -m src.api
```

Сервер доступен по адресу:

http://127.0.0.1:8080

## Запуск фонового процесса

В отдельном терминале:

```powershell
python -m src.worker
```

Для одновременного запуска сервера и фонового процесса:

```powershell
.\run.bat
```

Для остановки процессов используется Ctrl+C
в соответствующих терминалах.

## Асинхронная обработка

1. Клиент отправляет HTTP-запрос на создание задачи.
2. HTTP API сохраняет запись Prompt в SQLite.
3. HTTP API возвращает информацию о созданной задаче.
4. Фоновый процесс извлекает необработанные задачи.
5. Фоновый процесс запускает CLI через subprocess.
6. CLI преобразует HTML-файл в DOCX.
7. Фоновый процесс сохраняет результат в Feedback.
8. Клиент получает результат через HTTP API.

## Конфигурация

Настройки фонового процесса находятся в config.ini.

```ini
[worker]
poll_interval = 5
```

Параметр poll_interval определяет интервал ожидания
между проверками базы данных в секундах.

## Журналирование

Журнал фонового процесса сохраняется в файле:

```text
data/journal.log
```

В журнал записываются:

- Запуск и остановка фонового процесса.
- Интервал опроса базы данных.
- Обнаружение новых задач.
- Начало преобразования.
- Успешное завершение преобразования.
- Продолжительность обработки.
- Ошибки выполнения.

## HTTP-заголовки

Для обращения к API используются заголовки:

- Content-Type: text/json.
- Accept: text/json.
- Accept-Language: ru-RU.

JSON-ответы передаются в кодировке UTF-8.

## Маршруты HTTP API

| Метод | Маршрут | Назначение |
|---|---|---|
| PUT | `/public/api/session/add/:uid` | Создание сеанса |
| POST | `/public/api/session/prune` | Удаление сеанса |
| POST | `/public/api/session/query` | Поиск сеанса |
| POST | `/public/api/session/update` | Изменение сеанса |
| PUT | `/public/api/prompt/add/:uid` | Создание задачи |
| POST | `/public/api/prompt/prune` | Удаление задачи |
| POST | `/public/api/prompt/query/:session` | Задачи сеанса |
| POST | `/public/api/prompt/update` | Изменение задачи |
| POST | `/public/api/feedback/query/:prompt` | Результаты |
| POST | `/public/api/report/query` | Формирование отчёта |

## Пример обращения к HTTP API

Подготовка заголовков:

```powershell
$headers = @{
    "Content-Type" = "text/json"
    "Accept" = "text/json"
    "Accept-Language" = "ru-RU"
}
```

Создание сеанса:

```powershell
Invoke-RestMethod -Method Put `
    -Uri "http://127.0.0.1:8080/public/api/session/add/101?locale=ru-RU" `
    -Headers $headers
```

Создание задачи:

```powershell
Invoke-RestMethod -Method Put `
    -Uri "http://127.0.0.1:8080/public/api/prompt/add/102?session=101&parameter=example1.html" `
    -Headers $headers
```

Получение результата после обработки задачи:

```powershell
Invoke-RestMethod -Method Post `
    -Uri "http://127.0.0.1:8080/public/api/feedback/query/102" `
    -Headers $headers
```

Для повторного создания задач необходимо использовать
свободные идентификаторы.

Результат преобразования:

```text
data/prompt_102.docx
```

## Хранение данных

База данных SQLite создаётся автоматически:

```text
data/app.sqlite
```

Сущности базы данных:

- Session — пользовательский сеанс.
- Prompt — задача преобразования.
- Feedback — результат выполнения задачи.

Таблицы SQLite:

- SessionEntity.
- PromptEntity.
- FeedbackEntity.

Хранилище поддерживает операции add, query, update и prune.

## Тестирование

Запуск всех тестов:

```powershell
python -m pytest -v
```

Запуск тестов фонового процесса:

```powershell
python -m pytest tests/test_worker.py tests/test_worker_loop.py -v
```

Запуск тестов конфигурации и журналирования:

```powershell
python -m pytest tests/test_config.py tests/test_logger.py -v
```

На момент последней проверки успешно проходят 103 теста.

## Покрытие кода

```powershell
python -m coverage erase
python -m coverage run -m pytest tests -q -W error
python -m coverage combine
python -m coverage report -m --fail-under=100
```

Создание HTML-отчёта:

```powershell
python -m coverage html
Invoke-Item htmlcov/index.html
```

Результаты итоговой проверки:

| Модуль | Покрытие |
|---|---:|
| api.py | 100% |
| cli.py | 100% |
| client.py | 100% |
| config.py | 100% |
| logger.py | 100% |
| models.py | 100% |
| pony_storage.py | 100% |
| storage.py | 100% |
| worker.py | 100% |
| ws_server.py | 100% |
| Общее покрытие | 100% |

Успешно выполнено 103 автоматических теста.
Покрыто 611 инструкций и 146 ветвей выполнения.
Ошибки и предупреждения отсутствуют.

Coverage учитывает выполнение дочерних процессов.

## Проверка качества кода

```powershell
python -m ruff check src tests --select E,F,C90,PLR0913,PLR2004,N --config "lint.mccabe.max-complexity=5" --config "lint.pylint.max-args=7" --config "line-length=80"
```

Сгенерированные документы, базы данных, журналы,
виртуальное окружение и отчёты покрытия исключаются из Git.


## ??????????? ??????

WebSocket-??????: ws://127.0.0.1:8765.

??????: python -m src.ws_server

????? APIClient.execute_prompt ??????? ?????? ????? HTTP API,
??????? ????????? ????? WebSocket ? ?????????? Feedback.

??????: await client.execute_prompt(prompt)

??? ?????????????? ?????????? ????? ???????????? asyncio.gather.
