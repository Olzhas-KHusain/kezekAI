# Уведомления через Telegram · #70

Решение владельца от 15 декабря 2026

- Telegram — основной канал уведомлений. Причина: одобрение шаблонов и бизнес-проверка Meta могут занять дни, а Bot API Telegram доступен сразу после создания бота.
- Адаптер WhatsApp остаётся в коде как необязательный канал. Его код, таблицы и тесты не удаляются.
- Пользователь сам подключает чат: открывает ссылку `t.me/<bot>?start=<код>` в кабинете и нажимает «Старт». Без согласия сообщения не отправляются.
- Шаблоны не нужны: бот отправляет обычный текст.

## Цель

Добавить Telegram как основной канал уведомлений о записях и напоминаний. Сохранить WhatsApp как необязательный канал. Не менять правила записи, оплаты и доступа.

## Архитектура

Существующие события `booking_notice_events` уже пишутся в одной транзакции с изменением записи. Функция `record_change` в `backend/app/integrations/notices.py` ставит доставки в очередь по подписанным контактам. Добавляем вторую пару таблиц `telegram_contacts` и `telegram_deliveries`, отдельный worker `backend/app/integrations/telegram_worker.py` и API подписки.

Worker работает на long polling `getUpdates`: публичный webhook не нужен, локальная проверка работает без HTTPS. Смещение обновлений хранится в таблице `telegram_bot_state`, чтобы рестарт не терял и не повторял команды подписки.

## Глобальные ограничения

- Интерфейс и сообщения на русском, время по Алматы (UTC+5), цены в тенге.
- Секреты только в окружении и Kubernetes Secret. В Git, логи и ответы API значения не попадают.
- Отсутствие Telegram или сбой отправки не влияют на создание и изменение записи.
- Повтор команды не создаёт второе сообщение и не меняет чужую подписку.
- Один чат Telegram принадлежит одному пользователю; один пользователь имеет не больше одного чата.
- Формат коммитов и PR: `Refs #70` или `Closes #70`; обновлять `PROGRESS.md`.

## Файлы

- Create: `backend/migrations/versions/012_telegram_notifications.py`
- Create: `backend/app/integrations/telegram_worker.py`
- Create: `backend/app/api/telegram.py`
- Create: `backend/tests/test_telegram.py`
- Create: `frontend/src/features/NotificationSettings.tsx`
- Modify: `backend/app/config.py`, `backend/app/models.py`, `backend/app/main.py`, `backend/app/integrations/notices.py`
- Modify: `openapi.yaml`, `frontend/src/api/generated.d.ts`
- Modify: `frontend/src/Workspace.tsx`, удалить `frontend/src/features/WhatsAppSettings.tsx` после замены на общий компонент
- Modify: `compose.yaml`, `k8s/base/app.yaml`, `k8s/base/network.yaml`, `k8s/README.md`, `.env.example`, `.github/workflows/integrations.yml`, `scripts/sync-integrations.sh`
- Modify: `SPEC.md`, `AGENTS.md`, `PLAN.md`, `docs/deployment/integrations.md`, `docs/deployment/catalog.md` (только если меняется текст о каналах), `PROGRESS.md`, `CHANGELOG.md`

## Точки внимания

- Пользователь запускает бота без команды `/start <код>`: бот отвечает подсказкой открыть ссылку из кабинета, подписка не создаётся.
- Чат уже привязан к другому пользователю: подписка отклоняется, чужой чат не перезаписывается.
- Просроченный или повторно использованный код: подписка не создаётся, бот отвечает понятным текстом.
- Несколько событий по одной записи подряд (подтверждение, затем отмена): worker пропускает устаревшее событие по текущему статусу записи.
- Telegram отвечает `403` (бот заблокирован) или `400` (чат не найден): доставка получает `failed` и не повторяется бесконечно.
- Сетевая ошибка после отправки: статус `uncertain`, автоматический повтор не создаёт дубль без проверки.

## Задача 1: Решение владельца в документации

**Файлы:**
- Modify: `SPEC.md`, `AGENTS.md`, `PLAN.md`, `docs/OPEN_QUESTIONS.md`
- Modify: `PROGRESS.md`

