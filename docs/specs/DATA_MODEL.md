# Данные KezekAI V1

Целевая модель PostgreSQL, редакция 2 · [Инварианты](../../SPEC.md) · [Транзакции](ARCHITECTURE.md)

Физические имена существующих таблиц сохраняем. Первичные ключи сущностей — UUID. Денежные суммы — целые ₸ без вычислений с плавающей точкой (предложение Q-09). Моменты времени — timestamptz, локальные часы без смещения. Недельный график по `Asia/Almaty`, 0 = понедельник, 6 = воскресенье.

| Таблица | Поля и ограничения |
|---|---|
| users | Уникальный нормализованный email, name, password_hash, role (customer, employee, admin), active. |
| businesses | name, уникальный slug, timezone, active, mode (at_business, at_customer), address, published. Для публикации приёма на месте нужен непустой адрес. Публичный путь выводится из slug. |
| memberships | Уникальная пара business_id и user_id, роль согласована с users. Владелец — admin своего нового бизнеса. Клиент может записываться по разным ссылкам без членства. |
| services | business_id, name, description, price_kzt ≥ 0, duration_minutes > 0, buffer_minutes ≥ 0 (0 по умолчанию), active. |
| service_addons | business_id, service_id, name, price_kzt, duration_minutes, active. Для каждого дополнения положительные добавка к цене и длительность. |
| employee_services | Уникальная тройка business_id, employee_user_id, service_id. Оба конца принадлежат одному бизнесу. Проверять роль employee. |
| business_hours / employee_hours | business_id, weekday, opens_at < closes_at, active. Для сотрудника также employee_user_id. Одна строка на день для бизнеса или конкретного сотрудника, без строки день закрыт. |
| bookings | business_id, customer_user_id, service_id, employee_user_id, start_at, end_at, status, created_at, idempotency_key. Дополнительно неизменяемый снимок ниже. Уникальная пара customer_user_id и idempotency_key. |
| booking_addons | business_id, booking_id, addon_id, name, price_kzt, duration_minutes на дату создания. Уникальная пара booking_id и addon_id. |
| jobs | Уникальный booking_id, business_id, assigned_employee_user_id, status, created_at. Адрес, время и состав читаются из снимка записи. Индекс по исполнителю и бизнесу. |
| status_events | business_id, entity_type, entity_id, from_status, to_status, actor_user_id, request_key, created_at. Только добавление. Отдельное событие на каждую изменившуюся сущность. |
| command_receipts | Уникальная пара actor_user_id и request_key, fingerprint, resource_id, operation. Различать повторы команды и несколько событий внутри неё. |
| notification_outbox / integration_states | Для Telegram уникальность на бизнес, запись, провайдера и событие подтверждения. Состояние и попытки без секретов. Интеграция по business_id и kind. |

## Снимок и целостность

- В bookings хранить service_name, base_price_kzt, base_duration_minutes, total_price_kzt, duration_minutes, buffer_minutes, mode, service_address. Дополнения копировать в booking_addons в той же транзакции. Старые записи не пересчитывать при чтении, изменении каталога или исполнителя. Удаление из каталога — деактивация с сохранением истории.
- `end_at = start_at + duration_minutes` в минутах. Продолжительность и итог включают каждую выбранную добавку. Адрес — непустое значение из профиля при визите или из формы при выезде. В публичные ответы адрес клиента не попадает.
- Целостность арендатора обеспечивать составными внешними ключами с business_id на уникальные пары родительских таблиц, включая услуги, дополнения, членство исполнителя и запись задания. Назначение в jobs должно совпадать с резервом в bookings при commit. Проверять, что выбранное дополнение принадлежит именно выбранной услуге.
- Одна активная бронь занимает `[start_at, end_at + buffer_minutes)`. Сохранить btree_gist и `ex_booking_employee_time_overlap` для requested, confirmed. Интервал tsrange вычислять в UTC до прибавления буфера, сравнение по равенству employee_user_id и пересечению интервалов. Отмена и завершение исключают строку из ограничения. Никогда не удалять исходную запись ради освобождения времени.
- Запись requested без задания. У confirmed единственное assigned или in_progress. У completed единственное completed. У cancelled задание отсутствует либо cancelled. Замена исполнителя не меняет статус. При каскадной отмене инициатор события — авторизованный пользователь, причина — отмена записи. Изменить старую уникальность status_events(actor_user_id, request_key), чтобы один запрос мог записать события и для записи, и для задания. Уникальность события включает тип и ID сущности.

## Переход с каркаса

Ввести Alembic от проверенной исходной схемы. Проверить чистую установку и обновление копии старой базы. Перед stamp существующей базы сверить структуру. Добавлять новые колонки поэтапно. Режим, цены, исходный адрес, исторические дополнения и квалификации у старых данных могут быть неизвестны. Не присваивать вымышленные значения. Сформировать отчёт только с ID, запросить недостающие значения владельца, остановить ужесточение ограничений и публикацию затронутых данных до сверки. Проверить старые отменённые записи с активными заданиями. Старые записи и события не стирать. Отдельная пустая база для тестов и синтетических примеров. Резервная копия и проверка восстановления до изменения общей базы.
