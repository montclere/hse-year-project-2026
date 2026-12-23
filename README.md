<div align="center">

<img src="docs/img/banner.svg" alt="RAG-система / дообучение LLM под домен" width="100%">

<img src="https://readme-typing-svg.demolab.com?font=Inconsolata&weight=600&size=26&duration=3200&pause=700&color=4C8DF6&center=true&vCenter=true&repeat=true&width=900&height=60&lines=%D0%A2%D0%BE%D1%87%D0%BD%D1%8B%D0%B5+%D0%BE%D1%82%D0%B2%D0%B5%D1%82%D1%8B+%D0%BF%D0%BE+%D0%B1%D0%BE%D0%BB%D1%8C%D1%88%D0%BE%D0%BC%D1%83+%D0%BA%D0%BE%D1%80%D0%BF%D1%83%D1%81%D1%83+%D0%B4%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%BE%D0%B2;Retrieval+%E2%86%92+Generation+%E2%86%92+Evaluation;%D0%9C%D0%B5%D0%BD%D1%8C%D1%88%D0%B5+%D0%B3%D0%B0%D0%BB%D0%BB%D1%8E%D1%86%D0%B8%D0%BD%D0%B0%D1%86%D0%B8%D0%B9+%D0%B8+%D0%BF%D1%80%D0%BE%D0%B2%D0%B5%D1%80%D1%8F%D0%B5%D0%BC%D1%8B%D0%B5+%D0%B8%D1%81%D1%82%D0%BE%D1%87%D0%BD%D0%B8%D0%BA%D0%B8" alt="Точные ответы по большому корпусу документов · Retrieval · Generation · Evaluation" />

<br/>