**Шаги:**
- [ ] В `SPEC.md` и `PLAN.md` записать: 15.12.2026 владелец выбрал Telegram основным каналом, WhatsApp остаётся необязательным. Убрать формулировку «WhatsApp вместо Telegram».
- [ ] В `AGENTS.md` заменить строку о замене Telegram на WhatsApp на: Telegram основной канал, WhatsApp необязательный адаптер; не называть неподключённый канал живой интеграцией.
- [ ] В `PROGRESS.md` добавить запись с причиной решения, ссылкой на Issue #70 и путём к этому плану.
- [ ] Проверка: `git diff --check`. Коммит `docs: record Telegram as the primary notification channel` с `Refs #70`.

## Задача 2: Конфигурация, схема и модели

**Файлы:**
- Modify: `backend/app/config.py`, `backend/app/models.py`
- Create: `backend/migrations/versions/012_telegram_notifications.py`
- Test: `backend/tests/test_telegram.py`
- Modify: `.env.example`, `.github/workflows/integrations.yml`, `scripts/sync-integrations.sh`

**Интерфейсы:**
- Produces: `settings.telegram_bot_token: str`, `settings.telegram_bot_username: str`, `settings.telegram_api_base: str = "https://api.telegram.org"`, `settings.telegram_reminder_minutes: int = 1440`, свойство `settings.telegram_enabled -> bool`.

- [ ] **Шаг 1: Тест на конфигурацию.** В `test_telegram.py` проверить: `telegram_enabled` ложно без токена или имени бота; ложно при токене не по шаблону `^\d+:[A-Za-z0-9_-]{30,}$` или имени не по `^[A-Za-z0-9_]{5,32}$`; истинно при корректных значениях.
- [ ] **Шаг 2: Запустить тест и увидеть ошибку.** `docker compose -p kezekai-v1 run --rm --no-deps -T api sh -c 'TEST_DATABASE_URL="${DATABASE_URL}_test" python -m pytest tests/test_telegram.py -q'` → FAIL, полей нет.
- [ ] **Шаг 3: Добавить поля в `Settings`.** Значения по умолчанию пустые, токен и имя бота только из окружения `TELEGRAM_BOT_TOKEN` и `TELEGRAM_BOT_USERNAME`. Добавить их в `.env.example` без значений, в `integrations.yml` и `sync-integrations.sh` рядом с остальными секретами.
- [ ] **Шаг 4: Миграция `012_telegram_notifications`.** Таблицы:
  - `telegram_contacts`: `user_id uuid primary key references users(id) on delete cascade`, `chat_id bigint unique`, `link_hash text`, `expires_at timestamptz`, `consent_at timestamptz`.
  - `telegram_deliveries`: как `whatsapp_deliveries` (`id`, `event_id` references `booking_notice_events(id)`, `user_id`, `kind`, `due_at`, `status`, `attempts`, `provider_id`, `created_at`), индекс `ix_telegram_due` на `due_at` где `status='pending'`.
  - `telegram_bot_state`: `id smallint primary key check (id=1)`, `update_offset bigint not null default 0`.
  Downgrade удаляет три таблицы.
- [ ] **Шаг 5: Модели.** Добавить `TelegramContact`, `TelegramDelivery`, `TelegramBotState` в `models.py` по образцу таблиц WhatsApp.
- [ ] **Шаг 6: Проверка.** Тест из шага 1 проходит; `alembic upgrade head` на тестовой БД применяет 012 и `alembic downgrade 011` откатывает. Коммит `feat(telegram): add settings and schema` с `Refs #70`.

## Задача 3: API подписки, OpenAPI и типы

**Файлы:**
- Create: `backend/app/api/telegram.py`
- Modify: `backend/app/main.py`, `backend/app/api/admin.py`
- Modify: `openapi.yaml`, `frontend/src/api/generated.d.ts`
- Test: `backend/tests/test_telegram.py`

**Интерфейсы:**
- Produces: `GET /api/v1/notifications/telegram -> {"available": bool, "subscribed": bool}`; `POST /api/v1/notifications/telegram/link -> {"url": str}`; `POST /api/v1/notifications/telegram/unsubscribe -> {"subscribed": false}`. Все требуют `current_user`. В `admin.py` статус интеграции `telegram`: `configured` / `not_configured`.

