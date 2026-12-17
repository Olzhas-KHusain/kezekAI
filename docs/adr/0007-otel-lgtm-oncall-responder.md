# 0007 — OTel + Grafana LGTM и read-only AI On-Call Responder

- **Статус:** Принято
- **Дата:** 2026-12-15/16 (Issue #30, #72)

## Контекст

Нужны traces, metrics и logs с общим `trace_id`, дашборды RED/USE и алерты в
Telegram. При инциденте дежурный должен быстро получить диагностику без права
менять кластер.

## Решение

FastAPI инструментирован OpenTelemetry: HTTP, SQLAlchemy/psycopg, httpx и логи;
ответы содержат `X-Trace-Id`, JSON-логи включают `trace_id`, `span_id`,
`endpoint`, `status_code`, `method` без payload. OTel Collector принимает OTLP
и передаёт данные в Prometheus (remote write), Loki и Tempo; Grafana показывает
дашборды RED и USE. Alertmanager отправляет алерты в Telegram.

AI On-Call Responder получает webhook от Alertmanager, читает только pods,
events и logs в `kezekai-prod`/`kezekai-dev`, а также Loki и Tempo через
отдельный ServiceAccount с read-only правами. Опционально он формирует
краткую сводку через OpenAI (`gpt-4.1-mini`) и отправляет структурированный
отчёт в Telegram. Без ключа OpenAI базовый отчёт всё равно уходит.

## Следствия

- Стек наблюдаемости занимает ~1.6 GiB лимитов на одном узле; retention
  Prometheus 3 дня, Loki/Tempo 72 часа.
- Локальный набор тестов responder: 21 тест, 18 passed и 3 известных пропуска на
  дефекты; живая доставка в кластер не документирована.
- Alertmanager-алерты покрывают CrashLoopBackOff, расхождение реплик, долю 5xx
  и p95; проверка «алерт < 2 мин» и chaos game day не проводились.
- Promtail используется по требованию Issue #30, хотя его поддержка завершена.

## Ссылки

- `backend/app/telemetry.py`
- `k8s/observability/README.md`
- `k8s/observability/config/responder.py`
- `docs/qa/oncall-responder.md`
