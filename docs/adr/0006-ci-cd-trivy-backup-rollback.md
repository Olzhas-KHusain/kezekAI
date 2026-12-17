# 0006 — CI/CD с Trivy, бэкапом перед rollout и авто-rollback

- **Статус:** Принято
- **Дата:** 2026-12-12; обновлено 15–17.12.2026

## Контекст

Релизы должны выходить без ручной сборки на сервере и откатываться при
неуспешном запуске. Уязвимые образы и секреты не должны попадать в прод.

## Решение

- `.github/workflows/contract.yml` на push/PR: pytest, проверка дрейфа
  OpenAPI-типов, сборка frontend, Gitleaks по всей истории Git.
- `.github/workflows/deploy.yml`: push в `main` собирает amd64-образы, сканирует
  их Trivy (шаг падает на CRITICAL), публикует в GHCR с digest и выкладывает в
  prod. Ручной запуск может выложить в dev. `scripts/deploy-k3s.sh` перед
  применением манифестов снимает `pg_dump -Fc`, проверяет его через
  `pg_restore -l`, сохраняет SHA-256; при ошибке возвращает предыдущие ревизии
  deployment'ов через `rollout undo`.
- Нагрузочные тесты k6 запускаются вручную и только против `dev.kezekai.kz`.

## Следствия

- Автодеплой идёт по push в `main`, а не по цепочке «телефон → Issue → dev».
- Бэкап создаётся при деплое, а не по расписанию.
- CI-аутентификация использует SSH-ключи в GitHub Secrets; OIDC не настроен.
- Ручная миграция БД не выполняется: Alembic запускается API при старте.

## Ссылки

- `.github/workflows/contract.yml`, `deploy.yml`, `load.yml`
- `scripts/deploy-k3s.sh`
- `docs/infra/backup-restore-drill.md`
- `.gitleaks.toml`
