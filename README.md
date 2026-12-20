<div align="center">

<img src="docs/img/banner.svg" alt="RAG-система / дообучение LLM под домен" width="100%">

<img src="https://readme-typing-svg.demolab.com?font=Inconsolata&weight=600&size=26&duration=3200&pause=700&color=4C8DF6&center=true&vCenter=true&repeat=true&width=900&height=60&lines=%D0%A2%D0%BE%D1%87%D0%BD%D1%8B%D0%B5+%D0%BE%D1%82%D0%B2%D0%B5%D1%82%D1%8B+%D0%BF%D0%BE+%D0%B1%D0%BE%D0%BB%D1%8C%D1%88%D0%BE%D0%BC%D1%83+%D0%BA%D0%BE%D1%80%D0%BF%D1%83%D1%81%D1%83+%D0%B4%D0%BE%D0%BA%D1%83%D0%BC%D0%B5%D0%BD%D1%82%D0%BE%D0%B2;Retrieval+%C2%B7+Generation+%C2%B7+Evaluation;%D0%9C%D0%B5%D0%BD%D1%8C%D1%88%D0%B5+%D0%B3%D0%B0%D0%BB%D0%BB%D1%8E%D1%86%D0%B8%D0%BD%D0%B0%D1%86%D0%B8%D0%B9+%E2%80%94+%D0%B1%D0%BE%D0%BB%D1%8C%D1%88%D0%B5+%D1%84%D0%B0%D0%BA%D1%82%D0%BE%D0%B2" alt="Точные ответы по большому корпусу документов · Retrieval · Generation · Evaluation" />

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

Помощник по открытым правилам **D&D 5e, редакции 2014 и 2024**. Принимает вопрос на русском, находит нужные правила и отвечает со ссылками на источники. Если материалов недостаточно, сообщает об этом.

**Как работает:** перевод вопроса на английский → поиск BM25 внутри выбранной редакции → ответ GPT-4.1-mini на русском.

Корпус — SRD 5.1 и 5.2.1; он покрывает часть опубликованных правил. Подробнее: [устройство системы](docs/architecture.md) и [источники данных](data/README.md).

<img src="docs/img/divider.svg" alt="" width="100%">

## Результаты

Baseline проверен на **80 отложенных вопросах**. Выбранный вариант — перевод + BM25 + GPT-4.1-mini; для сравнения использована та же LLM без контекста.

| Метрика | LLM без контекста | Выбранный RAG |
|---|---:|---:|
| Успешные вопросы: верный ответ с источниками либо корректный отказ | 2/80 · 2,5% | **65/80 · 81,25%** |
| Правильность содержания | 44/80 · 55% | 67/80 · 83,75% |
| Найдено хотя бы одно нужное подтверждение — Hit@5 | — | 92,11% |
| Полнота необходимых подтверждений — Evidence recall@5 | — | 87,72% |
| Качество позиции первого подтверждения — MRR@5 | — | 0,686 |
| Смешение редакций среди содержательных ответов | 2/78 · 2,56% | 1/71 · 1,41% |
| Ложные отказы на отвечаемые вопросы | 0/76 · 0% | 5/76 · 6,58% |
| Корректные отказы на вопросы вне корпуса | 2/4 · 50% | 4/4 · 100% |
| Время поиска p50 / p95 | — | 0,024 / 0,038 с |
| Полное время ответа p50 / p95 | 1,48 / 2,09 с | 2,96 / 4,10 с |
| Стоимость 80 вопросов | 4,40 ₽ | 12,65 ₽ |

Поиск оценивается на 76 отвечаемых вопросах. MRR выше, когда нужный фрагмент ближе к началу выдачи. p50 — медиана времени, p95 — время, в которое укладываются 95% запросов. У модели без контекста нет источников, поэтому её успехи по первой метрике — только корректные отказы; правильность содержания показана отдельно.

**Устойчивость:** на 40 dev-вопросах три запуска RAG с разными seed дали успех **83,3% ± 1,4 процентного пункта** (среднее ± стандартное отклонение). Это повторы тех же вопросов, а не новая тестовая выборка.

Оценки содержания и подтверждённости выставлены ассистентом по эталонам. Независимая проверка человеком и RAGAS ещё не проведены; четыре вопроса вне корпуса дают лишь предварительную оценку отказов. Все эксперименты и ошибки — в [отчёте чекпоинта 3](reports/checkpoint_3.md), анализ данных — в [EDA](notebooks/EDA.ipynb).

<img src="docs/img/divider.svg" alt="" width="100%">

## Чекпоинты

План адаптирован к RAG-проекту. Статусы отражают состояние реализации; содержание следующих этапов может уточняться.

