# Architecture Decision Records

Короткие записи об архитектурных решениях KezekAI. Формат: контекст → решение → последствия.

| ADR | Решение | Статус |
|---|---|---|
| [0001](0001-modular-monolith-fastapi-postgres-react.md) | Модульный монолит FastAPI + PostgreSQL + React/TypeScript, OpenAPI как источник истины | Accepted |
| [0002](0002-hetzner-k3s-production.md) | Production на Hetzner k3s + Traefik + cert-manager вместо AWS ECR/EKS | Accepted |
| [0003](0003-secrets-in-environments-and-k8s-secrets.md) | Секреты только в GitHub Environments и Kubernetes Secret, без `.env` в репозитории | Accepted |
| [0004](0004-postgres-exclusion-constraint.md) | Запрет пересечения записей на уровне PostgreSQL (exclusion constraint) | Accepted |
| [0005](0005-outbox-notification-delivery.md) | Очереди уведомлений в БД (outbox) и отдельные worker'ы | Accepted |
| [0006](0006-ci-cd-trivy-backup-rollback.md) | CI/CD: Trivy, бэкап PostgreSQL перед rollout и авто-rollback | Accepted |
| [0007](0007-otel-lgtm-oncall-responder.md) | OTel + Grafana LGTM и read-only AI On-Call Responder | Accepted |

Связанные документы: [docs/specs/ARCHITECTURE.md](../specs/ARCHITECTURE.md), [k8s/README.md](../../k8s/README.md), [README.md](../../README.md).

Новые решения добавляйте отдельным файлом с номером и ссылкой на Issue.
