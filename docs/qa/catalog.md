# Каталог · Issue #18

Реализация опубликована коммитом 046d8ff в PR #17. Справочник населённых пунктов содержит 13 382 записи GeoNames и атрибуцию. Город/категории задаются отдельным разделом владельца.

Проверки: pytest в Docker/PostgreSQL — 44 passed; npm build и typegen прошли; браузерные сценарии старого потока — 6 passed, каталог отдельно — 1 passed. Геолокация на физическом устройстве не проверялась, алгоритм ближайшего пункта требует подтверждения пользователя и не определяет административные границы. Production не обновлялся.

Команды:
- docker compose -p kezekai-v1 build api
- docker compose -p kezekai-v1 run --rm --no-deps -T api sh -c 'TEST_DATABASE_URL="${DATABASE_URL}_test" python -m pytest -q --tb=short'
- npm --prefix frontend run typegen
- npm --prefix frontend run build
- WEB_URL=http://localhost:5180 npm --prefix frontend run e2e
- WEB_URL=http://localhost:5180 npm --prefix frontend run e2e -- catalog