| Этап | Что делаем в проекте | Состояние |
|---|---|---|
| 1. Постановка задачи | Тема, домен D&D, границы открытых правил и план работы | Подготовлено |
| 2. Данные и EDA | Сбор источников, извлечение PDF и анализ данных | Выполнено |
| 3. Baseline и оценка | Корпус чанков, BM25/E5, генерация, выбор параметров и test | Реализовано и оценено; нужна независимая проверка |
| 4. Сервис | FastAPI, история запросов, JWT, статистика и Docker Compose | API проверен локально, запуск контейнеров требует проверки |
| Промежуточная защита | Результаты первого семестра и план следующих экспериментов | Планируется |
| 5. Улучшение качества | Полнота поиска, вопросы на несколько правил, смешение редакций и отказы | Планируется |
| 6. Сравнение с дообучением | LoRA для открытой LLM и сравнение с RAG | Планируется |
| 7. Финальные доработки | MLflow, воспроизводимость, итоговая оценка и демо | Планируется |
| Итоговая защита | Отчёт, демонстрация системы и выводы | Планируется |

<img src="docs/img/divider.svg" alt="" width="100%">

## Запуск

Нужен **Python 3.12**. Команды выполняются из корня проекта.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
```

[Подготовьте источники и корпус](docs/RUNNING.md#2-источники-и-корпус). Если в `data/processed/baseline/` уже есть `chunks.jsonl` и `manifest.json`, этот шаг можно пропустить. Для запуска API с готовым корпусом достаточно установить `'.[api]'` вместо `'.[dev]'`.

### Сервис

Задайте `AITUNNEL_API_KEY` в локальном `.env` по [образцу](.env.example). Для настройки администратора запустите скрипт и дважды введите новый пароль. Скрипт заполнит пустые настройки, в том числе хеш пароля и секрет JWT.

```bash
.venv/bin/python scripts/setup_service.py
docker compose up --build
```

Compose запускает PostgreSQL и FastAPI. Для [запуска без Docker](docs/RUNNING.md#6-сервис-fastapi) достаточно SQLite. После настройки проверьте готовность из другого терминала.

```bash
curl -fsS http://127.0.0.1:8000/health
```

В [Swagger UI](http://127.0.0.1:8000/docs) откройте `POST /auth/token`, введите логин `admin` и свой пароль. Скопируйте значение `access_token` в **Authorize**. Теперь можно вызвать `POST /forward` через Swagger или передать токен в переменной `TOKEN` для curl.

```bash
curl -fsS http://127.0.0.1:8000/forward \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"Как работает Контрзаклинание?","version":"2024"}'
```

**Каждый вопрос может вызвать до двух платных запросов** к AITunnel. Проверка готовности, история и статистика работают локально. [Маршруты, настройки и тесты](docs/RUNNING.md#6-сервис-fastapi).

### Консоль

```bash
.venv/bin/dnd-rag ask 'What does Counterspell do?' --version 2024 --method bm25
.venv/bin/dnd-rag ask 'Как работает Контрзаклинание?' --version 2024 --method translated_bm25 --generate
```

Первая команда выполняет локальный поиск. Вторая использует тот же платный путь ответа, что и сервис.

<img src="docs/img/divider.svg" alt="" width="100%">

## Стек

<div align="center">

<img src="https://skillicons.dev/icons?i=python,pytorch,git,github&theme=dark&perline=4" alt="Python, PyTorch, Git, GitHub" />

<br/><br/>

![BM25](https://img.shields.io/badge/BM25-4C8DF6?style=flat-square)
![E5](https://img.shields.io/badge/Multilingual_E5_Small-1E50C8?style=flat-square)
![GPT](https://img.shields.io/badge/GPT--4.1--mini-0F2D69?style=flat-square)
![AITunnel](https://img.shields.io/badge/AITunnel_API-0B1F4D?style=flat-square)

</div>

BM25 — основной поиск после перевода; E5 — проверенный вариант смыслового поиска для сравнения. Данные хранятся в JSONL, векторы — в NumPy, настройки — в TOML. FastAPI принимает вопросы, SQLAlchemy сохраняет историю, Alembic управляет схемой БД. Проверки выполняются через pytest, Ruff и mypy.

<img src="docs/img/divider.svg" alt="" width="100%">

## Структура

```text
src/dnd_rag/   # корпус, поиск, генерация, оценка и CLI
  api/         # FastAPI, схемы Pydantic и JWT
  db/          # SQLAlchemy и история запросов
alembic/       # миграции БД
configs/       # настройки
scripts/       # получение данных и анализ экспериментов
tests/         # тесты
notebooks/     # исследование данных
data/          # источники и оценочные вопросы
docs/          # устройство системы и инструкция запуска
reports/       # результаты, графики и разбор ошибок
```

Скачанные данные, индексы, кеши, сырые логи и API-ключи исключены из Git.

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