- [ ] **Шаг 1: Тесты API.** При выключенном Telegram `GET` даёт `available=false`; `link` даёт `503`; `POST unsubscribe` идемпотентен. При включённом: `link` возвращает URL `https://t.me/<username>?start=<код>` и сохраняет только SHA-256 кода и срок `now()+10 minutes`; повторный `link` заменяет прежний код; `unsubscribe` удаляет контакт и переводит `pending` доставки пользователя в `skipped`.
- [ ] **Шаг 2: Запустить тесты и увидеть ошибку.**
- [ ] **Шаг 3: Реализовать роутер.** Подключить в `main.py` рядом с `whatsapp.router` с префиксом `API_PREFIX`. Код генерировать `secrets.token_urlsafe(24)`, в БД писать `hashlib.sha256(code.encode()).hexdigest()`. В `link` не возвращать код повторно после истечения срока.
- [ ] **Шаг 4: Обновить `openapi.yaml`** тремя путями и схемами ответов, затем `npm --prefix frontend run typegen`; `git diff --exit-code -- frontend/src/api/generated.d.ts` после коммита типов.
- [ ] **Шаг 5: Проверка.** Тесты задачи проходят. Коммит `feat(telegram): add subscription API` с `Refs #70`.

## Задача 4: Постановка Telegram-доставок в очередь

**Файлы:**
- Modify: `backend/app/integrations/notices.py`
- Test: `backend/tests/test_telegram.py`

**Интерфейсы:**
- Consumes: `settings.telegram_enabled`, `settings.telegram_reminder_minutes`, таблицы `telegram_contacts`, `telegram_deliveries`.

- [ ] **Шаг 1: Тесты событий.** С подписанным Telegram-контактом событие `requested` создаёт доставку владельцу, `confirmed` — клиенту и напоминание клиенту через `telegram_reminder_minutes` до начала. Без контакта и без `consent_at` доставка не создаётся. Событие с `actor` — сам получатель не получает уведомление. Отменённая доставка не появляется. При включённых обоих каналах создаются и WhatsApp-, и Telegram-доставки.
- [ ] **Шаг 2: Запустить тест и увидеть ошибку.**
- [ ] **Шаг 3: Расширить `record_change`.** После блока WhatsApp добавить независимый блок Telegram: если `settings.telegram_enabled`, для тех же получателей вставлять в `telegram_deliveries` по контактам с `consent_at IS NOT NULL AND chat_id IS NOT NULL`. Напоминание — при `kind == "confirmed"` и `due > now`.
- [ ] **Шаг 4: Проверка.** Тесты `test_telegram.py` и `test_whatsapp.py` проходят. Коммит `feat(telegram): enqueue booking notifications` с `Refs #70`.

## Задача 5: Worker Telegram: подписка и доставка

**Файлы:**
- Create: `backend/app/integrations/telegram_worker.py`
- Test: `backend/tests/test_telegram.py`
- Modify: `compose.yaml`, `k8s/base/app.yaml`, `k8s/base/network.yaml`

**Интерфейсы:**
- Produces: `apply_update(db, update) -> None` для команд `/start <код>` и `/stop`; `deliver_one(client) -> bool`; `poll_once(client) -> None`; `main()`. Запуск: `python -m app.integrations.telegram_worker`.

