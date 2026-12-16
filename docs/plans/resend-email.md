# Resend: письма-уведомления о записи · #111

## Цель

Добавить третий работающий внешний API — Resend. Пользователь получает письмо на почту аккаунта о новой заявке, подтверждении, отмене, смене исполнителя, завершении, переносе, раннем предложении и напоминании о записи.

## Решение

- Настройки `RESEND_API_KEY`, `RESEND_FROM` и `EMAIL_REMINDER_MINUTES` только из окружения или Kubernetes Secret `integrations`. Пустой ключ или отправитель без `@` выключает канал.
- Новая таблица `email_deliveries` (миграция `017_email_notifications`) устроена как очередь Telegram. `record_change` в `backend/app/integrations/notices.py` ставит письма в очередь в той же транзакции, что и изменение записи.
- Отдельный worker `python -m app.integrations.email_worker` отправляет письма через `POST https://api.resend.com/emails` с `Authorization: Bearer <RESEND_API_KEY>`, полями `from`, `to`, `subject`, `text`. Ошибка Resend не ломает запись: доставка получает `failed`, `uncertain` или повтор по `429`.
- Текст и тема на ru/kk/en по выбранному языку уведомлений пользователя (`users.telegram_language`). Для `early_offer` показывается предложенное раннее время.
- `GET /admin/integrations` отдаёт статус `email`; OpenAPI и типы фронтенда обновлены.
- Worker добавлен в Compose (профиль `email`) и k3s (`email-worker`, в prod одна реплика). Workflow `Integrations secret` передаёт ключ Resend и может поднять worker.

## Проверки

- `backend/tests/test_email.py`: конфигурация, постановка писем в очередь, отправка через Resend с мок-транспортом (URL, заголовок, отправитель, тема на английском), раннее предложение с новым временем, повтор по `429` и `failed` по `403`.
- Полный backend pytest, `typegen`, `typecheck`, `build`, `bash -n scripts/sync-integrations.sh`, `docker compose config --quiet`, `git diff --check`.
- Живая отправка проверена 16.12.2026 после подтверждения домена `kezekai.kz`: workflow `Resend test` получил HTTP 200 (id `01a27fcd-dd8b-7bf3-8f2c-145c2c91a7fd`); worker и workflow используют явный `User-Agent: KezekAI-email/1.0`.
