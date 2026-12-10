# Запуск и воспроизведение

Команды выполняются из корня репозитория. Подготовка корпуса и поиск работают локально. Перевод и генерация через API выполняются только с `--generate` и оплачиваются у провайдера.

## 1. Окружение

Нужен Python 3.12:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
export HF_HOME="$PWD/.cache/huggingface"
```

Для повторения окружения эксперимента на macOS arm64 можно установить пакет с ограничениями из снимка версий:

```bash
.venv/bin/python -m pip install -c requirements-rag.lock -e '.[dev]'
```

Для извлечения PDF и работы с EDA дополнительно нужны зависимости из `requirements.txt`:

```bash
.venv/bin/python -m pip install -r requirements.txt
```

Создайте `.env` по образцу [.env.example](../.env.example) и заполните `AITUNNEL_API_KEY`. Если `.env` уже существует, дополните его, сохранив свои значения. `AITUNNEL_MODEL` можно оставить пустым: используется `openai/gpt-4.1-mini` из конфигурации. Ключи не сохраняются в Git.

## 2. Источники и корпус

Скачать Markdown правил 2014:

```bash
.venv/bin/python scripts/download_data.py srd
```

Для 2024 скачайте PDF SRD 5.2.1 с [официальной страницы SRD](https://www.dndbeyond.com/srd) и сохраните как `data/raw/srd-5.2.1/SRD_CC_v5.2.1.pdf`. Затем извлеките текст:

```bash
.venv/bin/python scripts/extract_srd_2024.py
```

Входы подготовки указаны в [конфигурации](../configs/baseline.toml):

- `data/raw/srd-5.1/cc-srd5.md`;
- `data/interim/srd_2024/pages.jsonl`.

Если файлы уже есть, повторное скачивание и извлечение не требуется. Создать корпус и проверить подтверждения оценочных вопросов:

```bash
.venv/bin/dnd-rag prepare
.venv/bin/dnd-rag validate-questions
```

`prepare` скачивает токенайзер при первом запуске и сохраняет разделы, чанки и манифест в `data/processed/baseline/`. Для BM25 этого достаточно. Для E5 дополнительно построить векторный индекс:

```bash
.venv/bin/dnd-rag index
```

Первое построение индекса скачивает модель E5. Большая LLM локально не устанавливается.

## 3. Вопросы к системе

Поиск без обращения к API:

```bash
.venv/bin/dnd-rag ask 'What does Counterspell do?' --version 2024 --method bm25
.venv/bin/dnd-rag ask 'Как работает Контрзаклинание?' --version 2024 --method dense
```

Выбранный RAG с переводом и ответом на русском — до двух платных вызовов на вопрос:

```bash
.venv/bin/dnd-rag ask 'Как работает Контрзаклинание?' --version 2024 --method translated_bm25 --generate --output runs/example.json
```

В результате `search_query` содержит реальный поисковый запрос, `hits` — найденные фрагменты, `answer.context` — переданный материал, `answer.sources` — происхождение цитат. Редакция обязательна. Настройки моделей и размеров находятся в одном TOML-файле.

## 4. Эксперименты и оценка

Поиск на парных русских и английских dev-вопросах, без API:

```bash
.venv/bin/dnd-rag evaluate --split dev --languages ru en --methods bm25 dense --output runs/dev-search.jsonl
.venv/bin/dnd-rag report --run runs/dev-search.jsonl --output runs/dev-search.md
```

Небольшой оплачиваемый пилот — до шести вызовов:

```bash
.venv/bin/dnd-rag evaluate --split dev --limit 2 --methods no_context bm25 dense --generate --max-calls 6 --output runs/pilot.jsonl
```

Перед массовым запуском проверить стоимость пилота и установить денежный лимит ключа у провайдера. `--max-calls` ограничивает число попыток **одной команды**, а не общий расход в рублях. Клиент не выполняет скрытых повторов. Результат сохраняется после каждого вопроса; `--resume` продолжает файл только при совпадении кода, данных и настроек. Сохранённые ошибки не повторяются автоматически.

### Разметка ответов

```bash
.venv/bin/dnd-rag review --run runs/pilot.jsonl --output runs/pilot_reviews.csv
```

Заполнить CSV по рубрике:

- `correct`: 1, если содержание верно, отвечает на вопрос и учитывает существенные условия; иначе 0. Добавленные неверные подробности считаются ошибкой.
- `supported`: 1, если ключевые утверждения подтверждены приведёнными источниками; иначе 0. Для LLM без контекста и отказа без цитат — 0.
- `version_error`: 1, если использовано правило другой редакции; иначе 0.
- `reviewer_kind`: `human` или `assistant` по фактическому проверяющему.
- `notes`: причина оценки.

```bash
.venv/bin/dnd-rag report --run runs/pilot.jsonl --reviews runs/pilot_reviews.csv --output runs/pilot-report.md
```

Итоговые метрики появляются только для полностью размеченной группы. Успех отвечаемого вопроса требует верности, подтверждений, нужной версии и корректного формата/статуса. Успех неотвечаемого — корректный отказ. Наличие существующего ID цитаты само по себе не доказывает подтверждённость.

### Воспроизведение серии чекпоинта 3

Настройки зафиксированы до test в [selection.json](../reports/checkpoint_3/selection.json). Полные манифесты и метрики — в [артефактах](../reports/checkpoint_3/README.md). При новом запуске выбирайте новый путь результата: существующий файл команда не перезаписывает.

```bash
.venv/bin/dnd-rag evaluate --split dev --methods no_context bm25 dense --generate --max-calls 120 --output runs/dev-baseline-v2.jsonl
.venv/bin/dnd-rag evaluate --split dev --methods translated_bm25 --generate --max-calls 80 --output runs/dev-translated-v2.jsonl
.venv/bin/dnd-rag evaluate --split dev --methods translated_bm25 --seeds 11 22 --generate --max-calls 160 --output runs/dev-seeds.jsonl
.venv/bin/dnd-rag evaluate --split test --methods no_context translated_bm25 --generate --max-calls 240 --output runs/test-answers.jsonl
.venv/bin/dnd-rag evaluate --split test --languages ru en --methods bm25 dense --output runs/test-retrieval.jsonl
```

Параметры подбираются на dev. Просмотренные test-примеры нельзя использовать для настройки и затем объявлять независимой оценкой. API может не гарантировать воспроизводимость по seed, поэтому сохраняются фактические ответы.

Для сравнения размеров чанка подготовить отдельный корпус:

```bash
.venv/bin/dnd-rag --chunk-tokens 256 prepare
.venv/bin/dnd-rag --chunk-tokens 256 index
.venv/bin/python scripts/compare_retrieval.py --translations runs/dev-translated-v2.jsonl
```

Последняя команда работает без API: повторно использует реальные переводы из dev-прогона. Она сравнивает top-k, чанки, заголовки, стоп-слова и 10/25/50/100% исходных разделов. Это опыт с полнотой базы знаний, а не обучение на долях QA-эталонов.

Метрики и графики из сохранённых результатов можно пересобрать без API:

```bash
.venv/bin/dnd-rag report --run reports/checkpoint_3/test_answers.jsonl --reviews reports/checkpoint_3/test_reviews.csv --output runs/test-report-copy.md
MPLCONFIGDIR="$PWD/.cache/matplotlib" .venv/bin/python scripts/plot_checkpoint.py
```

### Дополнительные источники EDA

Для RAG они не обязательны:

```bash
.venv/bin/python scripts/download_data.py open5e
.venv/bin/python scripts/download_data.py se-filter --posts data/raw/stackexchange/Posts.xml
```

`Posts.xml` берётся из дампа RPG Stack Exchange. Назначение и границы использования источников описаны в [data/README.md](../data/README.md).

## 5. Проверки кода

```bash
.venv/bin/python -m pytest -q
.venv/bin/ruff check src tests scripts/compare_retrieval.py scripts/plot_checkpoint.py
.venv/bin/ruff format --check src tests scripts/compare_retrieval.py scripts/plot_checkpoint.py
```

Тесты используют локальные примеры и имитацию API-клиента; платных вызовов не делают.