- [ ] **Шаг 1: Тесты приёма команд.** `/start <код>` с действующим хешем привязывает `chat_id`, ставит `consent_at=now()`, очищает хеш; повторный `/start` тем же чатом идемпотентен; `/start` с чужим или просроченным кодом не меняет контакты; чат, привязанный к другому пользователю, не перезаписывается; `/stop` удаляет контакт и переводит `pending` доставки в `skipped`; текст без команды и неизвестная команда ничего не меняют.
- [ ] **Шаг 2: Тесты доставки.** `deliver_one` отправляет `sendMessage` с `chat_id` и текстом из метки события, названия бизнеса, услуги и времени по Алматы; успешный ответ ставит `accepted` и `provider_id=message_id`; `429` с `retry_after` возвращает `pending` и ставит `due_at` по `retry_after`, после 5 попыток — `failed`; `403` и `400` ставят `failed`; сетевая ошибка — `uncertain`; отмена записи или смена статуса до отправки — `skipped`; неактивный пользователь — `skipped`; повторный запуск не отправляет уже принятую доставку.
- [ ] **Шаг 3: Запустить тесты и увидеть ошибку.**
- [ ] **Шаг 4: Реализовать worker.** `poll_once` вызывает `getUpdates` с `offset` из `telegram_bot_state`, таймаутом 25 с и `allowed_updates=["message"]`; после обработки сохраняет `update_id + 1`. Транспорт передаётся параметром `client: httpx.Client` с базовым адресом `settings.telegram_api_base`, чтобы тесты подменяли его без сети. `main` завершается с сообщением `Telegram configuration is incomplete`, если `not settings.telegram_enabled`. В цикле: один `poll_once`, затем доставки, при отсутствии работы сон 1 с. Текст сообщения: `<метка>. <бизнес> — <услуга>. Дата и время по Алматы — <ДД.ММ.ГГГГ ЧЧ:ММ>. Управлять записью можно в личном кабинете KezekAI. Для отключения отправьте /stop.`
- [ ] **Шаг 5: Compose и k3s.** В `compose.yaml` добавить сервис `telegram-worker` с профилем `telegram`, тем же окружением и зависимостью от `api`. В `k8s/base/app.yaml` добавить Deployment `telegram-worker` с 0 реплик по образцу `whatsapp-worker`; в `k8s/base/network.yaml` разрешить `telegram-worker` исходящий доступ в интернет как у `api`. Обновить `k8s/README.md`.
- [ ] **Шаг 6: Проверка.** Тесты проходят; `bash -n scripts/sync-integrations.sh`; `docker compose -f compose.yaml config --quiet`. Коммит `feat(telegram): add bot worker and delivery` с `Refs #70`.

## Задача 6: Интерфейс подписки

**Файлы:**
- Create: `frontend/src/features/NotificationSettings.tsx`
- Modify: `frontend/src/Workspace.tsx`
- Delete: `frontend/src/features/WhatsAppSettings.tsx`

**Интерфейсы:**
- Consumes: `/notifications/telegram`, `/notifications/telegram/link`, `/notifications/telegram/unsubscribe`, существующие `/notifications/whatsapp*`.

- [ ] **Шаг 1: Компонент.** `<NotificationSettings />` запрашивает Telegram и WhatsApp через существующий `useApi`. Показывает блок «Уведомления Telegram»: если `available=false` — «Telegram ещё не подключён»; если `subscribed=false` — кнопку «Подключить Telegram», которая открывает полученный `url` в новой вкладке; если `subscribed=true` — «Telegram подключён» и кнопку «Отключить». Блок WhatsApp показывать только при `available=true`, с прежними текстами. Сохраняет поведение прежнего баннера: не показывается на `/` и `/catalog`.
- [ ] **Шаг 2: Встроить в `Workspace.tsx`** вместо `WhatsAppSettings` и удалить старый файл.
- [ ] **Шаг 3: Проверка.** `npm --prefix frontend run typecheck` и `npm --prefix frontend run build` проходят. В локальном браузере: в кабинете виден блок Telegram, кнопка открывает `t.me`-ссылку, после `/start` обновление страницы показывает «Telegram подключён», отключение возвращает кнопку подключения. Коммит `feat(telegram): add notification settings UI` с `Refs #70`.

## Задача 7: Живая проверка и выкладка

**Файлы:**
- Modify: `docs/deployment/integrations.md`, `PROGRESS.md`, `CHANGELOG.md`

**Шаги:**
- [ ] Получить `TELEGRAM_BOT_TOKEN` и `TELEGRAM_BOT_USERNAME` от @BotFather, записать в GitHub Environment secrets `prod` и `dev` и в Secret `integrations` через workflow `Integrations secret`. Значения не коммитить.
- [ ] Локально: поднять `telegram-worker`, подключить тестовый чат через кабинет, создать тестовую запись, получить сообщение о заявке и подтверждении, проверить `/stop` и отключение в кабинете.
- [ ] Выложить в dev, повторить сценарий с ботом и реальным чатом. Записать в `PROGRESS.md` и `CHANGELOG.md`: дату, что проверено, номер workflow, результат. Не писать «live» без фактической доставки.
- [ ] Открыть PR с `Closes #70`, после проверки слить и выложить на production.
