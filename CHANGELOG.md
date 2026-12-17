# Changelog

Все даты — по Алматы (UTC+5). Записи описывают только то, что действительно влито в `main`. Ссылки ведут на Issues и коммиты GitHub.

## 2.3.0 — 17.12.2026

Личный чат между пользователями.

### Добавлено

- Личный чат между любыми активными пользователями: поиск людей, диалоги, непрочитанные и прочитанные сообщения; уведомление в Telegram только с именем отправителя, без текста сообщения. ([#131](https://github.com/Olzhas-KHusain/kezekAI/issues/131))
- История записей и полученных услуг для клиента; история клиентов для бизнеса с агрегированными визитами, суммами и раскрываемой историей записей. ([#133](https://github.com/Olzhas-KHusain/kezekAI/issues/133))
- Профили клиентов с фото, описанием, городом, контактами, настройкой видимости, редактированием в кабинете и публичной страницей `/client/{id}`. ([#135](https://github.com/Olzhas-KHusain/kezekAI/issues/135))

## 2.2.0 — 16.12.2026

Языки, тёмная тема, профиль компании, сброс и показ пароля, ранний перенос записи, Resend и живой 2GIS.

### Добавлено

- Три языка интерфейса ru/kk/en, тёмная тема, новый логотип и перевод категорий, городов и областей. ([#84](https://github.com/Olzhas-KHusain/kezekAI/issues/84), [#87](https://github.com/Olzhas-KHusain/kezekAI/issues/87), [#95](https://github.com/Olzhas-KHusain/kezekAI/issues/95), [#97](https://github.com/Olzhas-KHusain/kezekAI/issues/97))
- Публичная страница компании `/company/{slug}` с фото, описанием, контактами, ссылками и часами работы. ([#92](https://github.com/Olzhas-KHusain/kezekAI/issues/92))
- Сброс пароля кодом через Telegram-бота и смена пароля в кабинете; показ пароля по кнопке во всех полях пароля. ([#93](https://github.com/Olzhas-KHusain/kezekAI/issues/93), [#104](https://github.com/Olzhas-KHusain/kezekAI/issues/104))
- Ранний перенос: ожидание более раннего времени и предложение при освобождении слота у того же сотрудника; уведомления в Telegram и на почту. ([#107](https://github.com/Olzhas-KHusain/kezekAI/issues/107))
- Resend как третий внешний API: письма о записи через очередь `email_deliveries` и worker. Ключ добавлен в секреты prod/dev; домен `kezekai.kz` подтверждён, живая отправка проверена 16.12.2026 (Resend HTTP 200). ([#111](https://github.com/Olzhas-KHusain/kezekAI/issues/111))
- Работающий 2GIS Catalog API для определения города с локальным fallback; dev-окружение обновляется из `main`. ([#60](https://github.com/Olzhas-KHusain/kezekAI/issues/60))

### Исправлено

- Аудит документации: README, SPEC, PLAN и инструкция по интеграциям приведены к текущему состоянию; предложения раннего переноса скрываются для прошедших записей. ([#113](https://github.com/Olzhas-KHusain/kezekAI/issues/113))
- Resend API: явный `User-Agent: KezekAI-email/1.0` в worker и тестовом workflow — Cloudflare отклонял прежний User-Agent с `403 error code 1010`. Добавлен ручной workflow `Resend test`. ([#116](https://github.com/Olzhas-KHusain/kezekAI/issues/116))
- Ранний перенос записи пересчитывает и письмо-напоминание в `email_deliveries` на новое время. ([#120](https://github.com/Olzhas-KHusain/kezekAI/issues/120))

## 2.1.0 — 15.12.2026

Оплата записи через Freedom Pay и исправление CORS preflight после включения OpenTelemetry.

### Добавлено

- Оплата до подтверждения: режимы «без онлайн-оплаты», полная оплата и предоплата не выше базовой цены; удержание слота 15 минут; запрет подтверждения неоплаченной заявки; отсутствие автоматических возвратов. ([#24](https://github.com/Olzhas-KHusain/kezekAI/issues/24), [PR #35](https://github.com/Olzhas-KHusain/kezekAI/pull/35))
- Merchant ID и секрет Freedom Pay хранятся для каждого заведения; секрет шифруется `PAYMENTS_ENCRYPTION_KEY`, не возвращается и не логируется. Результат приходит подписанным form POST. ([#24](https://github.com/Olzhas-KHusain/kezekAI/issues/24))
- Тестовый симулятор оплаты включается только при `APP_ENV=test` и `PAYMENTS_FAKE=1`; живой провайдер не проверялся. ([#24](https://github.com/Olzhas-KHusain/kezekAI/issues/24))
- Определение города в публичном каталоге через 2GIS Catalog API (`GET /api/v1/public/geocode`) с прежним локальным fallback; без ключа и при ошибке провайдера возвращается `city_id: null`. На момент PR живой 2GIS не проверялся; проверен 15.12.2026 после получения ключа. ([#36](https://github.com/Olzhas-KHusain/kezekAI/issues/36), [PR #38](https://github.com/Olzhas-KHusain/kezekAI/pull/38))
- В k3s добавлены Deployment `whatsapp-worker` (по умолчанию 0 реплик), необязательный Secret `integrations` и сетевое правило для PostgreSQL. Живая доставка WhatsApp не проверялась. ([#37](https://github.com/Olzhas-KHusain/kezekAI/issues/37), [PR #38](https://github.com/Olzhas-KHusain/kezekAI/pull/38))
- Перед выкладкой `scripts/deploy-k3s.sh` снимает и проверяет `pg_dump -Fc`; дамп с контрольной суммой хранится на сервере в `/var/backups/kezekai`. ([#41](https://github.com/Olzhas-KHusain/kezekAI/issues/41), [PR #42](https://github.com/Olzhas-KHusain/kezekAI/pull/42))
- Telegram становится основным каналом уведомлений: подписка по одноразовому коду и ссылке `/start`, отписка `/stop`, очередь доставок и напоминаний, worker на long polling без публичного webhook и шаблонов. WhatsApp остаётся необязательным. Живая проверка на локальном стенде с @kezekAI_bot прошла. ([#70](https://github.com/Olzhas-KHusain/kezekAI/issues/70), [PR #73](https://github.com/Olzhas-KHusain/kezekAI/pull/73))

### Исправлено

- CORS preflight `OPTIONS` больше не возвращает 500: OpenTelemetry обновлён до `0.67b1` / `1.46.1`, добавлен регрессионный тест. ([#33](https://github.com/Olzhas-KHusain/kezekAI/issues/33), [PR #34](https://github.com/Olzhas-KHusain/kezekAI/pull/34))
- API снова запускается при заданном `OTEL_EXPORTER_OTLP_ENDPOINT`: исправлен импорт `LoggingHandler`, добавлен `greenlet`; пустой `PAYMENTS_FAKE=` трактуется как `false`. ([#39](https://github.com/Olzhas-KHusain/kezekAI/issues/39), [PR #40](https://github.com/Olzhas-KHusain/kezekAI/pull/40))
- Публичный каталог сбрасывает несуществующий сохранённый город вместо запроса с `city_id`, который возвращал 422. ([#43](https://github.com/Olzhas-KHusain/kezekAI/issues/43), [PR #44](https://github.com/Olzhas-KHusain/kezekAI/pull/44))
- Ссылка «Добавить бизнес» показывается только гостям; вошедшему пользователю каталог показывает ссылку в личный кабинет. ([#43](https://github.com/Olzhas-KHusain/kezekAI/issues/43), [PR #44](https://github.com/Olzhas-KHusain/kezekAI/pull/44))
- 2GIS geocode: локаль `ru_KZ` вместо `ru`, который провайдер отклоняет с `400`, и чтение элементов из `result.items`. С живым ключом Алматы, Астана и Шымкент возвращают `city_id` 2, 1 и 3. ([#58](https://github.com/Olzhas-KHusain/kezekAI/issues/58), [PR #59](https://github.com/Olzhas-KHusain/kezekAI/pull/59); [#60](https://github.com/Olzhas-KHusain/kezekAI/issues/60), [PR #61](https://github.com/Olzhas-KHusain/kezekAI/pull/61))
- Выкладка рендерит kustomize-overlay, подставляет digest сборки и применяет манифесты до патча образа. Без этого `secretRef integrations` и `whatsapp-worker` никогда не попадали в кластер. ([#62](https://github.com/Olzhas-KHusain/kezekAI/issues/62), [PR #63](https://github.com/Olzhas-KHusain/kezekAI/pull/63))

### Инфраструктура

- Добавлен workflow `Cluster report`: read-only отчёт о подах, CPU, памяти и throttling из Prometheus без входа в Grafana. ([#52](https://github.com/Olzhas-KHusain/kezekAI/issues/52))
- Добавлен workflow `Integrations secret`: применяет Secret `integrations` из GitHub Environment secrets через SSH, без значений в аргументах и логах. ([#48](https://github.com/Olzhas-KHusain/kezekAI/issues/48))
- В k3s добавлен Deployment `telegram-worker` (по умолчанию 0 реплик); workflow `Integrations secret` получил поле `start_telegram_worker` и секреты `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_USERNAME`. ([#70](https://github.com/Olzhas-KHusain/kezekAI/issues/70), [PR #73](https://github.com/Olzhas-KHusain/kezekAI/pull/73))
- Добавлены k6-сценарии `smoke`, `load`, `stress`, `spike`, `soak` и workflow, который может запускать их только против dev. Методика, лимиты и результаты — в [docs/load-testing](docs/load-testing/README.md). ([#32](https://github.com/Olzhas-KHusain/kezekAI/issues/32), [PR #45](https://github.com/Olzhas-KHusain/kezekAI/pull/45))

## 2.0.0 — 14.12.2026

Публичный каталог, подготовка к рабочему домену, WhatsApp и справочник городов владельца.

### Добавлено

- Публичный каталог `/`: поиск по услуге и заведению, 10 фиксированных категорий, фильтр города, пагинация по 24 услуги. Кабинет перенесён на `/account`. ([#18](https://github.com/Olzhas-KHusain/kezekAI/issues/18), [046d8ff](https://github.com/Olzhas-KHusain/kezekAI/commit/046d8ff))
- Справочник 90 городов из CSV владельца с ID и регионом; координаты только для однозначных совпадений, геолокация — предложение с подтверждением. ([#21](https://github.com/Olzhas-KHusain/kezekAI/issues/21), [30b2ada](https://github.com/Olzhas-KHusain/kezekAI/commit/30b2ada))
- Адаптер WhatsApp Cloud API: подписка по одноразовому коду, проверка подписи webhook, очередь событий и напоминаний, отписка, отдельный worker. ([#16](https://github.com/Olzhas-KHusain/kezekAI/issues/16), [4d54300](https://github.com/Olzhas-KHusain/kezekAI/commit/4d54300))
- Production-конфигурация: проверка HTTPS, cookie, ключа сессии и PostgreSQL, запрет seed вне тестов, read-only аудит развёртывания. ([#16](https://github.com/Olzhas-KHusain/kezekAI/issues/16))

### Изменено

- Владелец может создать личную запись в своём бизнесе и отменить её по общим правилам. ([#19](https://github.com/Olzhas-KHusain/kezekAI/issues/19), [21f20ff](https://github.com/Olzhas-KHusain/kezekAI/commit/21f20ff))
- Дополнение имеет независимые цену и прибавку времени, включая 0 минут и 0 тенге. ([#19](https://github.com/Olzhas-KHusain/kezekAI/issues/19))
- Минимальная длина пароля снижена до 8 символов для клиента, владельца и временного пароля сотрудника; обновлены контракт и UI. ([#21](https://github.com/Olzhas-KHusain/kezekAI/issues/21))

### Исправлено

- Демонстрационные каталоги больше не появляются при обычной регистрации; фикстуры разрешены только при `APP_ENV=test`. ([#20](https://github.com/Olzhas-KHusain/kezekAI/issues/20), [10e94d5](https://github.com/Olzhas-KHusain/kezekAI/commit/10e94d5))
- Миграция `010_owner_cities` сохраняет прежний выбор города и имеет рабочий `downgrade`.

### Инфраструктура

- Манифесты k3s влиты в `main`: PostgreSQL с AppArmor-профилем, FastAPI и web за Traefik, Let's Encrypt. ([#13](https://github.com/Olzhas-KHusain/kezekAI/issues/13), [PR #15](https://github.com/Olzhas-KHusain/kezekAI/pull/15))

## 1.0.0 — 13.12.2026

Первая рабочая версия онлайн-записи.

- Самостоятельная регистрация владельца, три шага настройки, три шаблона.
- Каталог услуг с ценами и дополнениями, недельные графики и квалификации сотрудников.
- Серверный расчёт, резерв одного сотрудника, подтверждение, переназначение, отмена и завершение задания.
- Внутренний календарь, роли `admin`/`customer`/`employee`, приватность адреса клиента.
- Alembic-миграции 001–007, OpenAPI 3.1, автогенерация типов, контрактные и браузерные тесты.
- Публикация предыдущей сборки на `kezekai.kz` (Hetzner + k3s).

## 0.1.0 — 12.12.2026

- Каркас репозитория: README, SPEC, PLAN, PROGRESS, AGENTS.
- 20 внешних скиллов и три проекта-специфичных скилла (`booking-rules`, `role-access`, `status-flow`).
- PRD, архитектура, модель данных и контракт до начала кода.

## Как читать этот файл

Каждый выпуск соответствует Issue и PR. Если изменение не влито в `main`, оно здесь не появляется. Отсутствие записи о нагрузочных тестах, оплате или внешних пользователях означает, что этого ещё нет, а не что это забыли упомянуть. Журнал циклов обратной связи — в [docs/product/iterations.md](docs/product/iterations.md).
