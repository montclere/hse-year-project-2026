# Артефакты чекпоинта 3

Главный документ — [отчёт](../checkpoint_3.md). Здесь лежат отобранные результаты, которые можно читать без запуска API. Сырые исторические логи остаются в игнорируемом `runs/`.

| Файлы | Назначение |
|---|---|
| `selection.json` | Выбор настроек до test |
| `provenance.json` | Манифесты запусков, источники, хеши, версии библиотек, полный расход |
| `dev_results.md/.json`, `test_results.md/.json` | Итоговые метрики и разрезы |
| `stability_results.md/.json` | Те же 40 dev-вопросов, три seed |
| `test_retrieval.md/.json` | BM25/E5 на парных RU/EN test-вопросах, без генерации |
| `retrieval_experiments.json` | Параметры и опыт с полнотой базы на dev |
| `metrics.csv` | Все разрезы сводных метрик в одной таблице |
| `dev_reviews.csv`, `test_reviews.csv`, `stability_reviews.csv` | Оценки ассистента, рубрика в инструкции запуска |
| `dev_answers.jsonl`, `test_answers.jsonl`, `stability_answers.jsonl` | Экспорт вопросов, эталонов, поиска, ответов, токенов и стоимости |
| `errors.csv` | Все 15 неуспехов выбранного RAG на test с типом ошибки |
| `corpus_review.md` | Известные ограничения извлечения источников |
| `review_sample.md`, `review_sample_keys.json` | Примеры для человеческой сверки и их связь с записями dev |

В экспорте сохранён текст найденных чанков в `hits`; `answer.context_ids` показывает, какие из них действительно переданы модели. Повтор текста контекста и поисковое представление исключены для компактности. Исходные манифесты и `run_hash` сохранены. `stability_answers` включает 40 записей seed 42, уже имеющихся в dev: их нельзя дважды суммировать при подсчёте расходов. Всего в трёх экспортах 440 строк и 400 уникальных ответов.

Метрики можно пересобрать без API:

```bash
.venv/bin/dnd-rag report --run reports/checkpoint_3/test_answers.jsonl --reviews reports/checkpoint_3/test_reviews.csv --output runs/test-report-copy.md
MPLCONFIGDIR="$PWD/.cache/matplotlib" .venv/bin/python scripts/plot_checkpoint.py
```

Экспорт не заменяет подготовленный корпус для нового поиска. Для повторной генерации нужны исходники, конфигурация, ключ и бюджет; порядок описан в [RUNNING.md](../../docs/RUNNING.md). Содержание SRD предоставлено Wizards of the Coast LLC по [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); происхождение и изменения описаны в [наборе вопросов](../../data/evaluation/README.md). Ответы моделей и оценки ассистента не являются официальным толкованием правил.