![Status](https://img.shields.io/badge/status-in_progress-4C8DF6?style=flat-square)
![Level](https://img.shields.io/badge/level-PRO-1E50C8?style=flat-square)
![Task](https://img.shields.io/badge/task-QA_%2B_text_generation-0F2D69?style=flat-square)
![Year](https://img.shields.io/badge/%D0%B3%D0%BE%D0%B4%D0%BE%D0%B2%D0%BE%D0%B9_%D0%BF%D1%80%D0%BE%D0%B5%D0%BA%D1%82-2026%E2%80%932027-0B1F4D?style=flat-square)

[**О проекте**](#о-проекте) &nbsp;•&nbsp;
[**Результаты**](#результаты) &nbsp;•&nbsp;
[**Чекпоинты**](#чекпоинты) &nbsp;•&nbsp;
[**Запуск**](#запуск) &nbsp;•&nbsp;
[**Стек**](#стек) &nbsp;•&nbsp;
[**Структура**](#структура) &nbsp;•&nbsp;
[**Команда**](#команда)

</div>

<img src="docs/img/divider.svg" alt="" width="100%">

## О проекте

Помощник отвечает на вопросы по открытым правилам **D&D 5e**. Задайте вопрос на русском и выберите редакцию — **2014** или **2024**. В ответе будет ссылка на нужный раздел правил.

Например, в 2014 году действие «Контрзаклинания» зависит от уровня заклинания. В редакции 2024 года цель делает спасбросок Телосложения. Чтобы разделить эти случаи, сервис ищет только в выбранной редакции.

**Как это работает** — GPT-4.1-mini переводит вопрос на английский, BM25 находит до пяти фрагментов, затем модель отвечает по ним на русском. Если подтверждений мало, сервис возвращает `insufficient_evidence`.

В базу входят SRD 5.1 и SRD 5.2.1. Они покрывают часть опубликованных правил. [Источники данных](data/README.md) · [Устройство системы](docs/architecture.md)

<img src="docs/img/divider.svg" alt="" width="100%">

## Результаты

На **80 отложенных вопросах** сравнили GPT-4.1-mini с поиском по правилам и без него. С поиском модель дала **67 верных ответов из 80**. Более строгий критерий прошли **65 из 80** — для этого нужен верный ответ по выбранной редакции с источниками либо обоснованный отказ.

| Метрика | GPT-4.1-mini без поиска | С поиском по правилам |
|---|---:|---:|
| Успешные ответы и обоснованные отказы | 2/80 · 2,5% | **65/80 · 81,25%** |
| Верное содержание | 44/80 · 55% | 67/80 · 83,75% |
| Найдено хотя бы одно подтверждение (Hit@5) | — | 92,11% |
| Полнота подтверждений (Evidence recall@5) | — | 87,72% |
| Позиция первого подтверждения (MRR@5) | — | 0,686 |
| Смешение редакций в содержательных ответах | 2/78 · 2,56% | 1/71 · 1,41% |
| Ложные отказы | 0/76 · 0% | 5/76 · 6,58% |
| Верные отказы на вопросы вне корпуса | 2/4 · 50% | 4/4 · 100% |
| Время поиска p50 / p95 | — | 0,024 / 0,038 с |
| Полное время ответа p50 / p95 | 1,48 / 2,09 с | 2,96 / 4,10 с |
| Стоимость 80 вопросов | 4,40 ₽ | 12,65 ₽ |

Без поиска модель не получает источников, поэтому по первой метрике ей засчитываются только верные отказы. Для сравнения содержания смотрите вторую строку. Сложнее всего системе дались вопросы на сочетание нескольких правил — 6 успехов из 12.

Поиск оценивали на 76 вопросах с ответом в правилах. Чем ближе первое подтверждение к началу выдачи, тем выше MRR. p50 — медиана времени, p95 — время, в которое укладываются 95% запросов.

**Устойчивость.** На одних и тех же 40 dev-вопросах три запуска с разными seed дали в среднем 83,3% успешных ответов. Стандартное отклонение составило 1,4 процентного пункта.

Ответы оценивал ИИ-ассистент по эталонам. Независимой проверки человеком и оценки RAGAS пока не было.

[Анализ данных](notebooks/EDA.ipynb) · [Набор вопросов](data/evaluation/README.md) · [Эксперименты и ошибки](reports/checkpoint_3.md)

<img src="docs/img/divider.svg" alt="" width="100%">

## Чекпоинты

| Этап | Что входит | Состояние |
|---|---|---|
| 1. Постановка задачи | Выбор темы, редакций и источников | Готово |
| 2. Данные и EDA | Сбор правил, извлечение текста из PDF и анализ данных | Готово |
| 3. Baseline и оценка | Сравнение BM25 и E5, подбор настроек, оценка ответов | Есть результаты, нужна независимая проверка |
| 4. Сервис | FastAPI, JWT, история, статистика и Docker Compose | API проверен локально. Для контейнеров настроена [проверка в CI](.github/workflows/ci.yml) |
| Промежуточная защита | Результаты первого семестра и план экспериментов | В планах |
| 5. Улучшение качества | Поиск по нескольким правилам, смешение редакций и отказы | В планах |
| 6. Сравнение с дообучением | LoRA для открытой модели и сравнение с RAG | В планах |
| 7. Финальные доработки | MLflow, воспроизводимость и итоговая оценка | В планах |
| Итоговая защита | Отчёт и демонстрация системы | В планах |

<img src="docs/img/divider.svg" alt="" width="100%">

## Запуск

Нужны Python 3.12, Docker с Compose и ключ AITunnel. Выполняйте команды из корня проекта. Для [тестов](#тесты) ключ и скачанные правила не нужны.

**1. Настроить доступ**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[api]'
.venv/bin/python scripts/setup_service.py
```

Задайте пароль для пользователя `admin`. Скрипт запишет в `.env` хеш пароля, секрет JWT и пароль PostgreSQL. Добавьте в этот файл свой `AITUNNEL_API_KEY`. Все настройки перечислены в [.env.example](.env.example).

**2. Подготовить правила**

Если в `data/processed/baseline/` уже есть `chunks.jsonl` и `manifest.json`, пропустите этот шаг.

Скачайте [английский PDF SRD 5.2.1](https://www.dndbeyond.com/srd) и сохраните его как `data/raw/srd-5.2.1/SRD_CC_v5.2.1.pdf`. Скрипт скачает правила 2014 года отдельно.

```bash
.venv/bin/python -m pip install -e '.[ml]' -r requirements.txt
.venv/bin/python scripts/download_data.py srd
.venv/bin/python scripts/extract_srd_2024.py
.venv/bin/dnd-rag prepare
```

Команда `prepare` скачивает токенизатор и разбивает правила на фрагменты. Векторный индекс для сервиса не нужен.

### Сервис

```bash
docker compose up --build -d --wait
curl -fsS http://127.0.0.1:8000/health
```

Ожидаемый ответ — HTTP 200 и `{"status":"ready"}`. Проверка готовности обращается к базе и проверяет наличие обеих редакций в памяти.

Compose запускает PostgreSQL и FastAPI. Перед стартом API команда `alembic upgrade head` создаёт таблицу истории в пустой базе. История заполняется при запросах к `/forward`. Правила читаются из файлов. После `docker compose down` история остаётся в томе PostgreSQL.

[Запуск без Docker с SQLite и ручное применение миграций](docs/RUNNING.md#6-сервис-fastapi)

**Пример запроса**

Откройте [Swagger UI](http://127.0.0.1:8000/docs). В `POST /auth/token` нажмите **Try it out**, введите логин и пароль, затем нажмите **Execute**. Скопируйте значение `access_token` в **Authorize** без префикса `Bearer`.

**Один вопрос может вызвать два платных запроса к AITunnel** — перевод и генерацию ответа. Для вызова из терминала вставьте полученный токен в переменную `TOKEN`.

```bash
TOKEN='вставьте_токен'
curl -fsS http://127.0.0.1:8000/forward \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"Как работает Контрзаклинание?","version":"2024"}'
```

Пример ответа HTTP 200 в сокращённом виде. Формулировка может меняться.

```json
{
  "status": "answered",
  "version": "2024",
  "answer": "Цель делает спасбросок Телосложения. При провале заклинание не действует, а ячейка не расходуется.",
  "sources": [
    {
      "source_id": "srd-5.2.1",
      "section_path": ["Spells", "Spell Descriptions", "Counterspell"],
      "pages": [120]
    }
  ]
}
```

При вызове `POST /forward` Pydantic проверяет вопрос и редакцию. Через `Depends` FastAPI проверяет JWT и открывает сессию базы. Затем `Pipeline.ask` выполняет перевод, поиск и генерацию. Сервис сверяет идентификаторы источников и сохраняет результат через SQLAlchemy.

| Маршрут | Что делает |
|---|---|
| `GET /info` и `GET /health` | Показывают модель, редакции и готовность сервиса. Доступны без токена |
| `POST /auth/token` | Выдаёт JWT по логину и паролю |
| `POST /forward` | Принимает `question` и `version` (`"2014"` или `"2024"`) |
| `GET /history?version=2024&limit=5&offset=0` | Возвращает пять последних запросов по редакции 2024. Есть фильтр `status` |
| `GET /stats` | Показывает число ответов, отказов и ошибок, среднее время, p50, p95 и p99 |
| `DELETE /history` | Удаляет всю историю и обнуляет статистику |

Для последних четырёх маршрутов нужен JWT. [Форматы запросов и коды ошибок](docs/RUNNING.md#6-сервис-fastapi)

### Консоль

С готовым корпусом можно запустить поиск без ключа и без обращения к модели.

```bash
.venv/bin/dnd-rag ask 'What does Counterspell do?' --version 2024 --method bm25
```

Для ответа на русском с переводом вопроса добавьте `--generate`. Эта команда использует платный API.

```bash
.venv/bin/dnd-rag ask 'Как работает Контрзаклинание?' --version 2024 --method translated_bm25 --generate
```

### Тесты

Для локальной проверки достаточно Python 3.12. Тесты используют временную SQLite, небольшой набор правил и имитацию ответов модели.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
.venv/bin/python -m pytest -q
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy
```

[GitHub Actions](.github/workflows/ci.yml) запускает эти проверки при push и открытии или обновлении PR. Отдельный тест собирает образ, запускает API и PostgreSQL, проверяет миграции и работу без прав root. Он создаёт запись через `/forward`, проверяет защиту удаления и дважды пересоздаёт контейнеры, чтобы проверить сохранение и удаление истории.

Для запуска этого теста вручную нужен Docker Compose и свободный порт 8000.

```bash
.venv/bin/python -m pytest -v -s tests/compose_smoke.py
```

Тест создаёт отдельный том PostgreSQL и удаляет его в конце. Роль AITunnel выполняет локальный HTTP-сервис.

<img src="docs/img/divider.svg" alt="" width="100%">

## Стек

<div align="center">

<img src="https://skillicons.dev/icons?i=python,pytorch,git,github&theme=dark&perline=4" alt="Python, PyTorch, Git, GitHub" />

<br/><br/>

![BM25](https://img.shields.io/badge/BM25-4C8DF6?style=flat-square)
![E5](https://img.shields.io/badge/Multilingual_E5_Small-1E50C8?style=flat-square)
![GPT](https://img.shields.io/badge/GPT--4.1--mini-0F2D69?style=flat-square)
![AITunnel](https://img.shields.io/badge/AITunnel-0B1F4D?style=flat-square)

</div>

Для поиска сервис использует BM25. В экспериментах его сравнивали с мультиязычной моделью E5. Текст правил хранится в JSONL, векторы E5 — в NumPy, настройки — в [baseline.toml](configs/baseline.toml).

API написан на FastAPI. История хранится в PostgreSQL или SQLite. За работу с данными отвечает SQLAlchemy, за миграции — Alembic.

<img src="docs/img/divider.svg" alt="" width="100%">

## Структура

```text
src/dnd_rag/   # подготовка правил, поиск, генерация, оценка и CLI
  api/         # маршруты FastAPI, схемы Pydantic и JWT
  db/          # модели SQLAlchemy и работа с историей
alembic/       # миграции базы данных
configs/       # настройки поиска и генерации
scripts/       # загрузка данных и эксперименты
tests/         # тесты API, поиска и Docker Compose
notebooks/     # исследование данных
data/          # источники и оценочные вопросы
docs/          # устройство системы и инструкции
reports/       # результаты, графики и разбор ошибок
```

Скачанные правила, индексы, сырые логи и ключи остаются локально. [Как воспроизвести эксперименты](docs/RUNNING.md)

<img src="docs/img/divider.svg" alt="" width="100%">

## Команда

<div align="center">

<table>
  <tr>
    <td align="center" width="340">
      <br/>
      <img src="https://img.shields.io/badge/%D0%9A%D1%83%D1%80%D0%B0%D1%82%D0%BE%D1%80-0F2D69?style=for-the-badge" alt="Куратор" />
      <br/><br/>
      <b>Мовсумов Денис</b>
      <br/>
      <sub>Руководитель проекта</sub>
      <br/><br/>
    </td>
    <td align="center" width="340">
      <br/>
      <img src="https://img.shields.io/badge/%D0%A1%D1%82%D1%83%D0%B4%D0%B5%D0%BD%D1%82-1E50C8?style=for-the-badge" alt="Студент" />
      <br/><br/>
      <b>Армбристер Владислав</b>
      <br/>
      <sub>Исполнитель проекта</sub>
      <br/><br/>
      <a href="https://github.com/montclere"><img src="https://img.shields.io/badge/@montclere-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub @montclere" /></a>
      <br/><br/>
    </td>
  </tr>
</table>

</div>

<img src="docs/img/divider.svg" alt="" width="100%">

<div align="center">

<img src="docs/img/footer.svg" alt="RAG-система / дообучение LLM под домен" width="100%">

</div>
