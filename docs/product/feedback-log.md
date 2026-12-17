# Журнал продуктовых отзывов

Рабочая таблица PostgreSQL — product_feedback. В Git нет выгрузки. Исторические R01/R02 остаются в [Discovery](cusdev-log.md). Эта инструкция предназначена для уполномоченного оператора с доступом к закрытой БД. Полномочия БД выдаются отдельно. Прикладные роли, включая admin, могут только отправлять отзывы.

| Поля | Назначение |
|---|---|
| id, created_at, source | UUID, время поступления, in_app |
| author_id, segment | Закрытая ссылка на отправителя, роль на момент отправки. При удалении пользователя ссылка обнуляется |
| category, description | Категория и свободный текст. Считать конфиденциальным и недоверенным |
| severity, priority, owner | Влияние, очередь, код ответственной команды |
| issue_number | Номер в Olzhas-KHusain/kezekAI. Вручную сверить URL и обратную ссылку на UUID |
| resolution, evidence | Что изменилось либо причина отказа, обезличенная ссылка на проверку и результат |
| first_response_at, triaged_at, resolved_at, verified_at, closed_at, dismissed_at | Фактические отметки событий с часовым поясом |
| status | Вычисляется PostgreSQL из заполненных этапов |

Не экспортировать текст в открытые инструменты. Ограничить чтение и изменение уполномоченными операторами, выдавать аналитикам только агрегаты. Проверять текст на случайно присланные данные и удалять лишнее при triage. Предложение для пилота — через 30 дней после завершения обезличивать описание и обнулять author_id. Автоматической очистки нет. Перед запуском согласовать сроки и доступ, включая резервные копии.

## Инструкция оператора

В psql получить очередь. Для одного ID проверить описание в защищённом сеансе. Задать переменную id через `\prompt 'Feedback UUID ' id`. Запускать каждую команду отдельно при наступлении соответствующего события. Остальные переменные задать через \prompt. Проверять UPDATE 1, при UPDATE 0 перечитать состояние. Не перезаписывать историю. Прямой привилегированный SQL позволяет исправлять поля, неизменяемого аудита нет.

```sql
SELECT id, created_at, segment, category, priority, owner, status
FROM product_feedback WHERE status NOT IN ('closed','dismissed')
ORDER BY priority NULLS FIRST, created_at;

UPDATE product_feedback SET first_response_at=clock_timestamp()
WHERE id=:'id' AND first_response_at IS NULL;

UPDATE product_feedback SET severity=:'severity', priority=:'priority',
 owner=:'owner', triaged_at=clock_timestamp()
WHERE id=:'id' AND status='new';

UPDATE product_feedback SET issue_number=:'issue'
WHERE id=:'id' AND status='triaged';

UPDATE product_feedback SET resolution=:'resolution', resolved_at=clock_timestamp()
WHERE id=:'id' AND status='linked';

UPDATE product_feedback SET evidence=:'evidence', verified_at=clock_timestamp()
WHERE id=:'id' AND status='resolved';

UPDATE product_feedback SET closed_at=clock_timestamp()
WHERE id=:'id' AND status='verified' AND first_response_at IS NOT NULL;

-- Альтернативный исход после triage и ответа без изменения продукта
UPDATE product_feedback SET dismissed_at=clock_timestamp(), resolution=:'reason'
WHERE id=:'id' AND status='triaged' AND first_response_at IS NOT NULL;
```

## Отчёт

[SQL](../../backend/app/feedback_report.sql) возвращает одну строку для когорты по времени создания [start, end) на момент запроса. Запуск из backend через SQLAlchemy с доступом только для чтения, границы ISO 8601 с часовым поясом. Команда читает переменные окружения START, END и ORIGIN. Выбирать VERIFIED_EXTERNAL для внешних аккаунтов. INTERNAL, UNKNOWN и TEST/SYNTHETIC считать раздельно. Текущая классификация аккаунта может измениться, удалённые авторы попадают в UNKNOWN. Даже VERIFIED_EXTERNAL требует проверки содержания перед использованием в AC9.

```python
from datetime import datetime
from os import environ
from pathlib import Path
from sqlalchemy import text
from app.db import engine

params = dict(start=datetime.fromisoformat(environ["START"]),
              end=datetime.fromisoformat(environ["END"]), origin=environ["ORIGIN"])
with engine.connect() as conn:
    print(conn.execute(text(Path("app/feedback_report.sql").read_text()), params).mappings().one())
```

| Метрика | Формула |
|---|---|
| Feedback volume | N = число всех поступлений в когорте, включая повторы |
| Time to first response | Среднее first_response_at − created_at |
| Time to triage | Среднее triaged_at − created_at |
| Time to resolution | Среднее resolved_at − created_at |
| Feedback-to-issue conversion rate | Число отзывов с issue_number / N |
| Resolution rate | Число resolved_at / N |
| Verified improvement rate | Число verified_at / число resolved_at |
| Feedback loop closure rate | (Число closed_at + число dismissed_at) / N |

Время в календарных часах по заполненным отметкам. Размеры выборок — responses, triaged, resolutions. С рабочими целями сравнивать отдельно по графику смен. Доли от 0 до 1. При нулевом знаменателе или отсутствии интервалов NULL означает N/A. При пустой когорте N = 0. Dismissal завершает коммуникацию и не увеличивает число улучшений.
