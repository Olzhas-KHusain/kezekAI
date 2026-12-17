# ADR 0002: Production на Hetzner k3s, Traefik и cert-manager

- Статус: Accepted
- Дата: 2026-12-17

## Контекст

Курс предлагает AWS ECR + EKS как основной вариант и допускает эквиваленты, включая Hetzner с k3s/Talos. Нужен реальный домен в зоне `.kz`, HTTPS на всех поддоменах, раздельные dev/prod окружения, HPA/PDB, сканирование образов Trivy и наблюдаемость — при ограниченном бюджете и сроках.

## Решение

- **Инфраструктура:** один сервер Hetzner с k3s; отдельные namespace `kezekai-prod` и `kezekai-dev`, у каждого свой PostgreSQL, PVC и Secret `runtime`.
- **Образы:** CI собирает `api` и `web`, сканирует их Trivy и публикует в GHCR с тегом по SHA; выкладка идёт через деплой-workflow с бэкапом PostgreSQL перед патчем.
- **Ingress и TLS:** Traefik + cert-manager с HTTP-01 (Let's Encrypt); HTTP → HTTPS, HSTS и security-заголовки на уровне ingress/приложения.
- **Надёжность:** requests/limits, liveness/readiness/startup-пробы, HPA и PDB для сервисов в манифестах `k8s/`.
- **Наблюдаемость:** Grafana на `obs.kezekai.kz`, Prometheus-запросы и OTel-метрики/логи; алерты уходят в Telegram.

## Последствия

- Ниже стоимость по сравнению с managed EKS и проще воспроизводимость, но единственная нода — единая точка отказа; PDB не спасает от потери ноды, а drain с одним подом PostgreSQL требует отдельного плана.
- PostgreSQL обслуживается внутри кластера: резервные копии и проверка восстановления — наша ответственность ([backup-restore-drill.md](../infra/backup-restore-drill.md)).
- Манифесты Kubernetes совместимы с переносом на EKS/GKE без переписывания приложения.

## Ссылки

- [k8s/README.md](../../k8s/README.md)
- [k8s/prod](../../k8s/prod) и [k8s/dev](../../k8s/dev)
- [docs/infra](../infra)
