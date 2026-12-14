# План наблюдаемости KezekAI

[Issue #30](https://github.com/Olzhas-KHusain/kezekAI/issues/30)

1. Подключить OpenTelemetry к FastAPI и SQLAlchemy, проверить W3C-пропагацию, шаблоны маршрутов и безопасный JSON.
2. Развернуть одноэкземплярные Collector, Prometheus, Loki, Promtail, Tempo и Grafana. Проверить TLS, сетевую изоляцию, хранение и лимиты.
3. Провижинить RED/USE, Prometheus rules и Alertmanager. Ограничить права responder двумя прикладными неймспейсами, передавать AI только нормализованный контекст.
4. Собрать backend, прогнать тесты и валидацию конфигурации. Зафиксировать результаты и порядок самостоятельного развёртывания.
