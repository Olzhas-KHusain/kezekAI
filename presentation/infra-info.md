# KezekAI — Part 3: Platform, SRE, Observability & Load

## Инфраструктура Hetzner CX23 (k3s)

- Узел: Hetzner CX23 (2 vCPU, 4 GB RAM, Helsinki, 5.222.95.115), k3s, домен `kezekai.kz`.
- DNS: `kezekai.kz`, `api.kezekai.kz`, `dev.kezekai.kz`, `obs.kezekai.kz`. Авторитетные серверы — `ns1–ns3.ps.kz`; DNS-инвентарь описан в Terraform.
- TLS: cert-manager (Let's Encrypt HTTP-01), TLS 1.2/1.3, HSTS, редирект HTTP → HTTPS. SSL Labs 14.12.2026 — **A+** (`docs/infra/tls-proof.png`).
- Изоляция окружений: `kezekai-prod` (HPA 2–3 реплики API и web, PDB, NetworkPolicy), `kezekai-dev` (1 реплика API), `observability`. У каждого окружения своя PostgreSQL 17 и PVC.
- Ingress: Traefik; rate limit 20 rps/IP (burst 40), для входа 6 запросов/мин; security headers и CSP, сжатие br/gzip.
- IaC (`infra/`): Terraform описывает сервер, SSH-ключ, firewall, DNS-инвентарь, namespaces, Helm-релиз cert-manager и права CI. Живой стек ещё не импортирован; remote backend и блокировка state не настроены (Issue #28). DNS по умолчанию — инвентарь, а не управление записями.
- CI/CD (`deploy.yml`): push в `main` → сборка amd64 → Trivy (блокирует CRITICAL) → GHCR → деплой в prod; ручной запуск может выложить в dev. Перед rollout `scripts/deploy-k3s.sh` снимает `pg_dump -Fc`, проверяет дамп `pg_restore -l`, пишет SHA-256; при неуспешном rollout возвращает предыдущие ревизии. Dev-окружение обновляется из `main` вручную.
- Backup/restore: бэкап при каждом деплое; процедура восстановления и миграция prod/dev описаны в `docs/infra/backup-restore-drill.md`. Регулярного расписания по cron нет.
- Observability (`obs.kezekai.kz`): OTel Collector → Prometheus + Loki + Tempo + Grafana, дашборды RED и USE, JSON-логи с `trace_id`/`endpoint`/`status_code` без payload, Alertmanager → Telegram (`@kezekai_alerts_bot`).
- AI On-Call Responder (`k8s/observability/config/responder.py`): read-only доступ к pods/events/logs и Loki/Tempo, опциональная сводка через OpenAI, доставка в Telegram. Локальные тесты: 21 тест, 18 passed и 3 известных пропуска на дефекты; живая проверка в кластере не документирована.

## Нагрузочное тестирование (k6, docs/load-testing/)

Замеры сделаны только на `dev.kezekai.kz` (1 pod API, лимит `400m` CPU, 1 IP справа от Traefik с лимитом ~21.5 rps/IP). Production не использовался.

- `smoke` (2 VU, 30 с): p95 = 250 мс, 0% ошибок.
- `load` (14.93 rps, 9 мин, 1 IP): p95 = 382 мс (< 500 мс SLO), 0% ошибок.
- `soak` (11.98 rps, 30 мин, 1 IP): p95 = 362 мс, API 159m/400m CPU, 101Mi/256Mi RAM, 0 рестартов.
- `stress` (214 rps, 6 мин, 1 IP): p95 = 265 мс, 89.9% ответов 429 (rate-limit Traefik), 0% 5xx.
- Распределённый `load` (2 IP: GitHub Actions + Алматы, ~30 rps): API 258m/400m CPU (20.36% CFS-throttling), PostgreSQL 72m CPU, узел CX23 51.1% CPU, 0% 5xx.
- `k6/browser` (Chromium, 2 VU, 2 мин): checks 42/42, p95 LCP 1.66 с, p95 FCP 1.19 с, CLS 0, INP 16 мс; 16.66% `http_req_failed` — штатный 401 от `/api/v1/auth/me` без сессии.

Границы: сценарии читают публичные страницы и каталог, без записи и оплаты; не параметризованы 7 уровнями (1K–100K) и персонами; матрица 1K–100K в `REPORT.md` — проекция по закону Литтла, а не замер. PgBouncer, Redis и WAF не внедрялись.

## Надёжность, chaos и стоимость

- Runbooks: `docs/infra/RUNBOOKS.md` покрывает 5 сценариев (5xx/p95, PostgreSQL, 429, диск, TLS).
- Postmortem: `docs/infra/postmortem-01.md` описывает реальный инцидент AppArmor + PostgreSQL 17, а не намеренный chaos-эксперимент. Live game day с двумя контролируемыми отказами и замером алерта < 2 мин не проводился.
- Безопасность: ключи в GitHub Secrets и Kubernetes Secret, Trivy и Gitleaks в CI. OIDC для CI, Vault/External Secrets, WAF/DDoS-защита и бюджетные алерты не настроены.
- FinOps (`docs/infra/finops.md`): MVP/1K бизнесов — ~5 800 ₸/мес; оценки 10K — ~31 000 ₸/мес, 100K — ~210 000 ₸/мес. Отдельного сравнения idle и peak load-test стоимости и spot-стратегий нет.
