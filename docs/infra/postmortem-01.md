# Postmortem #01: Сбой запуска PostgreSQL 17 под AppArmor в containerd

- **Дата:** декабрь 2026
- **Влияние:** при первичном развёртывании `kezekai-prod` / `kezekai-dev` под `postgres` не мог запуститься (CrashLoopBackOff).
- **Причина (Root Cause):** стандартный enforcing-профиль AppArmor containerd на Ubuntu-ядре блокировал межпроцессные сигналы внутри PostgreSQL 17.
- **Решение:** добавлен и применён на узле кастомный профиль `k8s/kezekai-postgres.apparmor` (с правилом из `containerd/containerd#14487`), ограничивающий права только для пода PostgreSQL.
- **Уроки и превентивные меры:** профиль зафиксирован в репозитории и добавлен в обязательный чек-лист подготовки узла в `k8s/README.md`.
