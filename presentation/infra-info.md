# KezekAI — Part 3: Platform, SRE, Observability & Load

## Инфраструктура Hetzner CX23 (k3s)
- Узел: Hetzner CX23 (2 vCPU, 4 GB RAM, Helsinki, 5.222.95.115), k3s, домен `kezekai.kz`, TLS Let's Encrypt HTTP-01 (`docs/infra/tls-proof.png`).
- Изоляция окружений: `kezekai-prod` (HPA 2–3 реплики API, PDB, NetworkPolicy), `kezekai-dev` (1 реплика API), `observability`.
- IaC (`infra/`): Terraform (`hetzner.tf`, `dns.tf`, `kubernetes.tf`).
- CI/CD & Backup (`scripts/deploy-k3s.sh`): сборка amd64, скан Trivy, авто-бэкап `pg_dump -Fc` + `pg_restore -l`, `kubectl apply -f` манифестов и авто-rollback.
- Observability (`obs.kezekai.kz`): Grafana + Loki + Tempo + Prometheus + OTel Collector, дашборды RED и USE, `X-Trace-Id`, Telegram-алерты (`@kezekai_alerts_bot`).

## Нагрузочное тестирование (k6, docs/load-testing/)
- `smoke` (2 VU, 30с): p95 = 250 мс, 0% ошибок.
- `load` (14.93 rps, 9 мин, 1 IP): p95 = 382 мс (< 500 мс SLO), 0% ошибок.
- `soak` (11.98 rps, 30 мин, 1 IP): p95 = 362 мс, API 159m/400m CPU, 101Mi/256Mi RAM, 0 рестартов.
- `stress` (214 rps, 6 мин, 1 IP): 89.9% ответов 429 (Traefik rate-limit ~21.5 rps/IP), 0% ошибок 5xx.
- Распределённый `load` (2 независимых IP: GitHub Actions + Алматы, ~30 rps суммарно): API 258m/400m CPU (20.36% CFS-throttling), PostgreSQL 72m CPU, узел CX23 51.1% CPU, 0% 5xx. В `prod` нагрузка распределяется через HPA (2–3 реплики API).

## Стоимость (FinOps)
- Текущий кластер (MVP / 1K бизнесов): ~5 800 тг/мес (~5.8 тг на бизнес).
- Масштабирование: 10K бизнесов — ~31 000 тг/мес; 100K бизнесов — ~210 000 тг/мес.
