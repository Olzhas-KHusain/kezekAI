# Project Progress

## 17 декабря 2026 — [#130](https://github.com/Olzhas-KHusain/kezekAI/issues/130), [#143](https://github.com/Olzhas-KHusain/kezekAI/issues/143)

После [PR #134](https://github.com/Olzhas-KHusain/kezekAI/pull/134) подтверждено 9/11. На 6558196 применён code-review для сверки требований и ограничений доступа, verification-before-completion для повторного запуска профильных тестов (34 passed) и [независимого SELECT](docs/product/analytics-verification.md#повторная-сверка-6558196) по TEST/SYNTHETIC (2 → 1 → 1 → 1). Для AC8–9 нет подтверждённого read-only подключения к production. Запросы к production не выполнялись.

## 17 декабря 2026 — профили клиентов ([Issue #135](https://github.com/Olzhas-KHusain/kezekAI/issues/135))

Добавлены профили пользователей, как у бизнесов: фото (JPEG/PNG/WebP до 2 МБ), имя, описание, город, телефон, ссылки на Instagram, Telegram, WhatsApp и сайт, а также переключатель видимости профиля. Миграция `020_client_profiles`: новые поля `users` и таблица `client_photos`.

API: `GET/PUT /profile/me`, `POST/GET/DELETE /profile/me/photo`, публичные `GET /public/clients/{user_id}` и `/public/clients/{user_id}/photo` (скрытый профиль отдаёт 404, email не публикуется). В кабинете появился блок «Профиль пользователя» с редактированием и загрузкой фото, публичная страница `/client/{id}`, ссылки на профиль из чата и истории клиентов.

Проверки: backend pytest — `test_client_profiles.py`, `test_history.py`, `test_chat.py`, `test_contract.py`, `test_migrations.py` (12 passed, 2 warnings); `npm --prefix frontend run typegen`, `typecheck`, `build` — успешно; `git diff --check`.

## 17 декабря 2026 — история записей и клиентов ([Issue #133](https://github.com/Olzhas-KHusain/kezekAI/issues/133))

Для клиента добавлен `GET /history/bookings` — прошедшие и завершённые/отменённые записи с названием бизнеса, услугой, ценой, датой и статусом оплаты. На странице «Мои записи» активные записи отделены от раздела «История».

Для бизнеса добавлены `GET /admin/clients` (агрегированная история клиентов: визиты, выполненные, отменённые, сумма, последний и следующий визит) и `GET /admin/clients/{customer_id}/bookings` (все записи клиента в этом бизнесе). В кабинете владельца появилась вкладка «Клиенты» с раскрываемой историей и ссылкой «Написать» в чат.

Проверки: backend pytest — `test_history.py`, `test_contract.py`, `test_migrations.py` (7 passed, 2 warnings); `npm --prefix frontend run typegen`, `typecheck`, `build` — успешно; `git diff --check`.

## 17 декабря 2026 — чат между пользователями ([Issue #131](https://github.com/Olzhas-KHusain/kezekAI/issues/131))

Добавлен личный чат между любыми активными пользователями KezekAI: поиск пользователя по имени или почте, список диалогов, непрочитанные сообщения и отметка о прочтении. Новый диалог создаётся в `chat_conversations`, сообщения хранятся в `chat_messages` (миграция `019_chat`). API: `/chat/users`, `/chat/conversations`, `/chat/conversations/{id}/messages`. В интерфейсе появился раздел `/chat` в шапке для всех ролей.

При новом сообщении получателю ставится уведомление в `chat_notifications`, если у него подключён Telegram. `telegram_worker` отправляет только «Новое сообщение от {name} в KezekAI…» без текста сообщения, на языке уведомлений пользователя; отписка `/stop` пропускает ожидающие уведомления чата. Тексты на ru/kk/en.

Проверки: backend pytest — `test_chat.py`, `test_contract.py`, `test_migrations.py`, `test_telegram.py` (20 passed, 2 warnings); `npm --prefix frontend run typegen`, `typecheck`, `build` — успешно; `git diff --check`.

## 17 декабря 2026 — Product Analytics и проверка [#130](https://github.com/Olzhas-KHusain/kezekAI/issues/130)

Реализованы page_view, booking_started и user_active, подписанная cookie посетителя, привязка регистраций и записей после commit, отметки создания и первой публикации без подстановки дат для старых строк. В [отчёте](backend/app/product_analytics.py) три последовательные воронки, acquisition, activation, engagement, точные D1/D7/D14/D30 и отдельное окно D7–14. У Pricing сохранён протокол #102. [Проверка, команды и ограничения](docs/product/analytics-verification.md) · [Метрики](docs/product/analytics.md) · [События](docs/product/analytics-events.md).

На отдельном PostgreSQL 16.15 из backend `python -m pytest -q --tb=short --show-capture=no` — 140 passed, два предупреждения зависимостей. Профильный набор — 34 passed, включая 21 тест аналитики. `alembic heads` показал 019_product_analytics. Проверены чистая и заполненная схемы. Из frontend `npm run e2e` на локальном TEST/SYNTHETIC — 28 passed. Из корня прошли `npm --prefix frontend run typegen`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`. В отдельной фикстуре CLI и контрольный SQL совпали по числу записей, завершений и отмен (6, 4, 2). Production UNVERIFIED, коммерческий HOLD сохраняется.

TDD применён к API и расчётам, systematic-debugging — к общему rate limit, портам E2E и порядку записей с совпадающим временем. webapp-testing проверил браузерные пути, booking-rules, status-flow и role-access — границы бронирования и tenant. Внутренняя самопроверка code-review выявила риск повторного зачёта активности, незрелых окон и неизвестного происхождения пилотов. verification-before-completion использован при повторном полном прогоне. Независимого ревью разработчиком не было.

## 17 декабря 2026 — внутренний отчёт [#130](https://github.com/Olzhas-KHusain/kezekAI/issues/130)

По [словарю метрик](docs/product/analytics.md) и [каталогу событий](docs/product/analytics-events.md) добавлен [CLI](backend/app/product_analytics.py). Из backend с отдельным DATABASE_URL для чтения выполнить `python -m app.product_analytics --from 2026-12-02 --to 2026-12-17 --format json`. По умолчанию вывод текстовый. Правая граница исключена, время Алматы. Pricing использует существующий report() для полной пересекающейся кампании. Без подтверждения происхождения выборка UNKNOWN, внешние показатели N/A.

На изолированном PostgreSQL 16 из backend выполнено `python -m pytest -q --tb=short tests/test_product_analytics.py tests/test_pricing.py tests/test_workflow.py tests/test_payments.py` — 45 passed, два предупреждения зависимостей. [Контрольный пример](backend/tests/test_product_analytics.py) через `python -m pytest -q -s tests/test_product_analytics.py -k pricing_and_output` — только TEST/SYNTHETIC. Из шести записей пять подтверждались, четыре завершены, две отменены. D30 ещё не наблюдался. Production не проверялся. Новые события не добавлялись.

Применены tdd для проверки формул до реализации, status-flow и booking-rules для разделения booking и job и учёта истории, role-access для разделения клиентов по бизнесам, verification-before-completion для проверки CLI и повторного прогона тестов.

## 16 декабря 2026 — статус проекта и решения владельца ([Issue #125](https://github.com/Olzhas-KHusain/kezekAI/issues/125))

Владелец подтвердил получение тестового письма Resend на `240103101@sdu.edu.kz` (ранее Resend принял письмо с HTTP 200 и id `01a27fcd-dd8b-7bf3-8f2c-145c2c91a7fd`). Решения владельца на 16.12.2026: WhatsApp к дедлайну 17.12.2026 не реализуем; статус системы оплаты — 50/50, живой провайдер не проверен. Обновлены `docs/deployment/integrations.md` и `docs/OPEN_QUESTIONS.md`; шапка ниже актуализирована.

## 16 декабря 2026 — кнопка тарифов и проверка готовности [Issue #102](https://github.com/Olzhas-KHusain/kezekAI/issues/102)

На экране входа под созданием бизнеса добавлена полноразмерная кнопка на трёх языках. Ответ inactive при отправке теперь блокирует все шесть действий. [Проверка SMTP](docs/deployment/pricing.md) использует общий с доставкой TLS-вход без отправки письма. Тарифы и правила подсчёта не менялись. При проверке имён в GitHub Environment prod ключей PRICING_* не было. Рабочий кластер, доставка и доступ к production-аналитике не проверены. Эксперимент не запускали, HOLD.

Применены tdd (сначала воспроизведены отсутствие кнопки и шесть активных действий после закрытия), frontend-design (контурная кнопка со значком в стиле сайта), webapp-testing (проверены переходы в Chromium, осмотрены снимки) и verification-before-completion. В локальной PostgreSQL `python -m pytest -q --tb=short tests/test_pricing.py tests/test_migrations.py tests/test_contract.py` — 13 passed, два предупреждения зависимостей. Подмена транспорта SMTP проверила вход, повтор после таймаута, подтверждение и отсутствие двойного учёта для демо и пилота. Это тестовые данные из отдельной схемы. При отсутствии хоста `python -m app.pricing --check-smtp` завершился с ожидаемым кодом 1. `alembic heads` — 018_merge_pricing. Прошли `bash scripts/test-pricing-config.sh`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `npm run e2e -- pricing --max-failures=1` из frontend на preview с подставным API — 15 passed, включая ru/kk/en, обе темы, 390 и 1440 px. `git diff --check` прошёл.

## 16 декабря 2026 — навигация и подготовка SMTP ([Issue #102](https://github.com/Olzhas-KHusain/kezekAI/issues/102))

Локальная ветка `102-pricing-smoke-test-followup` от `6e02e00`. Общая ссылка на /pricing для всех ролей и ссылка над формой входа используют существующий перевод `pricing.title`. В [инструкции](docs/deployment/pricing.md) описаны Secret только для API, раздельные режимы prepare и schedule и доступ к агрегатам. Тарифы, API и модель данных не менялись. Эксперимент не запущен, статус HOLD.

Применены tdd (сначала тест не нашёл ссылку у администратора, затем прошёл), frontend-design (перенос пунктов шапки без сокращения текста на мобильном), webapp-testing (Chromium с перехватом API) и verification-before-completion. `npm --prefix frontend run typecheck` и `npm --prefix frontend run build` прошли. [Тест навигации](frontend/e2e/pricing-navigation.spec.ts) на локальном Vite preview через `npm run e2e -- pricing-navigation --max-failures=1` из frontend прошёл 12 раз, 60 переходов для трёх ролей, гостя каталога и экрана входа на ru/kk/en, 390 и 1440 px, в обеих темах. Просмотрены снимки шапки. Ответ Pricing был локальным inactive.

`bash scripts/test-pricing-config.sh` проверяет подготовку без даты, неверные параметры, изолированный выбор Secret и прежний режим с подставным kubectl. Прошли `bash -n scripts/sync-integrations.sh`, разбор YAML через PyYAML, проверка единственного потребителя pricing в манифесте, bash -n для блока run и `git diff --check`. GitHub Actions, кластер, SMTP и production-БД не использовались. Серверные тесты с созданием заявок и событий не запускались.
## 16 декабря 2026 — ранний перенос: email-напоминание пересчитывается ([Issue #120](https://github.com/Olzhas-KHusain/kezekAI/issues/120))

`early_slots._update_reminders` теперь обновляет `due_at` и пропускает прошедшие напоминания также в `email_deliveries` по `EMAIL_REMINDER_MINUTES`, наравне с Telegram и WhatsApp. Добавлен тест `test_email_reminder_moves_with_early_slot`: после подтверждения запись-напоминание встаёт на новое время минус интервал, затем после принятия раннего предложения переезжает на более раннее время.

Проверки: backend pytest — `test_email.py` и `test_early_slot.py`; `git diff --check`.

## 16 декабря 2026 — Resend: живая отправка проверена ([Issue #116](https://github.com/Olzhas-KHusain/kezekAI/issues/116))

Домен `kezekai.kz` подтверждён в Resend; DNS-записи проверены: DKIM `resend._domainkey.kezekai.kz`, CNAME `rsend`/`send`, TXT `_dmarc`. Тестовое письмо на `240103101@sdu.edu.kz` отправлено через workflow `Resend test` (ручной запуск, Environment `prod`): Resend ответил HTTP 200, id `01a27fcd-dd8b-7bf3-8f2c-145c2c91a7fd`. Первая попытка из GitHub Actions получила HTTP 403 error code 1010 от Cloudflare из-за User-Agent Python-urllib; workflow переведён на curl, worker отправляет `User-Agent: KezekAI-email/1.0`. Доставку в ящик получателя нужно подтвердить вручную.

Проверки: DNS через Google DoH; workflow `Resend test` (success); PR #117, #118 смержены; `git diff --check`. Секреты и `email-worker` на dev синхронизированы 16.12.2026 (workflow `Integrations secret`, success).

## 16 декабря 2026 — локальная проверка [PR #108](https://github.com/Olzhas-KHusain/kezekAI/pull/108) по [Issue #102](https://github.com/Olzhas-KHusain/kezekAI/issues/102)

`systematic-debugging` помог выявить конфликт импортов и две вершины Alembic после включения main e184f37. Сохранены pricing и early_slot. Обе истории объединяет 018_merge_pricing без изменения таблиц.

По `verification-before-completion` проверены переходы от 016_pricing и 017_email_notifications до единственной вершины, 66 уникальных пар метода и пути FastAPI, `python -m pytest -q --tb=short` (116 passed, 2 предупреждения), typegen, typecheck и build. В Chromium 1255 `npm run e2e -- pricing` с подставным API прошли оба сценария. Реальная отправка писем не проверялась.

## 16 декабря 2026 — публичный Smoke Test ([Issue #102](https://github.com/Olzhas-KHusain/kezekAI/issues/102))

В рабочей ветке добавлены /pricing, заявки на демо и пилот, одноразовое подтверждение через настраиваемый SMTP, миграция 016_pricing и закрытый агрегированный отчёт. [Протокол и запуск](docs/product/pricing-sales-experiments.md#реализация-102-и-воспроизведение). Публичного запуска, проверки реальной почты и результатов спроса нет. Коммерческая валидация остаётся HOLD.

Применены tdd (сначала падающие сценарии API и мобильного экрана), frontend-design (сравнение цен, существующая тема и три языка), role-access (изоляция от кабинетов, агрегаты через CLI), verification-before-completion (повторные проверки). В отдельной PostgreSQL 16 выполнен `python -m pytest -q --tb=short` — 109 passed, два предупреждения зависимостей. `alembic heads` — единственная 016_pricing. `npm --prefix frontend run typegen`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build` прошли. `npm run e2e -- pricing` из frontend на локальном Vite с Chromium и подставным API — 2 passed. Проверка квалификации использует подставную отправку письма и тестовые данные.

- **Last updated:** 2026-12-17 (Asia/Almaty)
- **Active issue:** нет (Issues #131, #133, #135 закрыты)
- **Working branch:** `main`
- **Deadline:** 2026-12-17 23:59 Asia/Almaty (UTC+5)

## 16 декабря 2026 — аудит проекта ([Issue #113](https://github.com/Olzhas-KHusain/kezekAI/issues/113))

Проверены репозиторий, документация, GitHub и публичный сайт. Исправлены несостыковки: README, `SPEC.md`, `PLAN.md` и `docs/deployment/integrations.md` описывали старое состояние (нет оплаты, Telegram, каталога, компании, смены пароля, раннего переноса, Resend и dev-окружения); `CHANGELOG.md` дополнен выпуском 2.2.0. В `early_slots.state` список предложений теперь фильтруется по будущему времени записи. Секретов в репозитории не найдено; на `kezekai.kz` проверены `/`, `/catalog`, `/reset`, `/setup`, страницы 404 и публичный каталог — ошибок страниц нет. Открытые PR (#110, #108, #85, #66, #46) имеют успешные проверки, но не слиты.

Проверки: backend pytest — test_early_slot.py, test_contract.py, test_migrations.py, test_email.py; `git diff --check`.

## 16 декабря 2026 — Resend: письма о записи ([Issue #111](https://github.com/Olzhas-KHusain/kezekAI/issues/111))

Добавлен третий внешний API — Resend. На почту аккаунта отправляются письма о новой заявке, подтверждении, отмене, смене исполнителя, завершении, переносе, раннем предложении и напоминании о записи. Ключ `RESEND_API_KEY`, отправитель `RESEND_FROM` и интервал `EMAIL_REMINDER_MINUTES` задаются только через окружение или Secret `integrations`; пустой ключ выключает канал.

Бэкенд: миграция `017_email_notifications` (таблица `email_deliveries`), `backend/app/integrations/email_messages.py` (темы и тексты на ru/kk/en с новым временем для `early_offer`), `backend/app/integrations/email_worker.py` (отправка через `POST https://api.resend.com/emails` с `Authorization: Bearer`, повторы по `429`, статусы `accepted`/`failed`/`uncertain`/`skipped`). `notices.record_change` ставит письма в очередь в той же транзакции, что и запись. `GET /admin/integrations` отдаёт статус `email`; обновлены `openapi.yaml` и типы фронтенда. Worker добавлен в Compose (профиль `email`), k3s (`email-worker`: 0 реплик в базе, 1 в prod), `network.yaml`, workflow `Integrations secret` (`RESEND_API_KEY`, `RESEND_FROM`, флаг `start_email_worker`) и `scripts/sync-integrations.sh`. План: `docs/plans/resend-email.md`.

Проверки: backend pytest в PostgreSQL — 110 passed (2 warnings), включая `test_email.py` (конфиг, очередь, отправка через мок Resend, язык en, раннее предложение с новым временем, `429`/`403`), `test_contract.py`, `test_migrations.py`; `npm --prefix frontend run typegen`, `typecheck`, `build` — успешно; `bash -n scripts/sync-integrations.sh` — успешно; `docker compose config --quiet` — успешно; `git diff --check` — успешно. Живая отправка письма через Resend не проверялась: нужны реальный `RESEND_API_KEY` и подтверждённый домен отправителя.

Скиллы: `writing-plans` — план в `docs/plans/resend-email.md`; `tdd` — тесты `test_email.py`; `verification-before-completion` — проверки до отчёта.

## 16 декабря 2026 — ранний перенос записи ([Issue #107](https://github.com/Olzhas-KHusain/kezekAI/issues/107))

Клиент с активной будущей записью может включить ожидание более раннего времени в «Моих записях». Когда другой клиент отменяет запись к тому же сотруднику на ту же услугу, ожидающий клиент получает предложение на конкретное доступное время раньше своей записи (живёт 30 минут) в «Моих записях» и в Telegram. Кнопка «Перенести» переносит запись атомарно с повторной проверкой слота, освобождает старое время и переносит напоминания; «Отклонить» оставляет ожидание активным.

Бэкенд: миграция `016_early_slot_offers` (таблицы `early_slot_watches` и `early_slot_offers`), модуль `backend/app/early_slots.py`, роутер `backend/app/api/early_slot.py`. Новые маршруты: `GET /early-slot`, `PUT`/`DELETE /bookings/{booking_id}/early-slot`, `POST /early-slot/offers/{offer_id}/accept` и `/decline`. Предложения создаются в `workflow.cancel` после отмены записи; новый слот ищется через `available_starts` с исключением самой брони. В уведомлениях Telegram добавлены виды `early_offer` (с новым временем) и `moved`; для `early_offer` воркер проверяет, что предложение ещё активно. Обновлены `openapi.yaml` и типы фронтенда (`npm --prefix frontend run typegen`).

На сайте: в карточке активной записи появились кнопки «Хочу раньше» / «Жду более раннее время» и карточка предложения с временем и кнопками «Перенести» / «Отклонить». Переводы ru/kk/en (`customer.wantEarlier`, `customer.wantingEarlier`, `customer.earlierOffer`, `customer.moveHere`, `customer.declineEarlier`). План: `docs/plans/early-slot-offer.md`.

Проверки: backend pytest в PostgreSQL — 106 passed (2 warnings), включая `test_early_slot.py` (ожидание, чужая запись, предложение после отмены, отклонение, принятие, повторное принятие, освобождение старого слота, истечение, Telegram-текст с новым временем), `test_contract.py`, `test_migrations.py`, `test_telegram.py`; `npm --prefix frontend run typegen`, `typecheck`, `build` — успешно; `git diff --check` — успешно. Playwright с подставным API на собранной сборке проверил карточку предложения, перенос (POST accept), включение и выключение ожидания (PUT/DELETE); снимок экрана осмотрен. Живой Telegram и прод не проверялись.

Скиллы: `writing-plans` — план в `docs/plans/early-slot-offer.md`; `booking-rules`, `role-access`, `status-flow` — проверка слотов, доступа и неизменности статусов; `verification-before-completion` — проверки до отчёта.

## 16 декабря 2026 — показывать пароль по кнопке ([Issue #104](https://github.com/Olzhas-KHusain/kezekAI/issues/104))

В поле пароля справа появилась кнопка с иконкой глаза: нажатие показывает вводимые символы, повторное нажатие снова скрывает их. Добавлен общий компонент `PasswordInput` в `frontend/src/components/Common.tsx`; он заменяет поле пароля на входе и регистрации, на странице `/reset`, в смене пароля в кабинете, в форме временного пароля сотрудника и в секрете Freedom Pay. Стили кнопки в `frontend/src/styles.css`, подписи «Показать пароль» / «Скрыть пароль» переведены на ru/kk/en (`auth.showPassword`, `auth.hidePassword`).

Проверки: `npm --prefix frontend run typecheck`, `build`, `git diff --check` — успешно. Playwright на собранной сборке (`vite preview`) проверил переключение `password` → `text` → `password`, подпись и `aria-pressed` кнопки; снимки экрана на 1280 и 390 px осмотрены.

## 16 декабря 2026 — сброс пароля через Telegram ([Issue #93](https://github.com/Olzhas-KHusain/kezekAI/issues/93))

По решению владельца телефона в задаче нет: регистрация и вход остаются только по почте. Добавлен сброс пароля через уже подключённого Telegram-бота `@kezekAI_bot`. Миграция `015_password_reset` создаёт таблицу `password_resets`; код из 6 цифр хранится только как SHA-256 хеш, живёт 10 минут, одноразовый, до 5 попыток ввода и до 3 запросов за 15 минут. Новый код отменяет предыдущий. `POST /auth/password/reset` всегда отвечает `202`, чтобы не раскрывать наличие аккаунта; сообщение уходит только при привязанном Telegram, текст — на языке пользователя из `users.telegram_language` (ru/kk/en). Добавлены `POST /auth/password/reset/confirm`, `POST /auth/password/change` и тестовый `POST /auth/password/reset/test-code` (только при `APP_ENV=test`). Обновлены `openapi.yaml`, типы фронтенда и переводы.

На сайте: ссылка «Забыли пароль?» на входе, страница `/reset` (почта, затем код и новый пароль), блок «Пароль и безопасность» в кабинете с подсказкой привязать Telegram, если он не подключён. Ограничение: восстановление доступно только аккаунтам с привязанным Telegram; почта кодом не подтверждается.

Проверки: backend pytest в PostgreSQL — 103 passed (2 warnings), включая `test_password_reset.py`, `test_contract.py`, `test_migrations.py`; `npm --prefix frontend run typegen`, `typecheck`, `build`, `git diff --check` — успешно; Playwright e2e на изолированном стенде (`APP_ENV=test`) — 12 passed, включая новый `auth.spec.ts` (сброс пароля по коду и смена пароля в кабинете). Живой Telegram-бот и прод не проверялись.

Скиллы: `implement`, `tdd`, `verification-before-completion` применены при разработке и проверках.

## 16 декабря 2026 — интервью Mom Test ([Issue #127](https://github.com/Olzhas-KHusain/kezekAI/issues/127))

- [Сценарий](docs/product/cusdev-script.md) подготовлен до интервью. После начала разработки проведены две реальные переписки в WhatsApp с представителями клининга и барбершопа. Подготовлены [обезличенный журнал](docs/product/cusdev-log.md) и [анализ с рекомендациями](docs/product/cusdev-synthesis.md).
- [Recruitment — extensive outreach attempted](docs/product/cusdev-log.md#recruitment-efforts). По оценке Product & Growth Lead, он написал примерно 45–50 представителям бизнеса. Распределение ответов неизвестно. Все 5 лично посещённых бизнесов отказались от интервью. До дедлайна набрать 15 участников не удалось.
- Требование курса выполнено частично, **2/15**. Рыночная валидация — **HOLD**. Готовность платить за KezekAI не проверена. Обязательств по демо или пилоту не запрашивали и не получили.
- 17.12.2026 после [PR #128](https://github.com/Olzhas-KHusain/kezekAI/pull/128) уточнили [рекомендации к спецификации](docs/product/cusdev-synthesis.md#возможности-kezekai-и-предложения-к-спецификации) и хронологию интервью в [README](README.md). Учли гарантии раннего переноса (#107) и статус Freedom Pay. Приоритет исследования — перенос на согласованное время, включая более позднее, и уведомление исполнителя. Расширение V1 не утверждено.
- С помощью `research` сопоставили рекомендации с кодом и спецификацией. По `verification-before-completion` сверили материалы с критериями #127, проверили ссылки и diff.
- До добавления в индекс `git status -sb` показал три изменённых файла и новый `cusdev-synthesis.md` в ветке `127-mom-test-cusdev`. Команды `git diff --check` и `git diff --merge-base HEAD --check` завершились с кодом 0 для отслеживаемых файлов. Отдельная проверка через `python3 -` подтвердила наличие целей локальных ссылок в `cusdev-*.md`, 6 цитат R01 и 4 цитат R02 в журнале, отсутствие пробелов в конце строк и наличие завершающего перевода строки в новом отчёте.

- После дополнения о привлечении респондентов `git diff --check` завершился с кодом 0. Команда `git diff --name-only` показала только `PROGRESS.md`, `docs/product/cusdev-log.md` и `docs/product/cusdev-synthesis.md`. Сравнение через `python3 -` с версиями из `HEAD` подтвердило, что в журнале и анализе сохранены все прежние строки в исходном порядке, а в журнале по-прежнему две записи интервью.

## 16 декабря 2026 — язык сообщений Telegram-бота и уведомлений ([Issue #100](https://github.com/Olzhas-KHusain/kezekAI/issues/100))

Пользователь теперь может выбрать язык сообщений Telegram-бота и уведомлений о записях: русский, казахский или английский. Выбор хранится в `users.telegram_language` (по умолчанию `ru`), миграция `014_telegram_language`. В `openapi.yaml` добавлены поле `language` в `GET /notifications/telegram`, новый `POST /notifications/telegram/language` и необязательное поле `language` у `POST /notifications/telegram/link`; типы фронтенда перегенерированы.

В боте команды `/language` и `/lang` показывают текущий язык и меняют его на `ru`, `kk` или `en` (`kz` считается алиасом `kk`). Для несвязанного чата бот отвечает подсказкой на языке клиента Telegram. Все ответы бота и тексты уведомлений вынесены в `backend/app/integrations/telegram_messages.py` на трёх языках; воркер берёт язык получателя из `users.telegram_language`. В настройках уведомлений Telegram на сайте добавлен выбор языка, выбор сохраняется через API и передаётся при подключении. Новые строки интерфейса переведены на ru/kk/en.

Проверки: backend pytest в PostgreSQL — 88 passed (2 warnings), включая `test_telegram.py` (выбор языка, команды бота, уведомления на kk/en), `test_contract.py` и `test_migrations.py`; `npm --prefix frontend run typegen`, `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check` — успешно. Живой бот Telegram и живой API не проверялись.

## 16 декабря 2026 — ретроспективный формальный gstack CEO Review ([Issue #10](https://github.com/Olzhas-KHusain/kezekAI/issues/10))

- Выполнен ретроспективный формальный `plan-ceo-review` через Codex CLI с использованием gstack v1.110.3.0 в режиме HOLD SCOPE.
- Проверенная ревизия проекта: `9309667`.
- Пройдены все 11 формальных секций CEO Review. Reality Check — 15/15, Final Exit Gate — 5/5.
- Итоговый статус сессии: `DONE_WITH_CONCERNS`. Статус обзора: `ISSUES OPEN`.
- Сохранены [полный отчёт и артефакты выполнения](docs/product/gstack-retrospective/ceo-review/README.md), включая Review Log, Decision Log, Learnings Log и Execution Timeline.
- Обновлены [Idea Validation](docs/product/idea-validation.md) и [история запусков gstack](docs/product/gstack-run.md). Исторические отчёты сохранены.
- Ограничения: Outside Voice недоступен из-за отсутствия Claude Code; Brain Cache завершился с `refreshed=0 failed=7`. Критический пробел E13 и пять продуктовых предпосылок H1–H5 остаются открытыми.
- Ретроспективный запуск устраняет пробел отсутствующих формальных секций CEO Review, но не подтверждает выполнение обзора до начала разработки.
- Изменения относятся только к документации и доказательствам выполнения обзора. Backend, frontend и инфраструктура не изменялись.
- Рыночная валидация, интервью и подтверждение willingness to pay остаются открытыми. Issue #10 не закрывается до выполнения оставшихся критериев.


## 16 декабря 2026 — перевод категорий услуг ([Issue #97](https://github.com/Olzhas-KHusain/kezekAI/issues/97))

Названия категорий услуг теперь переводятся вместе с языком интерфейса. Добавлен `frontend/src/categories.ts`: переводы на ru/kk/en для десяти категорий из `backend/app/discovery.py` (`CATEGORY_NAMES`) и функция `categoryName`. В каталоге и в форме владельца «Город и категории в общем каталоге» список категорий показывается на выбранном языке; если ID категории неизвестен, остаётся название с сервера. Значения, которые отправляются в API (`beauty`, `health` и другие), не изменились. Бэкенд и API не менялись.

Скилл `verification-before-completion` применён для проверок до отчёта. Проверки: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check` — успешно. Playwright с подставным API на собранной сборке проверил список категорий в каталоге на ru/kk/en: все 10 названий переводятся, на русском остались прежними. Живой API и форма владельца в браузере не проверялись (форма использует ту же функцию `categoryName`).

## 16 декабря 2026 — перевод городов и областей ([Issue #95](https://github.com/Olzhas-KHusain/kezekAI/issues/95))

Названия городов и областей теперь переводятся вместе с языком интерфейса. Добавлен `frontend/src/geo.ts`: словари казахских и английских названий для всех 90 городов и 18 регионов справочника `kz_cities.csv` (города сопоставлены по `id`), функции `cityName`, `regionName` и `cityMatches`. В каталоге переведены список городов, выбранный город, подсказка геолокации и город в карточке услуги; то же в форме владельца «Город и категории в общем каталоге». Поиск города ищет по русскому, казахскому и английскому названию, а также по области на всех трёх языках. На русском названия не изменились. Бэкенд и API не менялись.

Скилл `verification-before-completion` применён для проверок до отчёта. Проверки: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check` — успешно; скрипт сверил, что в `geo.ts` есть все 90 ID городов и все 18 регионов из `cities.json`. Playwright с подставным API на собранной сборке проверил каталог на ru/kk/en: список городов с областями, город в карточке и поиск по «Almaty» и «Өскемен» находят нужный город на каждом языке; снимок на казахском осмотрен. Живой API не проверялся.

## 16 декабря 2026 — профиль компании для клиентов ([Issue #92](https://github.com/Olzhas-KHusain/kezekAI/issues/92))

Компания получила публичную страницу `/company/{slug}` без входа: фото профиля, название, описание, адрес (или «Выезд к вам»), телефон, ссылки на Instagram, Telegram, WhatsApp и сайт, часы работы и список услуг с ценой и кнопкой «Записаться». Ссылки на профиль добавлены в карточку каталога и на страницу записи. Владелец заполняет описание, телефон и ссылки в кабинете на вкладке «Бизнес», загружает фото (JPEG, PNG или WebP до 2 МБ) и может его удалить.

Бэкенд: в `businesses` добавлены `description`, `phone`, `instagram`, `telegram`, `whatsapp`, `website`; фото хранится в таблице `business_photos` (bytea, тип и время обновления), миграция `013_company_profile`. Публичный `GET /public/businesses/{slug}` отдаёт новые поля и часы работы; фото отдаётся по `GET /public/businesses/{slug}/photo` (и `/admin/business/photo` для предпросмотра владельца), загрузка — `POST /admin/business/photo` в base64, удаление — `DELETE /admin/business/photo`. Ссылки проверяются на `http(s)://`, телефон — по шаблону, файл — по сигнатуре и размеру; повторная загрузка заменяет фото. Обновлены `openapi.yaml` и типы фронтенда, в CORS добавлен `DELETE`, а middleware не затирает `Cache-Control` фото. Переводы новых строк — ru/kk/en.

Скиллы: `tdd` — сначала тесты API в `backend/tests/test_company_profile.py`, затем реализация; `frontend-design` — вёрстка страницы компании в фирменных цветах и в тёмной теме; `verification-before-completion` — проверки до отчёта. Проверки: `docker compose -p kezekai-cp run --rm --no-deps -T api sh -c 'TEST_DATABASE_URL="${DATABASE_URL}_test" python -m pytest -q'` — 85 passed (2 warnings); `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check` — успешно. Playwright с подставным API на собранном `dist` проверил страницу компании и форму владельца в светлой и тёмной теме на 1280 и 390 px, загрузку фото и сообщение «Фото сохранено»; снимки осмотрены. На живом API и в реальном кабинете не проверялось.

## 16 декабря 2026 — Telegram-воркер включён в prod ([Issue #89](https://github.com/Olzhas-KHusain/kezekAI/issues/89))

Воркер уведомлений Telegram в prod был выключен: `replicas: 0` в `k8s/base/app.yaml`, поэтому процесса, который читает бота и отправляет сообщения, на проде не было. В dev воркер работал только благодаря ручному `kubectl scale`; манифест продолжал говорить `0`, а деплой после #63 применяет рендеренный overlay — следующий деплой тихо вернул бы dev в ноль. При этом `telegram_enabled` включён в обоих окружениях, то есть `notices.py` уже ставит доставки в очередь: на проде они копились бы в `pending` без отправки.

Изменено: overlay `k8s/prod` поднимает `telegram-worker` до одной реплики, overlay `k8s/dev` опускает его до нуля явно, с комментарием. Причина: токен бота один на оба окружения, а Telegram разрешает только один `getUpdates` на токен — второй поллер получает `409 Conflict` и обновления случайно распределяются между окружениями. Воркер теперь печатает `409 Conflict` в лог вместо тихого `return 0`, чтобы такая ошибка была видна. `k8s/README.md` больше не предлагает ручной `scale` для Telegram.

Скилл `verification-before-completion` применён для проверок до отчёта. Проверки: `kubectl kustomize k8s/prod` даёт `telegram-worker` с `replicas: 1`, `kubectl kustomize k8s/dev` — с `replicas: 0`; backend pytest — 79 passed; `tests/test_telegram.py` — 9 passed, код возврата 0.

Ограничение: отдельного бота для dev нет, поэтому dev-поллинг выключен намеренно. Для его включения нужен второй токен от @BotFather и отдельное значение `TELEGRAM_BOT_TOKEN` в Secret `integrations` окружения dev.

## 16 декабря 2026 — тёмная тема сайта ([Issue #87](https://github.com/Olzhas-KHusain/kezekAI/issues/87))

Сайт получил тёмную тему. Добавлен `frontend/src/theme.tsx`: `ThemeProvider`, хук `useTheme` и `initTheme`; выбор хранится в `localStorage` (`kezekai-theme`), без сохранённого выбора берётся тема системы (`prefers-color-scheme`). Атрибут `data-theme` на `<html>` включает тёмные значения цветовых переменных в `frontend/src/styles.css`; заодно все жёстко заданные цвета вынесены в переменные, `color-scheme` и `meta theme-color` меняются вместе с темой. Переключатель `ThemeSwitch` (луна/солнце) стоит рядом с переключателем языка в шапке, на экране входа и в мастере настройки; подпись переведена на ru/kk/en (ключ `theme.toggle`).

Скиллы: `frontend-design` — для палитры тёмной темы на основе фирменных цветов `#103c34`/`#d7f889` и компактной кнопки-переключателя; `verification-before-completion` — проверки до отчёта. Проверки: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build`, `git diff --check` прошли. Playwright с подставным API на собранном `dist` проверил переключение темы на экране входа, в каталоге и в кабинете владельца, `data-theme`, `aria-pressed`, `meta theme-color`, сохранение после перезагрузки и тему системы в новом контексте; снимки экрана на 1280 и 390 px в обеих темах осмотрены. Вход в реальный кабинет и формы с живым API не проверялись.

## 16 декабря 2026 — три языка интерфейса ([Issue #84](https://github.com/Olzhas-KHusain/kezekAI/issues/84))

Сайт теперь работает на русском, казахском и английском языках. Добавлен `frontend/src/i18n.tsx`: словарь `ru/kk/en`, контекст `I18nProvider` и хук `useI18n`, выбор языка хранится в `localStorage` (`kezekai-lang`), по умолчанию русский. Переключатель `LangSwitch` стоит в шапке сайта, на экране входа и в шапке мастера настройки бизнеса. Переведены все экраны: вход и регистрация, мастер настройки, кабинет владельца (календарь, записи, услуги, команда, оплата, бизнес), каталог, публичная запись, «Мои записи», задания сотрудника, уведомления и симулятор оплаты. Даты, суммы и подписи статусов форматируются по выбранному языку, атрибут `lang` и заголовок страницы меняются вместе с языком. Вкладки кабинета переведены на ключи вместо русских строк. Ошибки, которые приходят с API, по-прежнему показываются на языке сервера (русский).

Скиллы: `writing-plans` применён для структуры файлов перевода и порядка правок; `frontend-design` — для компактного переключателя языка, который помещается в шапку на мобильном. Проверка: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build` и `git diff --check` прошли. Playwright с подставным API проверил переключение ru → kk → en, атрибут `lang` и сохранение языка после перезагрузки; снимки экрана входа и шапки каталога на 1280 и 390 px осмотрены. Вход в реальный кабинет и формы с живым API не проверялись.

## 16 декабря 2026 — новый логотип сайта ([Issue #82](https://github.com/Olzhas-KHusain/kezekAI/issues/82))

Владелец предложил свой вариант знака: буква «K» из стрелок часов с циферблатом. Старый знак заменён везде на сайте. Присланное изображение приведено к палитре сайта (`#103c34` фон, `#d7f889` знак), обрезано по знаку и получило скруглённые углы. Добавлены `frontend/public/logo.png` (512×512) и `frontend/public/favicon.png` (64×64); удалены старые `logo.svg` и `favicon.svg`. `Brand` в `Common.tsx` теперь показывает `<img src="/logo.png">`, стили старого знака (`.mark-tile`, `.mark-k`, `.mark-arm` и их переопределения в `.welcome`) удалены из `styles.css`. В `index.html` обновлены favicon и apple-touch-icon. Скилл `frontend-design` применён для проверки вида знака в размере логотипа и favicon. Проверка: `npm --prefix frontend run typecheck`, `npm --prefix frontend run build` и `git diff --check` прошли; готовые `logo.png` и `favicon.png` осмотрены.

## 16 декабря 2026 — AI-Assisted Idea Validation (gstack) · Issue #10

- Подготовлен итоговый документ [Idea Validation](docs/product/idea-validation.md) в рамках требования курса 1.2 AI-Assisted Product Validation (gstack).
- Объединены доказательства установки gstack v1.110.3.0 и выполнения четырёх обзоров через Codex CLI: office-hours, CEO review, design review и engineering review. История запуска — в [gstack-run.md](docs/product/gstack-run.md), актуальные отчёты — в [gstack-v2](docs/product/gstack-v2/).
- Зафиксированы продуктовая гипотеза, предполагаемый ICP, основной пользовательский сценарий, ограничения MVP и решения по сокращению scope.
- Добавлены ссылки на [анализ конкурентов](docs/product/competitor-analysis.md), [unit economics](docs/product/unit-economics.md), [Mom Test](docs/product/cusdev-script.md), [журнал интервью](docs/product/cusdev-log.md) и [четыре цикла итераций](docs/product/iterations.md).
- Технические доказательства самостоятельной продуктовой логики: серверная валидация бронирований, PostgreSQL, RBAC, управление статусами, расчёт стоимости и предотвращение конфликтов. См. [QA V2](docs/qa/v2.md).
- Зафиксированы критерии Kill/Pivot и ограничения имеющихся доказательств. Обратная связь владельца продукта не считается внешней валидацией спроса.
- Ограничения: 15 интервью, подтверждение спроса и willingness to pay не доказаны. Полное соблюдение формального протокола gstack и требования о валидации до разработки не подтверждено.
- Документация подготовлена в ветке `10-idea-validation-gstack`, коммит `8ad032b`. Изменения не затрагивают backend, frontend и инфраструктуру.
- Статус: обзоры и итоговая документация подготовлены; рыночная валидация остаётся открытой. [Issue #10](https://github.com/Olzhas-KHusain/kezekAI/issues/10) остаётся открытым до выполнения оставшихся критериев.
  

## 15 декабря 2026 — логотип сайта

Владелец попросил придумать нормальный логотип для сайта. Сделан знак: тёмно-зелёная плитка `#103c34` с лаймовым знаком «K», у которого верхний и нижний лучи расходятся как стрелки часов; знак отсылает к букве названия и ко времени записи. Знак работает в шапке, на экране входа, в мобильной версии и как `favicon.svg`. Добавлены `frontend/public/logo.svg` и `frontend/public/favicon.svg`, `Brand` в `Common.tsx` переведён на встроенный SVG, стили в `styles.css` обновлены. Скилл `frontend-design` применён для выбора знака и проверки вида; `web-design-guidelines` прочитан, аудит UI не требовался. Проверка: `npm --prefix frontend run typecheck` и `build` прошли; знак осмотрен на скриншоте в размерах 160 и 32 px.

## 15 декабря 2026 — Telegram как основной канал уведомлений (#70)

Владелец согласовал 15.12.2026: Telegram становится основным каналом уведомлений, адаптер WhatsApp остаётся необязательным. Причина: одобрение шаблонов и бизнес-проверка Meta могут занять дни. План: `docs/plans/telegram-notifications.md`.

Реализовано: миграция `012_telegram_notifications` (таблицы `telegram_contacts`, `telegram_deliveries`, `telegram_bot_state`), API `GET/POST /api/v1/notifications/telegram`, `/link`, `/unsubscribe`, постановка доставок в очередь в `notices.py`, worker `backend/app/integrations/telegram_worker.py` на long polling `getUpdates` с командами `/start <код>` и `/stop`, повторами и обработкой 429/403/сетевых ошибок, блок «Уведомления Telegram» в кабинете, worker в Compose и k3s (0 реплик), секреты `TELEGRAM_BOT_TOKEN` и `TELEGRAM_BOT_USERNAME` в workflow интеграций. Шаблоны не требуются, публичный webhook не нужен.

Проверка: `npm --prefix frontend run typegen`, `typecheck`, `build` прошли; backend pytest — 78 passed; `bash -n scripts/sync-integrations.sh`, `docker compose config --quiet`, `git diff --check` прошли. Живая проверка с ботом @kezekAI_bot на локальном стенде прошла: владелец подключил Telegram, нажал «Старт» и подтвердил доставку.

## 15 декабря 2026 — вход на главной и навигация

Владелец попросил вернуть вход на главной странице, как в первой версии, и проверить навигацию. Главная `/` теперь показывает форму входа для гостя; после входа там открывается каталог. Публичный каталог доступен по `/catalog`. Шапка собрана в одном месте (`Workspace.tsx`): для гостя — «Войти» и «Добавить бизнес», для пользователя — «Каталог», имя, «Мои записи» у владельца и «Выйти». У каталога больше нет отдельной шапки без выхода из аккаунта. Кнопка «Найти» выровнена по нижнему краю строки поиска (`.search-row`). Обновлены `SPEC.md`, `README.md`, `docs/deployment/catalog.md` и e2e-тест каталога. Проверка: `npm --prefix frontend run typecheck` и `npm --prefix frontend run build` прошли. Ветка `fix/login-first-navigation`, на сервер не выложено, e2e не запускался.

## 15 декабря 2026 — живой 2GIS и выкладка манифестов

Получен рабочий ключ 2GIS, значение хранится только в Secret `integrations` (prod и dev) и в GitHub Environment secrets `prod`/`dev` как `TWOGIS_API_KEY`; в репозиторий и логи не попадает.

С ключом выяснились три проблемы:

1. `locale=ru` провайдер отклоняет с `400 Can not deserialize ru as locale`. Введён `TWOGIS_LOCALE`, по умолчанию `ru_KZ`; ключ региона KZ отвечает `403` на `ru_RU`. [#58](https://github.com/Olzhas-KHusain/kezekAI/issues/58), PR #59.
2. Ответ 2GIS кладёт элементы в `result.items`, а код читал их из корня — `city_id` всегда был `null`. Тест повторял ту же ошибку в фикстуре. [#60](https://github.com/Olzhas-KHusain/kezekAI/issues/60), PR #61.
3. `deploy-k3s.sh` патчил только образ, поэтому манифесты не применялись: у `api` не было `secretRef integrations`, а `whatsapp-worker` отсутствовал. Теперь CI рендерит overlay, подставляет digest, применяет манифесты после бэкапа и до патча образа. [#62](https://github.com/Olzhas-KHusain/kezekAI/issues/62), PR #63.

Живая проверка после выкладки: `https://api.kezekai.kz/api/v1/public/geocode` и `https://dev.kezekai.kz/api/v1/public/geocode` дают `configured=true`; Алматы → `city_id=2`, Астана → `1`, Шымкент → `3`. В обоих namespace `envFrom` содержит `integrations`, `whatsapp-worker` существует с 0 реплик. Тесты backend: 70 passed.

## 15 декабря 2026 — доступ владельца к серверу

`sshd` на ноде: `PermitRootLogin prohibit-password`, то есть пароля для `root` нет и вход возможен только по ключу. Владелец не мог войти, потому что его ключа в `/root/.ssh/authorized_keys` не было — рабочий ключ есть только в GitHub Actions.

Одноразовый workflow `Grant owner key` добавил публичный ключ владельца (`SHA256:ExLi56c4e9qw+r59WXiE/v+jFAxMCTrquTpJPPRcZGs`) идемпотентно; вход проверен с машины владельца: `ssh -i id_ed25519 root@5.222.95.115` → `root@kezekai-k3s`. В `authorized_keys` также остаётся ключ `SHA256:DHuPGTXJWD4em2kZvEFzRHY0NRwAB1jS571M90K4Bt0` (ключ друга, был добавлен ранее). Первый запуск workflow упал: `ssh` склеивает аргументы пробелом, ключ приходил тремя словами; исправлено передачей base64-токена.

Workflow и скрипт удалены из `main` после подтверждения входа. Порядок восстановления доступа и пароль Grafana описаны в `k8s/README.md`.

## 15 декабря 2026 — отчёт о кластере без Grafana (#52)

Владелец не может войти в Grafana и на сервер по SSH: пароль `root` неизвестен, доступ только по ключу из GitHub Actions. Добавлен dispatch-workflow `Cluster report`: он использует существующие `prod`-secrets, выполняет read-only команды (`kubectl get`, `kubectl top`, `promtool query`) и сохраняет отчёт артефактом. Секреты не читаются и не печатаются; проверяется только наличие `integrations` по имени.

Метрики: CPU и память `api`/`postgres` в `kezekai-dev`, доля throttling (`container_cpu_cfs_throttled_periods_total` к `container_cpu_cfs_periods_total`), рестарты подов. Это закрывает USE-часть отчёта без входа в Grafana.

Проверки: `bash -n scripts/cluster-report.sh`, разбор YAML. Живой отчёт будет приложен после запуска workflow.

## 15 декабря 2026 — секреты интеграций через Actions (#48)

Добавлен workflow `Integrations secret` и `scripts/sync-integrations.sh`: значения берутся из GitHub Environment secrets (`prod`/`dev`), передаются на ноду отдельным файлом с правами `0600` (не аргументом команды и не через env в `ps`), применяются как Secret `integrations`, после чего API перезапускается для подхвата `envFrom`. `whatsapp-worker` поднимается только явным флагом, по умолчанию остаётся на нуле реплик.

Workflow проверен только статически: `bash -n scripts/sync-integrations.sh`, разбор YAML. С реальными значениями не запускался — ключей нет; при пустом наборе завершится ошибкой до подключения к серверу. Ручной порядок в `k8s/README.md` сохранён.

## 15 декабря 2026 — нагрузочные тесты (#32)

Добавлены k6-сценарии `smoke`, `load`, `stress`, `spike`, `soak` для публичного чтения dev-сайта и workflow `Load tests (dev)` с жёсткой проверкой адреса `https://dev.kezekai.kz`. Сценарии лежат в `load/`, методика и ограничения — в `docs/load-testing/README.md`. Влиты в `main` через [PR #45](https://github.com/Olzhas-KHusain/kezekAI/pull/45).

Первый прогон `load` из GitHub Actions дал 13 619 запросов и 33% ошибок. Это не отказ API: причиной оказался edge-лимит Traefik (`api-limit`, 20 rps на клиента, burst 40). Локальный прогон с 40 VU подтвердил распределение — 127 из 456 запросов каталога получили `429` при 20 rps. Прогон признан недействительным как нагрузочный тест, цифры сохранены в отчёте.

Сценарии переделаны под реальное поведение платформы: `load` и `soak` держат 15 и 12 rps (внутри разрешённого лимита) и измеряют задержку API; `stress`, `spike` и новый `ratelimit` намеренно выходят за лимит и проверяют, что edge отдаёт `429`, API не возвращает `5xx` и отвечает корректно. Метрики `throttled` и `server_error` считаются отдельно, поэтому вердикт не зависит от того, считает ли k6 ответ ошибкой. Заодно исправлена запись `summary-export` в контейнере (права на `load/results`) и добавлен `ALLOW_429` для сценариев, которые проверяют лимитер.

Измерено 15.12: `ratelimit` с рабочей станции — 2 378 запросов, 39,4 rps, `429` 48,1%, `5xx` 0%, checks 100%; `load` 60 с — 876 запросов, 14,2 rps, 0 ошибок, `429` 0%, median 176 мс, p95 890 мс (p95 ограничен сетью Алматы—Hetzner, статическая страница отвечает за 0,35–1,40 с).

Прогоны из GitHub Actions после слияния правки:

- `smoke` — 52 запроса, 0% ошибок, p95 250 мс.
- `load` — 8 084 запроса за 9 минут, 14,93 rps, 0% ошибок и `429`, p95 382 мс, пороги выполнены.
- `stress` — 77 221 запрос за 6 минут, 214 rps отправлено, `429` 89,9%, `5xx` 0%, p95 265 мс; полезный трафик ~21,5 rps.
- `ratelimit` — 2 370 запросов, 39,4 rps, `429` 48,5%, `5xx` 0%.
- `soak` — 21 590 запросов за 30 минут, 11,98 rps, 0% ошибок и `429`, p95 362 мс, checks 100%, деградации к концу получаса нет.

USE за час прогона (Cluster report, пики): API `159m` из `400m` CPU, `101Mi` из `256Mi`, CFS-throttling до 36% периодов; PostgreSQL throttling до 36%; узел `727m` из `2000m` и `2831Mi` из `3814Mi`. Рестартов нет. Отсюда вывод: на dev упор в CPU-лимит pod'а, память не проблема.

Точку отказа CX23 из одного клиента измерить нельзя: упор идёт в лимит 20 rps, а не в CPU. Нужны распределённые раннеры или отдельный dev-конфиг без `api-limit` — изменение конфигурации требует отдельного решения. Отдельно зафиксирован продуктовый риск: за одним IP в офисе или сети оператора с CGNAT лимит делит много пользователей.

## 15 декабря 2026 — аудит каталога (#43)

Аудит локального e2e-стека (5181/8021/55436) нашёл две воспроизводимые проблемы. Первая: сохранённый в localStorage несуществующий `city_id` отправлялся в `/public/catalog`, API отвечал 422, а селект показывал «Весь Казахстан». Теперь каталог не запрашивает город, пока справочник не подтвердит его; неизвестный ID сбрасывается вместе с localStorage. Вторая: ссылка «Добавить бизнес» показывалась вошедшему владельцу или клиенту и вела в `/setup`, который для них открывает кабинет. Теперь гостю показываются «Личный кабинет» и «Добавить бизнес», вошедшему — ссылка с его именем в кабинет.

Проверки: `npm --prefix frontend run build`; полный Playwright e2e на 5181/8021/55436 — 10 passed, включая два новых регрессионных сценария. Изменения влиты в `main` ([PR #44](https://github.com/Olzhas-KHusain/kezekAI/pull/44), merge `b8ac0a1`) и выложены в production ([run 49505321033](https://github.com/Olzhas-KHusain/kezekAI/actions/runs/49505321033)) и dev ([run 49506032785](https://github.com/Olzhas-KHusain/kezekAI/actions/runs/49506032785)) — оба деплоя успешны.

## 15 декабря 2026 — бэкап БД перед выкладкой (#41)

`scripts/deploy-k3s.sh` теперь перед патчем Deployment снимает `pg_dump -Fc` с PostgreSQL целевого namespace в `/var/backups/kezekai/<namespace>-<UTC>.dump`, проверяет дамп через `pg_restore -l`, пишет `.sha256` и печатает размер и контрольную сумму в лог. Пустой или нечитаемый дамп останавливает выкладку до изменения API. Каталог переопределяется `BACKUP_DIR`, порядок хранения описан в `k8s/README.md`. Проверка синтаксиса: `bash -n scripts/deploy-k3s.sh`. Выкладка [run 49375469910](https://github.com/Olzhas-KHusain/kezekAI/actions/runs/49375469910) создала дамп `/var/backups/kezekai/kezekai-prod-20261214T194226Z.dump` (56K, sha256 `63a0656c…ca29`) до патча API и завершилась успешно.

## 15 декабря 2026 — запуск API с OTLP (#39)

Деплой `main` после слияния Freedom Pay ([PR #35](https://github.com/Olzhas-KHusain/kezekAI/pull/35)) завершился ошибкой и откатился: новые поды API падали до `/health`, БД осталась на `010_owner_cities`. Причина: после обновления OpenTelemetry до `1.46.1` импорт `LoggingHandler` из `opentelemetry.sdk._logs` перестал работать, а этот код выполняется только при заданном `OTEL_EXPORTER_OTLP_ENDPOINT` (в тестах переменная не задана). Следующая ошибка в том же пути — отсутствие `greenlet`, необходимого инструментации SQLAlchemy. Импорты переведены на `opentelemetry.instrumentation.logging.handler` и `opentelemetry.sdk.logs`, добавлена зависимость `greenlet`.

Также исправлен разбор пустого `PAYMENTS_FAKE=`: пустая строка теперь трактуется как `false`, а не роняет `Settings()`.

Проверки на ветке `fix/api-startup`: backend pytest — 67 passed (новый тест запускает импорт `app.main` с `OTEL_EXPORTER_OTLP_ENDPOINT`; тест пустого boolean); импорт приложения в контейнере с production-переменными и OTLP-эндпоинтом — `import ok`; миграция отдельной БД с `010_owner_cities` до `011_payments` — успешно. После слияния workflow деплоя включён и [run 49375469910](https://github.com/Olzhas-KHusain/kezekAI/actions/runs/49375469910) успешно раскатал API и web в production; миграция `011_payments` применилась на старте API. Проверка после выкладки: `https://api.kezekai.kz/health` — 200, каталог — 200, `/api/v1/public/geocode` — 200 `{configured:false,city_id:null}` (ключа 2GIS нет). Живые Freedom Pay, WhatsApp и 2GIS не проверены без ключей.

## 15 декабря 2026 — 2GIS и WhatsApp worker в k3s (#36, #37)

В публичный каталог добавлено определение города через 2GIS Catalog API. Браузер отправляет координаты один раз на `GET /api/v1/public/geocode`; сервер вызывает провайдера с ключом `TWOGIS_API_KEY`, сопоставляет город со справочником и возвращает `city_id`. Координаты и ключ не сохраняются и не логируются. Без ключа, при ошибке провайдера или без совпадения ответ содержит `city_id: null`, и браузер использует прежний локальный поиск по GeoNames. Живой 2GIS не проверялся: ключа нет, тесты подменяют HTTP-ответ.

В `k8s/base/app.yaml` добавлен Deployment `whatsapp-worker` с нулём реплик и необязательный Secret `integrations` в `envFrom` у API и worker. Политика сети для PostgreSQL разрешает подключение worker. Инструкция по созданию Secret и масштабированию описана в `k8s/README.md` и `docs/deployment/integrations.md`.

Проверки на ветке `feat/site-integrations`: backend pytest — 68 passed (3 новых теста геокодера), `npm run typegen` и `npm run build`, Playwright e2e на стеке 5181/8021/55436 — 8 passed. `kubectl kustomize k8s/prod` и `k8s/dev` собираются, worker и `integrations` присутствуют в выводе. Живые 2GIS и WhatsApp не проверялись, production не разворачивался.

## 15 декабря 2026 — Freedom Pay (#24)

Реализована оплата до подтверждения администратором. Владелец задаёт режим для каждой услуги: без онлайн-оплаты, полная оплата или предоплата не выше базовой цены. Заявка удерживает слот 15 минут (`PAYMENT_HOLD_MINUTES`), затем просроченная оплата освобождает место. Подтверждение неоплаченной заявки для услуги с онлайн-оплатой запрещено. Автоматических возвратов нет, деньги идут напрямую заведению, Kaspi отложен.

Merchant ID и секрет хранятся для каждого заведения; секрет шифруется `PAYMENTS_ENCRYPTION_KEY` и никогда не возвращается и не логируется. Результат Freedom Pay приходит form POST на `/api/v1/payments/freedompay/result` с проверкой `pg_sig`. Добавлены админский экран «Оплата», выбор режима в услугах, шаг оплаты у клиента, миграция `011_payments`, контракт OpenAPI и страница симулятора `/pay/{id}`. Симулятор работает только при `APP_ENV=test` и `PAYMENTS_FAKE=1`.

Проверки на ветке `feature/freedompay-payments`: backend pytest — 65 passed; frontend `npm run typegen` и `npm run build`; Playwright e2e на отдельном стеке (5181/8021/55436) — 8 passed, включая полный сценарий оплаты через тестовый провайдер. Живой Freedom Pay не проверялся: нет Merchant ID и секрета. Production не разворачивался.

## 15 декабря 2026 — CORS preflight и OpenTelemetry (#33)

После слияния observability-ветки в `main` браузерные запросы с другого origin (локальный e2e: web 5181 → api 8021) перестали проходить: `OPTIONS`-preflight возвращал `500`, потому что `opentelemetry-instrumentation-fastapi==0.59b0` читал `.path` у `_IncludedRouter` из ленивых роутеров FastAPI 0.141.1. Пакеты OpenTelemetry обновлены до `0.67b1` / `1.46.1`, добавлен регрессионный тест preflight. [PR #34](https://github.com/Olzhas-KHusain/kezekAI/pull/34) влит в `main`: backend pytest — 54 passed, живой preflight в e2e-стеке — 200. Production на том же origin не затронут.

## KezekAI V2

Подведены итоги этапов 1–4 для PR №14. [Приёмка разработки](docs/qa/v2.md) · [Четыре обзора gstack](docs/product/gstack-run.md). Команда развернула предыдущую сборку на домене kezekai.kz. В [PR №15](https://github.com/Olzhas-KHusain/kezekAI/pull/15) записаны версии образов и проверка k3s.

## Архив локальной V1 на 13 декабря

Локальная V1 запущена через Docker Compose. [Отчёт с командами и снимками](docs/qa/v1.md) · [Запуск](README.md) · [PR #14](https://github.com/Olzhas-KHusain/kezekAI/pull/14). Ограничения ниже до этапа 3 отражают состояние предыдущих сборок. Блокировки Docker Desktop и отправки в GitHub сняты. Производственного запуска нет.

## Этап 0 — редакция 2, план одобрен владельцем

| Шаг #12 | Результат |
|---|---|
| `f78dc01` | [PRD](docs/specs/PRD.md), [SPEC](SPEC.md), документы и скиллы. Архивные требования помечены. Уточнения владельца внесены в [журнал](docs/OPEN_QUESTIONS.md). |
| `beaba8e` | [Архитектура](docs/specs/ARCHITECTURE.md) и [модель данных](docs/specs/DATA_MODEL.md). |
| `c8e13c6` | [Целевой OpenAPI 0.2.0](openapi.yaml). Временные типы созданы вне репозитория. |
| План | [Этапы 1–4](docs/superpowers/plans/2026-12-12-kezekai-booking-v1.md) и [распределение работы](PLAN.md). |

Использованы writing-plans для порядка и критериев, booking-rules для слотов, role-access для доступа, status-flow для атомарной отмены и verification-before-completion для проверки. Владелец подтвердил смену сотрудника вплоть до начала работы, отмену assigned вместе с записью, полный буфер в обеих сменах и опциональный Telegram. Суммы и правила повторного подтверждения вынесены в Q-09 и Q-10.

### Что проверялось в этапе 0

- `git status --short --branch`, `git ls-remote origin refs/heads/feature/v1-scope-gstack-spec`. Исходная точка `ed3896a`. Прочитаны правила, предыдущие обзоры, спецификации, Compose и реализации API и UI. Issue #12 открыт с меткой enhancement.
- `frontend/node_modules/.bin/openapi-typescript.cmd openapi.yaml -o ../kezek-preview/stage0.d.ts` и `frontend/node_modules/.bin/tsc.cmd --strict --noEmit --skipLibCheck false --lib ES2022,DOM ../kezek-preview/stage0.d.ts` завершились успешно.
- Локальная проверка `node` с js-yaml и node:assert/strict подтвердила уникальность 30 operationId, корректность 153 внутренних ссылок, 35 схем, параметры путей, наличие авторизации и ожидаемых ролей на защищённых группах, отсутствие рекомендаций и входных полей employee_user_id и total_price_kzt у клиента при создании. Проверка `git diff --cached --check` перед коммитами.
- Проверка Markdown через `node` подтвердила 50 локальных ссылок, 10 критериев PRD, 16 задач с номерами Issue и отсутствие правок backend/frontend.
- В этом этапе не запускались Compose, приложение, регрессионные или браузерные тесты. Типы приложения пока от предыдущего контракта. Изменения приложения начнутся только после одобрения.

### Ограничения на момент этапа 0

В более раннем локальном просмотре без Docker работали PostgreSQL 18, Vite и API с FastAPI 0.128.0. Проверялись /health, три входа и загрузка каталога и слотов. В том окружении FastAPI 0.168.0 отклонял openapi_version в конструкторе. Проверить воспроизводимость в Compose. Подтверждение выбирает первого сотрудника, нет цен, квалификаций и самостоятельной регистрации владельца. Отмена не закрывает связанное задание. До этапа 3 сохраняются рекомендации и локальный кэш. Без подключения провайдеров реальная доставка не проверялась.

## Архив первого каркаса

Ниже факты и ограничения на момент предыдущих коммитов. Решения о рекомендациях, офлайн-кэше и обязательности Telegram заменены редакцией 2.

## Owner decisions recorded

- Product direction is universal, not tied to cleaning or another one industry.
- No interviews have been conducted. Owner instructed work to proceed without waiting; count remains 0 and is not presented as demand evidence.
- Team size four with owners/tasks in `PLAN.md`.
- Stack: FastAPI, PostgreSQL, React/TypeScript, OpenAPI 3.1; local database through Docker Compose.
- Russian UI, required login, no guest booking.
- Calendar, maps, Telegram notifications are initial needs; providers and credentials pending.
- Visual + modular-monolith proposal approved.
- `Asia/Almaty` (UTC+5), three roles, service duration/buffer defaults, and status transitions follow the three custom project skills.
- Employee offline mode is a potentially stale read-only cache.
- Hosted domain/database details later.

## Completed in this branch

- Published the initial scaffold in [commit e2e148a](https://github.com/Olzhas-KHusain/kezekAI/commit/e2e148a22f258e6098940dab2e739211405c81bc) and opened [draft PR #14](https://github.com/Olzhas-KHusain/kezekAI/pull/14) for #12.
- Aligned weekly schedule labels with Python weekday numbers (Monday = 0, Sunday = 6). The frontend production build passed again with `npm --prefix frontend run build`.
- Updated the PostgreSQL exclusion expression to use UTC timestamps before buffer arithmetic. Creation on a fresh database and concurrent requests remain unverified.
- The login page rendered in the local Vite preview. Sign-in and booking against a running API remain unverified.

- Created GitHub Issue #12 with scope, owner decisions, execution acceptance criteria, and course deviations.
- Created GitHub Issue #13 for the Platform/SRE/Load workstream; purchase tasks remain assigned to the teammate, with no guessed GitHub handle.
- Updated README, SPEC, PLAN, AGENTS, and open-question log to the owner decisions.
- Added PRD, architecture, data model, OpenAPI 3.1 contract, Mom Test script and empty interview-log template.
- Added FastAPI/PostgreSQL backend structure for signup/login cookie, public business/catalog, slot listing and deterministic fallback recommendations, booking requests, admin service/team/hours, confirmation/cancellation, employee job status, notification outbox and integration-state endpoint.
- Added React/TypeScript responsive interface for sign-in, public booking, admin overview/records/calendar/business and employee hours/services/team/integrations, customer bookings, and employee tasks.
- Added admin weekly-hours editor for the business and each employee, and external map directions links from saved business addresses.
- Added local PostgreSQL/API/web Docker Compose shape, synthetic demo seeding, service-worker shell cache, and per-employee read-only cached job snapshot.
- Read and applied the project skills for booking rules, role access, and status flow. Implementation covers basic boundaries, but tests and review are outstanding.
- Copied the 20 owner-approved upstream skill directories and three custom project skills into `.agents/skills/`; `docs/agents/SKILLS_INVENTORY.md` records unresolved upstream provenance. Vendored the complete gstack source snapshot.
- Installed frontend dependencies, produced a successful production build (`npm run build`), and generated `frontend/src/api/generated.d.ts` from `openapi.yaml` (`npm run typegen`). No backend runtime or automated acceptance tests were run.

## Not yet verified or complete

- Automated acceptance tests, backend execution, local Docker run, and end-to-end browser flow have not been executed in this branch. Docker Desktop's Linux engine is unavailable (`docker ps` cannot connect to `dockerDesktopLinuxEngine`); the frontend production build and type generation did pass.
- No Alembic migration history yet; current startup table creation is for the early local scaffold only.
- No actual AI provider; recommendations are explicitly labeled deterministic fallback.
- Telegram sends only when bot/chat credentials are configured; otherwise outbox remains pending. No delivery worker/retry UI yet.
- Internal seven-day booking calendar and address-to-Google-Maps directions link exist in the UI. Google Calendar sync and Maps APIs remain unchosen and unconnected.
- No real customer interviews, demand tests, pilot, real API account, production deployment, or load/security evidence.
- gstack source is present as a complete checkout snapshot at v1.110.3.0 / commit `dcd1627d952db2312b8102c971fa62ad8815a705`. Official setup failed because Git Bash could not initialize its private named object (`NtCreateDirectoryObject(...): 0xC0000022`); Bun is also unavailable. No slash command is claimed as executed. See `docs/product/gstack-run.md`.
- 20 owner-approved upstream skills and three custom project skills have been copied. Source URL/revision/license verification is still pending for most upstream copies; keep Issue #1 open.
- Teammate workstreams reference existing research Issue #4, skills Issue #1, and platform Issue #13.

## Evidence policy

Progress describes files/code actually present, not acceptance. Record exact commands and outcomes when checks are run. Never invent interview, API connection, deployment, load, security, or revenue evidence. Do not close #10 or #12 until each relevant acceptance criterion is evidenced.


## Этап 1.1 • #12

План согласован. docker compose config --quiet прошёл. docker compose -p kezekai-v1 up --build -d остановился до сборки из-за недоступного dockerDesktopLinuxEngine. docker desktop start --detach не нашёл ключ реестра, wsl --status вернул E_ACCESSDENIED. Локально воспроизведён TypeError при импорте app.main с FastAPI 0.168.0. После удаления лишнего параметра python -c "from app.main import app; print(app.openapi()['openapi'])" вернул 3.1.0. Контекст web исключает локальные node_modules, сборка использует lockfile. Для независимого прогона заданы переменные портов. Проверка на PostgreSQL вне Docker будет отмечена отдельно.

### 1.2 • Проверка исходной цепочки

Вне Docker на локальной PostgreSQL 18 созданы отдельные kezek_test и kezek_browser. Тестовый API запускался командой python -m uvicorn app.main:app --host 127.0.0.1 --port 8012 без reload, Vite на 5175. python -m app.seed_demo создал baseline. python -m pytest -q — 1 passed. npm --prefix frontend run build — успех. npm --prefix frontend run e2e -- baseline — 1 passed, Chromium, три сессии, заявка → подтверждение → начало → завершение. Первый селектор «Записи» не совпал с кнопкой из-за статической тройки. Прогон прошёл через «Все записи». Удалить ложный счётчик на этапе UI. Compose заблокирован на уровне Docker Engine. Владелец в текущем каркасе создаётся seed-скриптом. Авторизация GitHub не подтверждена.

## Этап 2 • #12

FastAPI разнесён по роутерам и адаптеру, React по экранам и компонентам. Сравнение app.openapi() с сохранённым до переноса JSON — совпадение. Первый pytest нашёл потерянную функцию каталога, после исправления python -m pytest -q — 1 passed. npm --prefix frontend run e2e -- baseline на 5176/8013 — 1 passed. npm --prefix frontend run build после удаления лишнего импорта прошёл. Проверено локально без Docker. Код входа GitHub истёк.


## Этап 3 • #12

- `e3d86f8`…`5edffca`. Alembic, регистрация владельца, профиль, три шаблона, каталог с ценой и дополнениями, часы и квалификации, публикация. `c94f00b` проверяет обновление синтетического каталога.
- `b7b4816`…`bc90b04`. Серверный расчёт, снимки, резерв одного сотрудника, подтверждение, переназначение, отмена и исполнение. В применении booking-rules, role-access, status-flow и tdd участвовали проверки на независимых соединениях с PostgreSQL. Отправка Telegram возможна только при настройке конкретного бизнеса. Реальной доставки не проверяли.
- `8d2c794`, `308d486`. Тесты контракта, типов и GitHub Actions. Первый Linux-прогон показал разные строки времени одного и того же заказа при повторе. Ошибка воспроизведена на базе в UTC. `2c0c8c8` приводит время к Asia/Almaty у всех ролей. [Проверка после исправления](https://github.com/Olzhas-KHusain/kezekAI/actions/runs/49024891549) прошла.
- `f36920e`, `b146a8d`. Проверены изменения каталога между расчётом и оформлением, отказ в недопустимое время, конфликт смены исполнителя с началом работы и отсутствие повторных событий. Итоговый pytest в Docker на PostgreSQL 17.12 — 23 passed, 1 предупреждение Starlette. Проверка не включает импорт базы без версии Alembic.

## Этап 4 • #12

- [Решения по интерфейсу](docs/product/v1-ui.md), frontend-design, webapp-testing. `947996c`, `8cee65f`, `477ebda`, `9d5accd`. Настройка за три шага, клиентская форма, календарь, записи, команда и задания. В `1e72c78` сервер и клиент согласуют доступность отмены.
- `9d6ec62`, `b8491ef`. В Chromium по реальному API пройдены клининг и барбершоп при 360 и 1280 px, автомойка с переназначением. Шестой тест с управляемыми сетевыми ответами проверил загрузку, ошибку, повтор и смену дня. 6 passed. Typegen без расхождений, typecheck и build прошли.
- Повтор этапа 1 после разрешения доступа к Docker. При загрузке зависимостей оборвались ответы pip и npm. В `945484f` включены кэш и повторные попытки. Новая сборка и перезапуск через Compose прошли на 5180/8020/55435. В `ccf463a` обновлён запуск FastAPI. Проверки и ограничения по verification-before-completion записаны в [отчёте](docs/qa/v1.md).
- Внешняя проверка спроса, командные задачи, формальный запуск gstack, продакшен и внешние интеграции остаются открытыми. См. [журнал вопросов](docs/OPEN_QUESTIONS.md).


## Подготовка рабочего запуска и WhatsApp · #16

Работа в feature/production-booking-integrations поверх V2. Клиентский production-код использует /api/v1 своего домена. Рабочая конфигурация проверяет HTTPS, cookie, ключ сессии и PostgreSQL. В production шаблоны оставляют ввод услуг, цен и времени владельцу, а seed запрещён. Добавлена команда audit_deployment с транзакцией только для чтения.

Telegram заменён записью событий и адаптером WhatsApp Cloud API. Согласие и номер подтверждаются одноразовым кодом через подписанный webhook. Доступна отписка. Отдельный обработчик доставляет события и напоминания из очереди. Конкретное подключение Meta и реальная доставка ожидают бизнес-номер, секреты и утверждённый шаблон. Предварительно выбраны общий номер и напоминание за 24 часа, интервал настраивается.

Владелец согласовал Freedom Pay для каждого заведения, поступление денег заведению, оплату до подтверждения, режимы без онлайн-оплаты / полная стоимость / фиксированная предоплата для каждой услуги. Автоматического возврата нет. Kaspi отложен до API. Платёжный код ещё не написан. Существующие данные сервера требуют отдельной инвентаризации и согласованной миграции. [Настройка и ограничения](docs/deployment/integrations.md).


### Проверки и сохранение перед паузой · 13.12.2026

- docker compose -p kezekai-v1 build api — успешно.
- docker compose -p kezekai-v1 run --rm --no-deps -T api sh -c 'TEST_DATABASE_URL="${DATABASE_URL}_test" python -m pytest -q --tb=short' — 43 passed, одно предупреждение Starlette, 68.71 секунды.
- npm --prefix frontend run e2e — 6 passed в Chromium на локальном API. Реальная доставка WhatsApp не проверялась.
- Сборка frontend через Docker прошла, npm --prefix frontend run typegen не дал расхождений с закоммиченными типами.
- audit_deployment на локальной базе — 007_booking_notices, 19 таблиц. Команда только читала данные. Рабочая база kezekai.kz не мигрировалась.
- Код опубликован в 4d54300 и 3201d44. Текущий коммит сохраняет документацию и [план платежей](docs/plans/payments.md). Issue #16 остаётся открытой, готовность оплаты или production-запуска не заявляется.

### Приостановка оплаты и возврат к WhatsApp · 14.12.2026

- По решению владельца продолжение оплаты отложено. Незавершённые локальные черновики платёжной интеграции удалены, миграция 008 не добавлялась, в API/БД/интерфейс не вносились изменения оплаты. Уточнённые платёжные решения сохранены для следующего этапа в `docs/plans/payments.md`.
- Текущая ветка уже содержит первоначальную реализацию WhatsApp и её 43 серверных / 6 браузерных проверок (см. предыдущую запись). Живая отправка требует Meta Business Platform app, утверждённого шаблона и секретов; доставка реальным номером здесь не проверена. Продолжаем работу в рамках #16.

### Общий публичный каталог · Issue #18

- Владелец выбрал каталог всех опубликованных заведений, поиск и фиксированные категории/города, ручной выбор города и предложение геолокации. До выбора города показываем весь Казахстан; при выборе ограничиваем выдачу городом. Категории утверждены: красота и уход, здоровье, дом и уборка, авто, обучение, ремонт, фото и видео, мероприятия, животные, прочее. Открытый источник городов одобрен; GeoNames KZ требует проверки локализации и атрибуции.
- Созданы Issue #18 и план `docs/plans/public-marketplace.md`; решения добавлены в SPEC и PRD. Кодовая реализация ещё не началась. Геокодер и процедура загрузки/обновления справочника городов остаются открыты.

### Реализация каталога · #18 · 14.12.2026

Добавлены публичный каталог /, поиск и фильтры города/категории, пагинация 24 услуги, общий GeoNames справочник 13 382 пунктов и 10 согласованных категорий. Ручной выбор города сохраняется; геолокация предлагает ближайший пункт в браузере с подтверждением. Кабинет перенесён на /account. Владелец назначает город/категории в кабинете. Карточка выбирает услугу на существующей странице записи.

Миграция 008_discovery сохраняет старые данные. API валидирует справочники и принадлежность услуг бизнесу. Обновлены OpenAPI и generated types. Использован frontend-design.

Проверки: npm --prefix frontend run build и typegen прошли. Docker Compose обновил локальные API/web на 8020/5180. Полный pytest в отдельной PostgreSQL — 44 passed, одно предупреждение Starlette (78.43 сек). Первый прогон выявил пропущенное security в контракте; исправлено. Браузерный прогон записывается ниже после завершения. Production не обновлялся.

Браузер: 6 прежних сценариев прошли в повторном прогоне; сценарий каталога отдельно прошёл после исправления локатора native select (1 passed, 8 сек). Проверены ширина 360px, поиск города/услуги, пустая выдача, сохранение города после обновления. Общая геолокация на реальном устройстве и внешний production не проверялись. Нормализовано имя Алматы; поля свёрнутой панели владельца монтируются при открытии, данные обновляются при раскрытии. Полный выпуск публикуется без merge.

### Исправления владельца и дополнений · #19 · 14.12.2026

Владелец может создать личную запись в собственном бизнесе, открыть /my-bookings и отменить свою запись по прежним правилам. Сервер проверяет бизнес по membership, список/отмена ограничены customer_user_id. Чужое бронирование и права сотрудника не расширены. Обновлён role-access.

Цена и прибавка времени дополнения независимы и допускают ноль. Отрицательные значения запрещены. Миграция 009_flexible_addons меняет CHECK-ограничения; старые снимки сохранены. Интерфейс объясняет 0 минут как отсутствие увеличения времени. Контракт OpenAPI согласован.

Проверено: docker compose -p kezekai-v1 build api; полный pytest в отдельной PostgreSQL — 45 passed (79.54 сек), одно предупреждение Starlette. npm --prefix frontend run typegen и build прошли. Compose обновил локальный сайт на 5180. WEB_URL=http://localhost:5180 npm --prefix frontend run e2e -- baseline — 1 passed (14.6 сек), включая создание владельцем и личную отмену. git diff --check прошёл. Production не обновлялся, merge не выполняется.

### Очистка вымышленных услуг · #20

Причина: браузерные fixture-прогоны ранее запускались на локальной демонстрационной базе, а development-регистрация подставляла выдуманные цены/услуги. Теперь фиктивные шаблоны и seed разрешены только в APP_ENV=test. Обычная регистрация всегда начинает с пустого каталога. Playwright требует явного E2E_ALLOW_FIXTURES=1 и документированного отдельного окружения.

В локальной базе сняты с публикации и деактивированы 37 подтверждённых демонстрационных бизнесов (сочетание известных slug и тестовых владельцев). Оставлен один пользовательский бизнес. Техническая история сохранена, демобизнесы недоступны по публичным ссылкам. См. docs/deployment/clean-data.md. Production не изменялся.

Проверки #20: полный pytest — 45 passed и один сбой только из-за ожидаемого текста ошибки seed; сообщение уточнено, повтор tests/test_production.py + tests/test_clean_registration.py — 3 passed. API локального сайта после перезапуска возвращает одну сохранённую пользовательскую услугу, 0 услуг во всех шаблонах, demo отдаёт 404. Добавлен compose.e2e.yaml для отдельного тестового проекта и портов. Сборка API и локальное обновление прошли.

### Города владельца и пароли от 8 символов · #21 · 14.12.2026

- Справочник населённых пунктов заменён файлом владельца `backend/app/data/kz_cities.csv`: 90 городов с ID и регионом, `cities.json` пересобран из него. У 34 городов нет однозначного совпадения названия, поэтому координаты `null`: геолокация их пропускает, ручной выбор сохраняется. Прежний GeoNames остаётся источником координат только для совпавших названий (атрибуция в `backend/app/data/README.md`).
- Миграция `010_owner_cities` сохраняет прежний выбор в `legacy_city_id` и переводит 56 однозначных старых ID в новые. Добавлен `downgrade`, возвращающий прежние ID и удаляющий служебную колонку.
- Минимальная длина пароля снижена с 12 до 8 для клиента, владельца и временного пароля сотрудника. Обновлены `openapi.yaml`, `docs/specs/discovery-api.yaml`, generated-типы и подсказки форм.
- Проверки: `docker compose -p kezekai-v1 build api` — успешно. Полный `pytest` в отдельной PostgreSQL — 48 passed, одно предупреждение Starlette (77,09 с). `npm --prefix frontend run typegen` без расхождений с закоммиченными типами, `npm --prefix frontend run build` — успешно.
- Браузерные сценарии на отдельном стенде `kezekai-e2e` (5181/8021/55436, `APP_ENV=test`, `E2E_ALLOW_FIXTURES=1`) — 7 passed (57,1 с).
- Миграция проверена в обе стороны на отдельной базе: `upgrade head` → `downgrade -1` → `upgrade head`, `city_id` 2 → 1526384 → 2. Живой API локального сайта отдаёт 90 городов, 10 категорий, ID 2 — Алматы. Перед миграцией сделан дамп локальной базы.
- Ограничения: production не обновлялся, миграция 010 на рабочей базе kezekai.kz не выполнялась.

### Развёртывание k3s · #13 · 12.12.2026

- Манифесты и порядок выкладки — в [k8s/README.md](k8s/README.md). Ветка `infra/k3s-deploy` влита в `main` после слияния V2.
- `sh k8s/bootstrap.sh`, `kubectl apply --dry-run=server -f k8s/` и `kubectl apply -f k8s/` выполнены на узле k3s. Существующий Secret переиспользован, том `pgdata` остался на прежнем 10 GiB volume.
- `kubectl -n kezekai rollout status deploy/postgres --timeout=110s` прошёл после подключения AppArmor-профиля только для PostgreSQL (правило из [containerd PR #14487](https://github.com/containerd/containerd/pull/14487)). Каталог PostgreSQL подтвердил `btree_gist` и отсутствие superuser у роли приложения.
- Собраны образы `kezekai/web:ed3896a` и `kezekai/api:ed3896a-k8s1` под `linux/amd64`, импортированы через `k3s ctr images import`. `kubectl -n kezekai get deploy,pods,pvc,certificate` — три пода `Running`, `1/1`, без рестартов; сертификат Let's Encrypt `Ready`.
- `curl` по HTTPS: корень 200, `/api/v1/auth/me` без сессии 401, публичный бизнес с неизвестным slug 404; порт 80 отдаёт 301 на HTTPS.
- Ограничение: эта ревизия создаёт схему через SQLAlchemy `create_all` при старте, а не через Alembic. Миграция существующей рабочей базы требует отдельного согласованного шага.

### Документация для защиты · #22 · 14.12.2026

- `README.md` переписан под фактическое состояние: живые адреса (`kezekai.kz`), что работает, чего нет, архитектурная схема, честный quickstart с портами из `.env.example`, команды проверок и карта документации.
- `CHANGELOG.md` — три выпуска (`0.1.0`, `1.0.0`, `2.0.0`) со ссылками на Issues и коммиты. Записей о том, чего не было, нет.
- `docs/product/iterations.md` — четыре цикла «обратная связь → выпуск» по реальной истории #18 → #19 → #20 → #21, с временем, коммитами и тем, что изменилось после проверки. Источник обратной связи — владелец продукта; это указано явно.
- `docs/product/unit-economics.md` — расчёт для 1K / 10K / 100K бизнесов. Все входные данные помечены как допущения: ARPU, курс, стоимость сообщения WhatsApp, RPS на под. Реальной выручки и нагрузочных прогонов нет.
- `presentation/`: `final_presentation.pdf` (10 слайдов 1280×720), `deck.html` — исходник, `build-pdf.mjs` — сборка PDF через Playwright, и три сводки не длиннее трёх страниц: `product-info.md`, `dev-info.md`, `infra-info.md`.
- Проверка колоды: все 10 слайдов укладываются в 720 px без обрезки, PDF — 10 страниц 960×540 pt (1280×720 px при 96 dpi).
- Ограничения: интервью и внешних пользователей по-прежнему 0, нагрузочных тестов нет, production не обновлялся. Эти пробелы перечислены и в README, и в презентации.

## 14.12.2026 — разделение k3s и TLS ([Issue #25](https://github.com/Olzhas-KHusain/kezekAI/issues/25))

- Подготовлены Kustomize overlays для `kezekai-prod` и `kezekai-dev` с отдельными PostgreSQL, PVC и Secret. Добавлены сетевые ограничения для приложений и PostgreSQL, probes, requests/limits, prod HPA и PDB.
- Настроены Traefik и cert-manager для четырёх доменов. Маршруты включают HTTPS-редирект с доступным HTTP-01, HSTS/CSP, ограничение запросов, Brotli/Gzip и TLS 1.2–1.3. `obs.kezekai.kz/health` отдаёт статус процесса API. В [инструкции](k8s/README.md) описаны подготовка сертификатов до переключения, перенос данных с сохранением образов и возврат маршрута до возобновления записей.
- Проверки: `kubectl kustomize` для `k8s/prod`, `k8s/dev`, `k8s/edge/prod` и `k8s/edge/dev`; `kubeconform -strict -summary -kubernetes-version 1.32.0` со схемами Traefik 3.5.0 и cert-manager 1.19.4 — 48 валидных ресурсов, 0 пропусков. `sh -n k8s/bootstrap.sh`, `bash -n` для команд инструкции и `git diff --check` — успешно.
- `npm --prefix frontend ci --no-audit --no-fund` и `npm --prefix frontend run build` — успешно. Playwright с локальным Chromium и перехватом HTTP-ответов подтвердил загрузку JS/CSS, запрос к same-origin API, 0 нарушений новой CSP и 0 ошибок JavaScript.
- `dig +short <хост> A` вернул `5.222.95.115` для всех четырёх доменов. `curl -sSI https://kezekai.kz/` перед выкладкой вернул HTTP 200. Server-side dry run в Hetzner, перенос данных, проверка сертификатов и SSL Labs остаются открыты в #25. Скриншот `docs/infra/tls-proof.png` появится после живого A/A+.

## 14.12.2026 — безопасность контейнеров, CI/CD и Terraform ([Issue #28](https://github.com/Olzhas-KHusain/kezekAI/issues/28))

- Part 3.4: API и web собираются в несколько стадий, запускаются с UID 10001 и 101 соответственно и имеют `.dockerignore`. Образ API для CI не включает pytest, тесты и зависимости тестирования. Для локального Compose сохранена цель `test`.
- Part 3.6: [workflow](.github/workflows/deploy.yml) проверяет оба образа Trivy на `CRITICAL` перед публикацией в GHCR, выкладывает digest по SSH и возвращает изменённые Deployment к предыдущим ревизиям при ошибке. Prod overlay использует `db4d3cf` для ручного bootstrap. [Terraform](infra/README.md) описывает принятие существующего сервера, firewall, DNS-инвентарь, неймспейсы, cert-manager и RBAC.
- Локальная проверка: `terraform -chdir=infra fmt -check`, `terraform -chdir=infra init -backend=false`, `terraform -chdir=infra validate`, `actionlint`, `bash -n scripts/deploy-k3s.sh`, `docker compose config --quiet`, `kubectl kustomize` для четырёх overlays и `git diff --check` прошли. `tofu validate` прошёл в отдельной копии с локальным зеркалом ранее проверенных провайдеров.
- `docker build --platform linux/amd64 -t kezek28-api backend` и `docker build --platform linux/amd64 -t kezek28-web frontend` прошли. Изолированный `docker compose -p kezek28-verify up -d --build --wait` подтвердил непривилегированные UID, API `/health` и web-маршрут. `python -m pytest -q` с отдельной PostgreSQL test DB — 48 passed, 1 предупреждение Starlette о deprecated httpx integration. Локальная проверка скрипта с подставным `kubectl` покрыла успешную выкладку, таймаут web с откатом обоих Deployment и отказ patch web с откатом API.
- Trivy 0.70.0 (`trivy image --input <архив> --scanners vuln --severity CRITICAL --exit-code 1`) вернул 0 для обоих финальных amd64-образов. Первый скан web заблокировал пять критических уязвимостей в nginx и brotli-libs. Минимальный Alpine runtime установил nginx 1.30.9-r0. `nginx -e stderr -t` прошёл от UID 101, вложенный SPA-маршрут и `/sw.js` вернули HTTP 200, для `/sw.js` сохранился `Cache-Control: no-cache`.
- `dig +short NS kezekai.kz` подтвердил PS.kz, а запросы A четырёх хостов вернули `5.222.95.115`. Живое управление записями требует доступного DNS API или RFC 2136. Остаются открыты в #28 импорт, план с действующими учётными данными, GitHub Actions run и проверка rollback в dev. Инфраструктура и рабочие среды в этой ветке локально не менялись.

## 2026-12-14 · OpenTelemetry и наблюдаемость · Issue #30

- В ветке [feat/observability-otel-lgtm](https://github.com/Olzhas-KHusain/kezekAI/tree/feat/observability-otel-lgtm) реализованы W3C-пропагация, заголовок `X-Trace-Id`, безопасные JSON-логи FastAPI, RED-метрики и spans SQLAlchemy/psycopg. Добавлены Collector, LGTM, Promtail, kube-state-metrics и node-exporter. RED и USE провижинятся автоматически. Alertmanager передаёт четыре правила в responder с read-only RBAC на прикладные неймспейсы. Telegram и AI используют отдельные значения из `alert-secrets`. [Issue #30](https://github.com/Olzhas-KHusain/kezekAI/issues/30)
- `docker build --target test -t kezekai-api-obs-test backend` и `docker build -t kezekai-api-obs backend` прошли. `python -m pytest -q --tb=short` в тестовом контейнере с PostgreSQL 17 — 53 passed. Одно предупреждение о депрекации HTTPX в Starlette TestClient. Локальный smoke на точных версиях образов подтвердил один `trace_id` в ответе, FastAPI и PostgreSQL spans в Tempo, выборку записи Promtail по структурированному `trace_id` в Loki и RED-метрику в Prometheus через Collector.
- `kubectl kustomize` для observability, prod, dev и обоих edge overlays. `kubeconform -strict -summary -kubernetes-version 1.32.0` со схемами Traefik и cert-manager и ручными RoleBinding — 100 ресурсов валидны, 0 ошибок и пропусков. Конфиги Collector, Loki, Tempo, Promtail, Prometheus и Alertmanager проверены инструментами соответствующих образов. Сбор диагностических данных responder и ответ AI проверены на синтетических ответах без внешних запросов.
- Навыки brainstorming и writing-plans использованы для [плана](docs/superpowers/plans/2026-12-14-observability.md), build-check и verification-before-completion для сборки и проверок. Systematic-debugging помог воспроизвести несовместимость определения маршрута при ленивом включении роутеров FastAPI и добавить регрессионный тест для безопасного шаблона.
- Выкладка на CX23, выдача сертификата для Grafana, метрики живого Traefik/k3s и реальная доставка Telegram с AI остаются критериями проверки [Issue #30](https://github.com/Olzhas-KHusain/kezekAI/issues/30). Порядок применения, smoke-проверки и откат описаны в [инструкции](k8s/observability/README.md).

## 2026-12-16 · Локальная проверка AI On-Call Responder · Issue #72

- Добавлены автономные тесты Python 3.12 для webhook, Kubernetes, Loki, Tempo, AI и Telegram. Использованы синтетические ответы, сетевые вызовы заблокированы. [Issue #72](https://github.com/Olzhas-KHusain/kezekAI/issues/72) · [Issue #30](https://github.com/Olzhas-KHusain/kezekAI/issues/30)
- `python3.12 -B -m unittest discover -s k8s/observability/tests -p 'test_responder.py' -v`: первый полный прогон — 18 успешных тестов и 3 ошибки (код 1). Итоговый прогон — 18 успешных тестов и 3 ожидаемых сбоя (код 0). Сбои воспроизведены на ответах с JSON `null` от Kubernetes, Loki и Telegram. Код responder и манифесты не менялись. Живые сервисы и кластер не проверялись.
- Навыки code-review, writing-plans, tdd и verification-before-completion использованы для сверки ограничений доступа, согласования сценариев, воспроизведения сбоев через webhook и фиксации результатов команд. [Отчёт QA](docs/qa/oncall-responder.md)

### Повторная проверка QA после независимого ревью · Issue #72

- Вместо широкого `expectedFailure` три известных дефекта отмечаются в выводе только после совпадения типа, сообщения и места исключения, а также проверки вызовов до сбоя. Проверки с подстановкой постороннего исключения, ошибки утверждения и совпадающего исключения из другой точки завершились кодом 1 без пропусков.
- Для Loki проверены оба порядка валидных записей и выбор трассы по времени. Принудительный выбор первой или последней записи дал по одному сбою (код 1). Для отказов Kubernetes, Loki, Tempo и OpenAI сверены сохранённые факты и точные количества вызовов.
- `python3.12 -B -m unittest discover -s k8s/observability/tests -v` — 21 тест, 18 успешных, три отмеченных известных дефекта, код 0. Сетевые обращения заблокированы. Проверены область изменений в Git и побайтовое сохранение предыдущих записей. [Отчёт QA](docs/qa/oncall-responder.md) · [Issue #72](https://github.com/Olzhas-KHusain/kezekAI/issues/72)
- Применены systematic-debugging для воспроизведения маскировки ошибок, tdd для проверки отрицательных сценариев через существующую границу webhook и verification-before-completion для полного прогона и сверки Git. Изменения готовы к согласованию.

### Исправление обработки ответов провайдеров · Issue #72

- Добавлены проверки формы ответа для Warning-событий Kubernetes, данных Loki и подтверждения Telegram. Сбой диагностики сохраняет собранные факты, добавляет признак недоступности и позволяет отправить отчёт. Некорректное подтверждение Telegram приводит к HTTP 502 и одной общей записи об ошибке.
- `python3.12 -B -m unittest discover -s k8s/observability/tests -v -k test_null`: до исправления три ошибки и ноль пропусков (код 1), после исправления три успешных теста и ноль пропусков (код 0). Три проверки выполняются без исключений для известных дефектов.
- `python3.12 -B -m unittest discover -s k8s/observability/tests -v`: 21 успешный тест, ноль ошибок, провалов и пропусков (код 0). Проверены авторизация webhook, чтение Kubernetes в разрешённых пространствах имён и состав данных для OpenAI и Telegram. Использованы синтетические ответы и заглушки транспорта. Сетевые обращения заблокированы.
- tdd использован для проверки до и после исправления, systematic-debugging для сверки трёх исключений с исходными выражениями, verification-before-completion для полного локального прогона и сверки сохранности журнала. [Отчёт QA](docs/qa/oncall-responder.md#defensive-response-handling-repair) · [Issue #72](https://github.com/Olzhas-KHusain/kezekAI/issues/72)


## Early feature-branch planning archive

These entries describe the initial planning checkout before application work. The current project status and teammates’ subsequent records appear above.

**Last updated:** 2026-12-15

### Current phase

V1 planning and product discovery. The web application has not started because the course requires customer validation and an approved design before product code.

### Completed

- Created the public GitHub repository `Olzhas-KHusain/kezekAI`.
- Added initial repository documentation: README.md, SPEC.md, PROGRESS.md, PLAN.md, and AGENTS.md.
- Recorded the product direction as a configurable service-business operations platform.
- Recorded that the initial target segment, stack, integrations, and feature scope still need decisions and validation.
- Installed 20 approved upstream skills under .agents/skills/; source and revision data are recorded in skills-lock.json.
- Removed the obsolete root SKILLS.md placeholder in [PR #3](https://github.com/Olzhas-KHusain/kezekAI/pull/3), closing [Issue #2](https://github.com/Olzhas-KHusain/kezekAI/issues/2).
- Added booking-rules, role-access, and status-flow project skills under .agents/skills/ in [PR #6](https://github.com/Olzhas-KHusain/kezekAI/pull/6), closing [Issue #5](https://github.com/Olzhas-KHusain/kezekAI/issues/5).
- Created [Issue #10](https://github.com/Olzhas-KHusain/kezekAI/issues/10) to track the V1 roadmap, owner-intervention log, and design/validation gates.
- Drafted the V1 design and roadmap and created equivalent office-hours, CEO, design, and engineering reviews using installed project skills; these remain unapproved and make no claim of market validation.

### In progress

- Review the V1 roadmap and respond to the blockers in `docs/OPEN_QUESTIONS.md`.
- Confirm the first segment and collect genuine customer evidence before product coding.
- Approve/revise the V1 design and select the stack before implementation.

### Not started

- No application features or production infrastructure have been implemented.
- No customer interviews, demand experiments, or pilot results are recorded yet.
- No third-party APIs have been integrated.
- Planning artifacts have used the `brainstorming`, `frontend-design`, `writing-plans`, and project `booking-rules`, `role-access`, and `status-flow` skills; the product application code and product test harness are not present.
- The V1 design proposal is draft only; owner approval and product-validation evidence are pending.
- The 20 approved upstream skills are installed in the original local checkout but are not all tracked on GitHub `main`; review/integration remains open in [Issue #1](https://github.com/Olzhas-KHusain/kezekAI/issues/1).
- No load tests or deployment evidence exist yet.

## Issue #9 Stage 1 durable graph

- Implemented on `feature/9-orchestrator` for [Issue #9](https://github.com/Olzhas-KHusain/kezekAI/issues/9). See the [approved specification](docs/agents/issue-9-stage-1-durable-graph.md) and [setup and verification commands](tools/orchestrator/README.md).
- `npm test` on Node 26.13.0 and `node --test dist/test/unit.test.js` on Node 24.24.0 each passed 9 tests. `npm run test:integration` on Node 26.13.0 and `node --test dist/test/integration.test.js` on Node 24.24.0 each passed 8 tests with PostgreSQL 17.12. Final runs had zero failures and zero skips. The initial sandboxed registry and loopback requests failed, and initial build and CLI test-harness errors were corrected before the passing runs.
- The process-kill demo completed runs `2427daa5-3e6f-4777-8331-e58d50e1a410` on Node 26 and `56bf2d63-0abe-48ad-adea-65c7b55f83b6` on Node 24. Both local audit traces recorded lease recovery at event 16, one QA repair at event 23, and completion with the second synthetic candidate at event 29. Each trace recorded 9 attempts, 2,500 simulated tokens, and $0.025 simulated cost. These figures come from the mock budget ledger.
- Applied the final migration with `psql -X -v ON_ERROR_STOP=1` to a fresh disposable local database and verified all five tables. `docker port kezekai-issue9-postgres-1 5432/tcp` reported `127.0.0.1:55439`. Integration tests verified runtime privilege restrictions, stale-worker fencing, and rollback. `npm audit --audit-level=high` reported zero known dependency vulnerabilities.
- Execution in this stage used deterministic mocks and a local database only. Real agent usage, product features, release automation, and deployment evidence remain outside Stage 1.

### Stage 1 QA remediation (2026-12-14)

- Fixed the reported budget-policy, credential isolation, escalation, Unicode, interrupted-run, and whitespace findings on `feature/9-orchestrator`. The [Stage 1 implementation and operator guide](tools/orchestrator/README.md) records the hardened local bootstrap and fresh-volume setup.
- Node 24.24.0 ran `npm test` with 10 passes and `npm run test:integration` twice against the same PostgreSQL 17.12 test database, with 18 passes per run and zero failures or skips. Regressions exercised denied policy writes and cross-database logins, setup-environment isolation, all four execution budgets independently, denial after one operator retry, Architect clarification, and invalid Unicode.
- Applied `001_durable_graph.sql` with `psql -X -v ON_ERROR_STOP=1` to both databases in a new Compose project. PostgreSQL rejected a changed token limit even under the setup identity. The local instance reported `127.0.0.1:55439` and kept the previous test volume intact.
- Restart demos `8150c0f6-7c72-4c7e-81ef-87ee70672515` and `bec41829-a26a-4f98-95e2-ad39ea85b1ce` recovered a worker killed after its Developer claim. Both ignored a separate expired lease, recorded recovery at event 16, one repair at event 23, and completion at event 29. Each recorded 9 attempts, 2,500 simulated tokens, and $0.025 simulated cost. No provider calls were made.
- `npm audit --audit-level=low` reported zero known vulnerabilities. `git diff --check`, the changed-file whitespace and common secret-pattern scan, launcher shell syntax, and Compose configuration validation passed.

### Stage 1 bootstrap log remediation (2026-12-14)

- Bootstrap now passes runtime passwords only to psql's client-side SCRAM password prompts. PostgreSQL receives verifiers, and both runtime roles are created in one transaction. Repeating bootstrap preserves the original credentials and checks both logins over TCP SCRAM.
- On Node 24.24.0 with a fresh disposable PostgreSQL 17.12 Compose instance, `npm run test:bootstrap` passed all 4 cases. Statement and error logging remained enabled. The tests covered invalid input, a database-side failure after both password writes, successful setup, and repeated setup with original and replacement credentials. The first run revealed a loopback trust rule and a log assertion that expected `ALTER ROLE` instead of the PostgreSQL client’s `ALTER USER`. After correcting the authentication setup and assertion, a final full-log scan found no plaintext disposable runtime passwords and printed only the result.
- Fresh `001_durable_graph.sql` migrations succeeded in both isolated databases. `npm test` passed 10 unit tests and `npm run test:integration` passed 18 integration tests with zero failures or skips. Restart trace `f230c27f-3763-4221-a345-c3279f2c59ae` recovered at event 16, repaired once at event 23, and completed at event 29. It recorded 2,500 simulated tokens and $0.025 simulated cost. No real agent execution was used.
- `npm audit --audit-level=low` reported zero known vulnerabilities. Git and changed-file whitespace checks, the common secret-pattern scan, shell syntax, and Compose validation passed. The disposable PostgreSQL instance was stopped and its evidence retained for independent QA.

### Independent Stage 1 QA approval

- The third-round independent QA and Security Review returned **PASS** for [Issue #9 Stage 1](https://github.com/Olzhas-KHusain/kezekAI/issues/9). The owner reported 32 passing tests, zero failures, zero skips, and no remaining security or functional findings in the reviewed scope. The owner approved committing and pushing Stage 1 to the feature branch.
- The final local verification used Node.js 24.24.0 and PostgreSQL 17.12 with SCRAM. It passed 10 unit, 4 bootstrap log regression, and 18 integration tests with zero failures or skips. Node.js 26.13.0 was also tested during the earlier Stage 1 compatibility pass recorded above.
- The restart and QA repair workflows used deterministic mock agents. The final demo recorded 2,500 simulated tokens and $0.025 simulated cost. There were zero real agent executions, provider tokens, or provider charges.

## Issue #9 Stage 2 fixture implementation

- Implemented the [Stage 2 execution contracts](docs/agents/issue-9-stage-2-real-execution.md) on `feature/9-orchestrator`. Added a read-only GitHub intake adapter, versioned fixture routing, immutable issue and base snapshots, an additive request-budget ledger, and isolated Git tree creation with independent verification. Stage 1 runs retain their existing simulated route and database controls.
- On Node.js 24.24.0 and fresh disposable PostgreSQL 17.12 with SCRAM, migrations 001 and 002 applied to both local databases. The Stage 1 baseline passed all 32 tests using `npm test`, `npm run test:bootstrap`, and `npm run test:integration`. Stage 2 passed 7 unit and 7 database integration tests using `npm run test:stage2` and `npm run test:stage2:integration`. No test failed or was skipped in these final suites.
- Stage 2 fixture run `6d9b4a0a-bf3b-491e-8cc8-309e1c7c97ed` completed after one independent QA repair on Git tree `b28386b19f11d270b906c61f95db180bc52ea849`. The six fake requests recorded 480 **simulated tokens** and $0.00162 **simulated cost**. Recovery tests held unresolved reservations, prevented stale settlement and replay, and rejected direct database writes that would bypass the budget or rewrite settlement evidence.
- Confirmed installed Codex CLI 0.177.3 and its supported options using local help. The matching Linux build passed the loopback Responses probe in a non-root, network-disabled container with no credentials. It sent a schema and produced the expected final output and usage events. The public Issue #9 intake adapter passed an anonymous GET. CLI fixture smoke run `fa59351b-0227-4f66-aec2-2dac8ff69538` then completed with one repair and the same Git tree and simulated usage. The initial smoke attempt stopped at GitHub intake. A clean-environment read and the full retry passed. The dependency audit reported zero known vulnerabilities. The final disposable PostgreSQL log scan verified SCRAM evidence with no plaintext runtime passwords. The test container was stopped with its evidence retained.
- Live execution is disabled. The offline probe did not run generated code or prove the isolation, request-level enforcement, or cancellation behavior of a live gateway. No billable requests, real agent execution, provider tokens, or provider charges occurred. Independent QA and approval of the live prerequisites remain pending.

### Stage 2 independent QA remediation

- The independent review returned **FAIL**. Added three tests that reproduced the findings before the fixes: the runtime role settled an expired request without an audit event, an approved candidate carried a Git-ignored extra file, and a fixture result advanced the run after its deadline.
- PostgreSQL now owns fixture request settlement and its audit write. The function checks the original lease owner, epoch, state version, private capability, and execution and lease deadlines. Tests deny direct writes, forged settlement audits, stale or mismatched leases, and settlement delayed past expiry. Workspace validation compares filesystem contents and modes before and after the edit, including Git-ignored paths. Timeout tests verify escalation and preserve observed elapsed milliseconds separately from the budget charge.
- Applied migrations 001 and the amended 002 to fresh local databases with PostgreSQL 17.12 and SCRAM. On Node.js 24.24.0 all five suites passed with zero failures or skips: `npm test` (10), `npm run test:bootstrap` (4), `npm run test:integration` (18), `npm run test:stage2` (8), and `npm run test:stage2:integration` (12), for 52 total. An intermediate run exposed old permission expectations in the regression harness; the corrected run used runtime-allowed row locks for contention.
- Fixture run `b3f383bc-b208-48f8-9aff-82d5b00d76f8` completed with one repair, 480 simulated tokens, and $0.00162 simulated cost. Stage 1 recovery run `dd5d5a31-fdf2-4e2a-9dec-547ead2197ad` also completed with one repair. Live execution stayed disabled. No real provider or credential was used. Final whitespace and common secret-pattern checks passed, and disposable logs confirmed SCRAM without plaintext runtime passwords. Independent QA is pending.

### Stage 2 long-running recovery regression (2026-12-15)

- The second independent QA review confirmed the previous three fixes and all 52 tests, and identified an elapsed-milliseconds overflow during recovery. Reproduced the old PostgreSQL integer cast failure for a 30-day interval. The recovery query now returns double-precision milliseconds, preserving the numeric audit field. The new regression records at least 2,592,000,000 ms, marks the attempt abandoned, releases its reservation, and schedules a retry while charging the original 30,000 ms reservation.
- Verified on Node.js 24.24.0 and fresh local PostgreSQL 17.12 with SCRAM. All five suites passed with zero failures or skips: `npm test` (10), `npm run test:bootstrap` (4), `npm run test:integration` (18), `npm run test:stage2` (8), and `npm run test:stage2:integration` (13). The 53 tests include the complete 32-test Stage 1 baseline. Live execution stayed disabled. All agent activity and usage were simulated.

### Stage 2 handoff status

- **Developer verification.** All five suites passed on Node.js 24.24.0 and PostgreSQL 17.12 with SCRAM. The final count was **53 passed, zero failures, and zero skips**, including the 32-test Stage 1 baseline.
- **Independent QA.** The latest recovery fix was reviewed. The focused code review identified no new confirmed blockers. Final independent test execution remains incomplete, so the independent QA verdict is pending.
- Live execution remains disabled. The Stage 2 changes await approval on `feature/9-orchestrator`, and Issue #9 remains open.

## Issue #9 evidence policy

Update this file when work is actually completed. Add links to issues, pull requests, commits, reports, and demos where available. Never mark planned work as completed or enter fabricated metrics.

### Historical Stage 2 local archive compatibility (128 MiB)

- Resolved the fixture workspace integration blocker for [Draft PR #46](https://github.com/Olzhas-KHusain/kezekAI/pull/46). At that revision, the pinned archive streamed with a 128 MiB limit and a 15-second transfer deadline, shortened by the attempt deadline. Failed or cancelled transfers stop both children before scratch cleanup. Existing path, manifest, and candidate verification rules still apply. The old 4 MiB buffer failure was reproduced with the new large-archive test before the fix. [Archive compatibility and regression evidence](docs/agents/issue-9-stage-2-archive-compatibility.md)
- On Node.js 24.24.0 and disposable PostgreSQL 17.12 with SCRAM, migrations 001 and 002 applied to both local databases. All five suites passed against a disposable Git snapshot of the integrated tree: `npm test` (10), `npm run test:bootstrap` (4), `npm run test:integration` (18), `npm run test:stage2` (14), and `npm run test:stage2:integration` (13). Total: 59 passed, zero failed, zero skipped. The full 32-test Stage 1 baseline passed, including killed-worker recovery and QA repair.
- The integrated test archive was 116,992,000 bytes. Stage 2 fixture run `2da967ea-6822-4121-82e2-3463ac9d8926` completed after one QA repair and recorded 480 simulated tokens and $0.001620 simulated cost. Live execution stayed disabled. Tests used fake agent and GitHub responses with no real API credentials or billable requests. Independent QA remains pending.

### Stage 2 lease-expiry investigation and historical local test results

- Independent QA returned **FAIL** for [Issue #9](https://github.com/Olzhas-KHusain/kezekAI/issues/9) and [Draft PR #46](https://github.com/Olzhas-KHusain/kezekAI/pull/46) at `2a867f2`. All five suites at that commit passed (59 passed, 0 failed, 0 skipped). A separate simulation showed that `Store.finishAttempt()` could commit a blocked Stage 2 finalization after its lease expired. The specification assigns the outcome to lease recovery. [Stage 2 execution contract](docs/agents/issue-9-stage-2-real-execution.md)
- **RED verified.** On isolated PostgreSQL 17.12, the new regression held a database row lock until the original lease expired. Against the original implementation, `Store.finish()` returned `true` where the test expected `false` (0 passed, 1 failed, 0 skipped).
- The working-tree change rechecks the original lease before sending `COMMIT`. It rolls back finalization and leaves the attempt for recovery when that query observes expiry. [Implementation](tools/orchestrator/src/store.ts) · [Regression](tools/orchestrator/test/stage2-integration.test.ts)
- **Targeted GREEN verified.** On Node.js 24.24.0 and isolated PostgreSQL 17.12 with SCRAM, `npm run build` passed and `npm run test:bootstrap` passed all 4 tests. Migrations `001_durable_graph.sql` and `002_stage2_execution.sql` applied to both local databases. The command `node --test --test-name-pattern='lease expiry during blocked finalization' dist/test/stage2-integration.test.js` passed (1 passed, 0 failed, 0 skipped) with the same assertions. It verified rollback of the blocked finalization and subsequent recovery of the attempt.
- The historical targeted harness recorded removal of its dedicated Docker container, volume, and network. It used simulated fixtures and temporary local database credentials, with live execution disabled.
- **Historical full-suite run (2026-12-15).** On Node.js 26.13.0 and disposable PostgreSQL 17.12 with SCRAM, both migrations applied successfully to both local databases. All five suites passed: `npm test` (10), `npm run test:bootstrap` (4), `npm run test:integration` (18), `npm run test:stage2` (14), and `npm run test:stage2:integration` (14). Total: **60 passed, 0 failed, 0 skipped**.
- The complete Stage 1 baseline and the new lease-expiry regression passed. The Stage 2 fixture run completed after one QA repair with 480 simulated tokens and $0.001620 simulated cost. Live execution remained disabled.
- The historical full-suite notes report that the container was stopped and temporary credential variables were unset. Those notes give conflicting accounts of volume retention and removal. Cleanup of that historical full-suite project is unverified in this review.
- **Pending:** Repeat independent QA and verify compatibility with current main. PR #46 remains a draft and Issue #9 remains open.

### Open Stage 2 lease-expiry finding

- The historical row-lock regression covers expiry before the final application query. At `8afdb7b`, the application sent that query and `COMMIT` separately. The original lease can expire after the query and before PostgreSQL makes the transition durable. This case remains unresolved under the existing Stage 2 acceptance requirements. The blocked-outcome execution-deadline repair and its local tests do not resolve this finding or establish an overall Stage 2 QA pass. [Stage 2 execution contract](docs/agents/issue-9-stage-2-real-execution.md)

### Stage 2 blocked-outcome execution-deadline repair

- Local verification used Homebrew Node.js 24.24.0 and a fresh disposable PostgreSQL 17.12 Compose project with SCRAM. Migrations `001_durable_graph.sql` and `002_stage2_execution.sql` applied to both local databases. All executed workflows used deterministic fixtures and live execution stayed disabled.
- **RED:** After `npm run build`, `node --test --test-name-pattern='blocked finalization (that crosses the execution deadline|within the execution deadline)' dist/test/stage2-integration.test.js` reported 1 passed, 1 failed, 0 skipped. Once the blocked finalization reached the budget lock, the test waited until the execution deadline passed while the lease was still valid. The original code committed `fixture_adapter_error` where the test expected `fixture_timeout`. The earlier harness attempts exposed a TypeScript annotation error and a stale lock-observation query. The recorded RED is from the corrected harness.
- **Targeted GREEN:** The same build and test command passed both cases with zero failures or skips. The late block rolled back and recorded exactly one timeout escalation with its time charge capped at the reservation. The in-time block kept its original reason.
- **Full local suite results:** `npm test` (10), `npm run test:bootstrap` (4), `npm run test:integration` (18), `npm run test:stage2` (14), and `npm run test:stage2:integration` (16). Total: **62 passed, 0 failed, 0 skipped**, including the complete 32-test Stage 1 baseline. The wrapper exited 1 because its summary filter expected TAP output. The captured Node test summaries were checked directly. The Stage 2 fixture run `7b91b67e-45ff-4b6f-83fa-1b6e67b27033` completed one QA repair with 480 simulated tokens and $0.001620 simulated cost.
- Compose reported removal of the new project’s container, network, and volume. Port 55439 was confirmed free before startup and after cleanup. The open lease-expiry finding still blocks overall Stage 2 QA.

### Stage 2 fixture worker lease check at PostgreSQL pre-commit

- Added migration `003_stage2_precommit_lease.sql` for Stage 2 worker finalization and mapped its lease rejection to the existing stale-finish result. The guard uses the lease deadline from before release and leaves abandonment to recovery. The original lease and execution-deadline rules are unchanged. [Issue #9](https://github.com/Olzhas-KHusain/kezekAI/issues/9) · [Migration](tools/orchestrator/migrations/003_stage2_precommit_lease.sql)
- **RED on Node.js 24.24.0 and PostgreSQL 17.12 with SCRAM.** After `npm run build`, `node --test --test-name-pattern='lease expiry before COMMIT' dist/test/stage2-integration.test.js` reported **0 passed, 2 failed, 0 skipped** against the `8afdb7b` implementation with migrations 001 and 002. Both fixture cases held `COMMIT` until the database clock reached lease expiry. `Store.finish()` returned `true` where each expected `false`.
- **GREEN on the same versions.** After applying migration 003 and rebuilding, the same command reported **2 passed, 0 failed, 0 skipped**. Both cases verified rollback of the proposed completion, including its attempt, checkpoint, budget, request and audit effects. Recovery charged the reservation once. It scheduled a retry for the attempt without a dispatch and retained the in-flight request's reservation as unknown while escalating without replay. [Regression tests](tools/orchestrator/test/stage2-integration.test.ts)
- **Full local verification on Node.js 24.24.0 and PostgreSQL 17.12 with SCRAM.** Migrations 001, 002, and 003 applied to both disposable databases. All five suites passed. `npm test` (10), `npm run test:bootstrap` (4), `npm run test:integration` (18), `npm run test:stage2` (14), and `npm run test:stage2:integration` (18) yielded **64 passed, 0 failed, 0 skipped**. The 32-test Stage 1 baseline included killed-worker recovery and one simulated QA repair. Stage 2 fixture run `6b9a3389-5b80-4be9-baf9-37d86cffaacb` completed after one QA repair with 480 simulated tokens and $0.001620 simulated cost.
- **Cleanup verified.** Docker Compose confirmed removal of the container, network, and volume for both the RED and GREEN projects. TCP port 55439 was free after each run. Verification used only local fixtures and the cached PostgreSQL image.
- **Remaining limits.** The deferred guard closes the fixture worker's gap between its final query and PostgreSQL pre-commit. WAL flush can occur after the check, and direct SQL can force deferred constraints to fire early. The application execution-deadline check still precedes commit. Direct runtime request settlement can also pass the function's final check and then commit after expiry in an explicit transaction. The wall-clock durability requirement and overall Stage 2 acceptance remain open. [Stage 2 contract and implementation limits](docs/agents/issue-9-stage-2-real-execution.md#current-fixture-lease-verification-limits)


### Issue #9 — Archive ceiling revision (2026-12-16)

- After integration with main at `7160354`, the repository archive reached 143,339,520 bytes (136.70 MiB), exceeding the original 128 MiB ceiling.
- Increased the local fixture archive ceiling to 256 MiB with contributor approval. The 15-second timeout, attempt deadline, scope validation and scratch cleanup remain unchanged.
- TDD regression: the identical 140 MiB multipart fixture produced RED (0/1 passed) at 128 MiB and GREEN (1/1 passed) at 256 MiB.
- Full local verification on Node.js 24.24.0 and disposable PostgreSQL 17 with SCRAM: `npm test` (10), `npm run test:bootstrap` (4), `npm run test:integration` (18), `npm run test:stage2` (14), `npm run test:stage2:integration` (18). Total: **64 passed, 0 failed, 0 skipped**.
- Tests used the pinned Git tree at `4f2db3a` and compiled working-tree implementation changes.
- Stage 1 run `74d2731b-5694-465e-bff2-f0ad45b6acf8` demonstrated worker recovery and simulated QA repair.
- Stage 2 run `1feebee6-0234-42fa-8018-7aed77b2d4a6` completed one simulated QA repair with 480 simulated tokens and $0.001620 simulated cost.
- Removed the disposable test Docker resources and released port 55439.
- Applied `systematic-debugging` to reproduce and investigate the archive failure, `tdd` for matching RED/GREEN regression evidence, `verification-before-completion` for local test verification, and `code-review` for two independent static reviews.
- Initial Standards and Spec reviews returned FAIL due to outdated documentation. Updated the execution contract and compatibility record. Repeat review is pending.
- Remaining limitations: premature stream closure for a single synthetic 140 MiB file, incomplete exact-boundary coverage, existing lease and settlement durability gaps, and disabled live execution.
- Evidence: [Archive compatibility record](docs/agents/issue-9-stage-2-archive-compatibility.md) and [Stage 2 execution contract](docs/agents/issue-9-stage-2-real-execution.md).
- [Issue #9](https://github.com/Olzhas-KHusain/kezekAI/issues/9) remains open. [PR #46](https://github.com/Olzhas-KHusain/kezekAI/pull/46) remains a draft.


### Final independent archive revision review (2026-12-16)

- Standards Review: **PASS**.
- Spec Review: **PASS**.
- Blocking findings: none.
- Both independent static reviews covered all five modified files against baseline `4f2db3a`.
- Confirmed consistency between the 256 MiB implementation and execution contract.
- Historical 128 MiB and 59-test evidence is distinguished from the current 256 MiB and 64-test evidence.
- All 12 checked relative documentation links resolved.
- `git diff --check` passed.
- Reviewers did not independently rerun the reported 64 local tests.
- Non-blocking findings: exact-boundary coverage, single-file premature stream closure, minor test-helper duplication, RED/GREEN command documentation, and historical QA wording.
- Overall Stage 2 acceptance remains open. Live execution, remote PR creation and deployment remain unverified.
## 2026-12-16 · Offline Deployment Context · Issue #115

- Добавлен автономный прототип deployment_context.py для обработки синтетических метаданных ревизий. Отчёт содержит предыдущий и текущий SHA, количество изменённых файлов, статус доступности и фиксированные признаки local_fixture и live_verified=False.
- Проверяются отсутствующие поля, некорректные SHA, пустые и повторяющиеся имена файлов, противоречивые ревизии. После ревью добавлено отклонение NUL-символов и подклассов str в именах файлов.
- Первоначальный полный прогон: 34/34 тестов. Независимое ревью: Standards FAIL из-за отсутствия записи в PROGRESS.md, Spec PASS.
- После рефакторинга тестов: 34/34. Два дополнительных регрессионных теста до исправления: 15 тестов, один failure и один error.
- После исправления: python3.12 -B -m unittest discover -s k8s/observability/tests -v — 36/36 тестов, 0 ошибок, провалов и пропусков (0.025 сек).
- brainstorming использован для выбора офлайн-архитектуры, writing-plans для подготовки плана, tdd для проверки RED/GREEN, code-review для независимой проверки Standards и Spec, verification-before-completion для полного локального прогона.
- Ограничения: только синтетические метаданные. Реальная история деплоев, интеграция с responder, AI и Telegram не проверялись. Runtime responder, Kubernetes, CI/CD и рабочие окружения не изменялись.
- Issue: https://github.com/Olzhas-KHusain/kezekAI/issues/115


### Issue #115 — Final review follow-up

- Second independent review: Standards FAIL, Spec FAIL.
- The initial NUL test checked an escaped literal instead of an actual NUL character.
- Corrected regression RED: 15 tests, one failure.
- Corrected validator GREEN: 36/36 tests passed in 0.025 seconds.
- QA evidence: [QA Report](docs/qa/oncall-deployment-context.md)
- Final independent review and CI remain pending.


### Issue #115 - Strict type validation follow-up

- Additional review findings addressed through strict built-in type validation.

- RED: 18 test methods, four assertion failures.

- GREEN: 39/39 tests passed in 0.026 seconds.

- Deployment context: 18/18; existing responder: 21/21.

- Evidence: [QA Report](docs/qa/oncall-deployment-context.md)

- Final independent review and CI remain pending.


### Issue #115 - Final review

- Standards PASS; Spec PASS.
- Zero blocking findings.
- Final regression: 39/39 passed.
- Evidence: [QA Report](docs/qa/oncall-deployment-context.md)
- CI remains pending.
## 16 декабря 2026 — локальный Mobile Text-to-Dev · Issue #76

- В `feature/76-mobile-pipeline` добавлен локальный CLI на Python 3.12 для JSON-снимка заявки с меткой `phone-triggered`. Он проверяет поля и связь с задачей, выдаёт вопросы для уточнения и запускает симуляцию PM → Dev → QA после явного подтверждения SHA-256 проверенного снимка. Отчёт содержит ссылку на Issue, статусы и симулированные расходы. [Инструкция и результаты](docs/agents/mobile-text-to-dev.md) · [Issue #76](https://github.com/Olzhas-KHusain/kezekAI/issues/76) · [Связанная задача #9](https://github.com/Olzhas-KHusain/kezekAI/issues/9).
- Проверка на Python 3.12.6: `python3 -m unittest discover -s tools/mobile_intake/tests -p 'test_*.py' -v` — 7 тестов прошли, код 0. На синтетической заявке `760001` проверены `validate` (код 0, ожидание одобрения), `run` без одобрения (код 4, все этапы пропущены) и `run --approve-digest` (код 0, симуляция трёх этапов, 6000 симулированных микродолларов). Точные команды приведены в инструкции.
- Скиллы: brainstorming помог выбрать ручную передачу из GitHub в отдельный офлайн-инструмент. Writing-plans зафиксировал контракт CLI, объём работ и критерии приёмки. Tdd использован для тестов через публичный CLI с циклами red–green для валидации, уточнения и одобрения. Verification-before-completion применён для повторного запуска тестов, демонстрационных команд и проверки Git diff перед отчётом.
- Первый локальный прогон использовал синтетическую заявку `760001`. Демонстрация с физического телефона завершена позже на Issue #81 и описана в следующей записи. Полная цепочка до dev-выкладки остаётся отдельным требованием курса.


## 16 декабря 2026 — демонстрация с физического телефона · Issues #76 и #81

- **Демонстрация завершена.** С физического телефона создана задача с метками `ai-agent`, `feature`, `phone-triggered` и ссылкой на #76. Три обезличенных снимка показывают форму, метки и созданную задачу. Исходники хранятся локально и исключены правилами Git. [Issue #81](https://github.com/Olzhas-KHusain/kezekAI/issues/81) · [Снимки](docs/agents/mobile-text-to-dev.md#issue-81-physical-phone-evidence).
- Заявка вручную перенесена в [локальный JSON-снимок](tools/mobile_intake/fixtures/issue-81.json). `validate` завершился с кодом 0, `run` без одобрения — с кодом 4. После явного одобрения SHA-256 локальный запуск завершился с кодом 0 и записал [фактический JSON-отчёт симуляции](docs/agents/evidence/mobile-pipeline/issue-81-report.json). PM, Dev и QA — симуляция. Итоговая симулированная стоимость — 6000 микродолларов.
- Повторный запуск `python3 -m unittest discover -s tools/mobile_intake/tests -p 'test_*.py' -v` на Python 3.12.6 — 7 тестов прошли, код 0. Скилл verification-before-completion применён для сверки отчёта, результатов тестов, исходных снимков и Git diff. Демонстрация подтверждает ручной путь от телефона до локальной симуляции. Выкладка в dev остаётся отдельным требованием курса.
- После независимой QA-проверки #76 расширена маска на снимке созданной задачи. Все три PNG-копии проверены на отсутствие встроенных метаданных. SHA-256 исходников совпали со значениями до правки. Повторная проверка дала 7 из 7 пройденных тестов, код 0. Команда `git diff --check` завершилась с кодом 0 без вывода. Семь новых текстовых файлов проверены отдельно, замечаний по пробельным символам нет. [Команды и результаты](docs/agents/mobile-text-to-dev.md#issue-76-qa-repair-verification).

## 2026-12-16 - Mobile and Orchestrator contract review (Issue #76)

- Reviewed the Mobile Intake contract against Orchestrator PR #46, commit e5ceb769efb8b24195b0e8f4b956ec6ddbeed13b.
- Documented field mapping, approval boundaries and required label differences.
- The saved Issue #81 snapshot has phone-triggered but lacks the required orchestrator label.
- Runtime integration is not implemented; DEV deployment through this pipeline remains unverified.
- No application code, execution policies, GitHub labels or deployment environments were changed.
- [Integration contract](docs/agents/mobile-text-to-dev.md#orchestrator-integration-contract).
## 16.12.2026 — Final Development Summary ([Issue #106](https://github.com/Olzhas-KHusain/kezekAI/issues/106))

- Updated presentation/dev-info.md with architecture, Skills, Orchestrator, Mobile Text-to-Dev and AI On-Call evidence.
- Evidence: [PR #46](https://github.com/Olzhas-KHusain/kezekAI/pull/46), [PR #66](https://github.com/Olzhas-KHusain/kezekAI/pull/66), [PR #74](https://github.com/Olzhas-KHusain/kezekAI/pull/74), [PR #85](https://github.com/Olzhas-KHusain/kezekAI/pull/85).
- Recorded local verification results: Orchestrator 64/64, On-Call 21/21, Mobile Intake 7/7; 92 tests across separate branches.
- Skills audit: 19 external skills, 87 upstream files, 10 documented usage records.
- GitHub verification: 8/8 CI checks successful; all four PRs open and mergeable, PR #46 remains draft.
- Current document: 127 lines, 636 words (wc -lw presentation/dev-info.md). Final manual TextEdit preview confirmed 3 A4 portrait pages.
- Open PR results are distinguished from merged functionality. Fixture execution, simulated costs and unverified live integrations are explicitly documented.
- Documentation-only change; no application code, infrastructure or production changes.
- brainstorming: compared append-only and compact rewrite approaches; user approved the rewrite.
- verification-before-completion: checked PR status, CI results, document size and print preview.
- code-review: independent Standards and Spec review identified three blockers; documentation revised to address them.
- Initial review: git diff --check 2731acd exited 0 without diagnostics.
- Repeat reviews confirmed the PostgreSQL constraint and mobile snapshot approval descriptions.
- CI evidence checked using gh pr checks for PRs #46, #66, #74 and #85: 8 successful checks, 0 failures.
- PR status verification command: for pr in 46 66 74 85; do gh pr view "$pr" --json number,state,isDraft,mergeable,mergeStateStatus,reviewDecision,headRefOid; gh pr checks "$pr"; done
- Results: all four PRs OPEN and MERGEABLE; PR #46 draft; 8 successful CI checks, 0 failures, 0 pending.
- git diff --name-status 2731acd: only PROGRESS.md and presentation/dev-info.md modified.
- git ls-files --others --exclude-standard: no untracked files.
- git diff --check 2731acd: exit 0, no diagnostics.
- Final independent read-only review: Standards PASS; Spec PASS; no material blockers.
- Application tests were not rerun because the change is documentation-only.

### 2026-12-16 — Final development summary update (Refs #106)

- Resolved PROGRESS.md merge conflict, preserving both branches' records.
- Updated dev-info.md with 19 verified external skills and 11 usage records.
- Added Deployment Context evidence from PR #123.
- Recorded 110 passed local tests across separate test suites.
- Confirmed 12/12 CI checks on previously published PR revisions.
- Live AI integrations and automatic DEV deployment remain unverified.
## 17.12.2026 · [Issue #136](https://github.com/Olzhas-KHusain/kezekAI/issues/136) · Обратная связь

- [Аудит, каналы и triage](docs/product/user-feedback.md), форма ru/kk/en, POST /feedback, [закрытый журнал и 8 метрик](docs/product/feedback-log.md), миграция 021_feedback. Аналитика #130 используется для разделения когорт.
- [Команды, результаты и ограничения](docs/product/feedback-loop-results.md). Backend 151 passed, включая 7 целевых и контрактных проверок. Один Alembic head, локальное обновление PostgreSQL, typegen, typecheck и build прошли. Playwright 1/1 для формы, 23 passed и 6 failed в полном наборе. Шесть отказов селектора воспроизведены на 44c787e.
- На момент commit AC1–AC8 и AC10–AC11 DONE, AC9 PARTIAL (R01/R02 без подтверждённой цепочки до улучшения), AC12 ожидает связанного [PR ветки](https://github.com/Olzhas-KHusain/kezekAI/pulls?q=head%3A136-fast-user-feedback-loops). Production и удовлетворённость пользователей не измерялись.
- Навыки brainstorming и frontend-design применены для выбора формы в кабинете, role-access для границ доступа, tdd для API и SQL, webapp-testing для браузерного повтора, systematic-debugging для разделения когорт и сравнения с базой. Code-review выявил пробелы в валидации и обработке информационных отзывов. Verification-before-completion применён для повторных прогонов после исправлений.

## 15 декабря 2026 — аудит и применение Agent Skills (#1)

Ветка: `feature/1-agent-skills`.

### Provenance and licenses

- Проверены 15 external skills из 20 установленных.
- Подтверждено соответствие 47 файлов upstream Git revisions.
- В `skills-lock.json` добавлены источники, matching revisions, лицензии и upstream paths.
- Сохранены оригинальные тексты лицензий Agent Browser, Superpowers и Matt Pocock Skills.
- Восстановлены executable permissions четырёх upstream-скриптов.
- Обновлён `docs/agents/SKILLS_INVENTORY.md`.

### Actual skill usage

Задокументировано применение 10 external skills:
7 исторических записей проекта и 3 новых практических применения.

- `code-review`: независимые Standards и Spec reviews двумя параллельными Codex sub-agents.
- `codebase-design`: архитектурный анализ и сравнение трёх вариантов интерфейса независимыми агентами.
- `agent-browser`: smoke testing публичного интерфейса production-сайта KezekAI.

Дополнительно проведён анализ с помощью `domain-modeling`.
Подготовлен черновик glossary из 15 терминов.
Окончательные доменные решения остаются открытыми.

### Browser QA

Agent Browser CLI 0.45.1, Chrome 159.0.8154.59.

- 15 scoped smoke checks — PASS.
- Проверены поиск, выбор города и категории, пустой результат и навигация.
- Проверено мобильное отображение в эмуляции iPhone 14.
- Viewport: 390 px; document width: 390 px.
- Horizontal overflow: false.
- Сохранены три QA-скриншота.

Авторизация, реальные бронирования и платежи не выполнялись.
Поиск с непустыми результатами не подтверждён.

### Verification

Команда: `python3 docs/agents/evidence/verify-skills.py`

Результат:

- Verified external skills: 15
- Verified files: 47
- ALL CHECKS PASSED

### Evidence

- [Skills Inventory](docs/agents/SKILLS_INVENTORY.md)
- [Code Review Report](docs/agents/evidence/issue-1-code-review.md)
- [Codebase Design Report](docs/agents/evidence/issue-1-codebase-design.md)
- [Domain Modeling Report](docs/agents/evidence/issue-1-domain-modeling.md)
- [Proposed Glossary](docs/agents/evidence/proposed-glossary.md)
- [Agent Browser QA Report](docs/agents/evidence/issue-1-agent-browser.md)
- [Reproducible Verification](docs/agents/evidence/VERIFICATION.md)

### Remaining limitations

- Provenance verification пяти остальных external skills не завершена.
- Семь исторических применений не воспроизводились повторно.
- Отсутствует зависимость `grilling`.
- Некоторые категории skills из первоначального Issue #1 отсутствуют.
- Полное соответствие лицензионным требованиям отдельно не подтверждено.
- Issue #1 остаётся открытым до выполнения оставшихся критериев.



## 16 декабря 2026 — расширенная проверка Agent Skills (#1)

- Verified four additional external skills against pinned upstream revisions.
- Total: 19 external skills and 87 files verified.
- Restored 11 additional executable permissions.
- Independently verified the bundled Vercel guidelines reference.
- Updated skills-lock.json, inventory and verification evidence.
- Recorded four project-reported gstack V2 reviews.
- Verification: python3 -B docs/agents/evidence/verify-skills.py — ALL CHECKS PASSED.
- Remaining: grilling dependency, thematic skill coverage, Vercel wrapper provenance and runtime verification.
- Evidence: docs/agents/SKILLS_INVENTORY.md and docs/agents/evidence/VERIFICATION.md.

## 2026-12-16 — Issue #1: Thematic Skills Candidate Audit

- Confirmed existing Playwright and Frontend Design coverage.
- Identified candidates for all eight remaining thematic categories.
- Recorded four upstream commit SHAs.
- Estimated candidate footprint: 112 files, 473388 bytes.
- Retrieved MIT license texts from three upstream repositories.
- Documented outstanding Vercel license notice requirements.
- Added docs/agents/SKILLS_CANDIDATE_AUDIT.md.
- Existing verification remains: 19 external skills, 87 files,
  and 10 documented usage records.
- No new skills installed or external scripts executed.
- Full review, approval, integration and usage verification remain pending.

## Issue #1 — Research skill usage (2026-12-16)

- Applied the research skill using a fresh background agent.
- Investigated OpenTelemetry incident diagnosis using primary documentation and pinned repository source.
- Recorded findings in [Research Report](docs/agents/evidence/issue-1-research.md).
- The research report records 21 passing offline responder tests with synthetic fixtures.
- External skills with documented usage evidence: 11 of 19 provenance-verified skills.
- Live AI diagnosis, deployment and alert delivery remain unverified.
