# Инфраструктура KezekAI

[Issue #28](https://github.com/Olzhas-KHusain/kezekAI/issues/28) описывает CI/CD и Terraform для Hetzner CX23 в `hel1`. Действующий IPv4 узла — `5.222.95.115`. Terraform описывает сервер, SSH-ключ, firewall, DNS-инвентарь, неймспейсы, Helm-релиз cert-manager и права CI. Манифесты [k8s](../k8s/README.md) по-прежнему описывают приложения, PostgreSQL, политики сети, Traefik и ресурсы TLS. Runtime Secret, данные PostgreSQL и учётные данные хранятся вне Terraform.

## Импорт действующей инфраструктуры

Команды выполняются в Bash из `infra/`. Для OpenTofu замените `terraform` на `tofu`. Используйте один защищённый state с блокировкой при совместной работе. При локальном импорте храните state в защищённом месте. В рабочий checkout не копируйте kubeconfig и приватные ключи.

```bash
umask 077
cp terraform.tfvars.example terraform.tfvars
# Заполните фактические имена, образ, публичный ключ и CIDR.
# Предоставьте HCLOUD_TOKEN из хранилища секретов.
terraform init
terraform fmt -check
terraform validate
```

1. Через CLI Hetzner (`hcloud server list`, `hcloud server describe`, `hcloud ssh-key list`, `hcloud firewall list`) сверьте ID, фактическое имя, образ, регион и тип сервера. Импортируйте ресурс firewall только если он уже существует. Для существующего SSH-ключа укажите тот же публичный ключ. Оставьте `k3s_version` пустым при принятии узла под управление.
2. Импортируйте действующие ресурсы. Переменные с ID должны содержать числовые идентификаторы Hetzner.

   ```bash
   terraform import hcloud_server.k3s "$SERVER_ID"
   terraform import hcloud_ssh_key.admin "$SSH_KEY_ID"
   terraform import hcloud_firewall.edge "$FIREWALL_ID"
   terraform plan -out=adopt.tfplan
   terraform show adopt.tfplan
   ```

3. Проверьте, что план сохраняет сервер, его IP и действующий SSH-доступ. Firewall разрешает TCP 80/443 для IPv4 и IPv6, TCP 22 только из `ssh_source_cidrs`. Остальной входящий трафик по умолчанию запрещён. Существующие сторонние firewall проверьте на перекрывающиеся разрешения. Не утверждайте план с заменой узла или незапланированной сменой firewall. Для заданного в workflow `ubuntu-latest` диапазоны egress меняются. При использовании доверенного runner со статическим egress укажите его метку в `jobs.deploy.runs-on` и его CIDR в firewall. Примеры CIDR из tfvars зарезервированы для документации.
4. Для принятия ресурсов кластера установите `manage_cluster = true` в том же state и укажите контекст из защищённого kubeconfig. Если API доступен только на узле, пробросьте его через SSH (`ssh -NT -L 16443:127.0.0.1:6443 …`) и используйте `https://127.0.0.1:16443` в копии kubeconfig с действующим CA и корректным TLS server name. Открывать 6443 в публичном firewall не требуется. Проверьте `kubectl get namespaces` и `helm list -A`. Импортируйте существующие пространства и релиз из их фактических адресов. При установке cert-manager из YAML без Helm сначала согласуйте миграцию ownership CRD и контроллеров.

   ```bash
   terraform import 'kubernetes_namespace_v1.application["prod"]' kezekai-prod
   terraform import 'kubernetes_namespace_v1.application["dev"]' kezekai-dev
   terraform import 'kubernetes_namespace_v1.cert_manager[0]' cert-manager
   terraform import 'helm_release.cert_manager[0]' cert-manager/cert-manager
   terraform plan -out=adopt-cluster.tfplan
   terraform show adopt-cluster.tfplan
   ```

Для нового узла задайте точную проверенную версию `k3s_version`. Cloud-init установит односерверный k3s с его штатным Traefik. Сначала разверните узел при `manage_cluster = false`. После подключения к API включите управление кластером. После готовности cert-manager примените issuer и overlays согласно [инструкции k8s](../k8s/README.md). Настройку AppArmor и подготовку базы выполняйте по той же инструкции. Не переключайте `manage_cluster` обратно после импорта или создания пространств.

## DNS

A-записи `kezekai.kz`, `api.kezekai.kz`, `dev.kezekai.kz`, `obs.kezekai.kz` описаны в `dns.tf` и выводятся командой `terraform output -json public_dns_records`. Авторитетные серверы действующей зоны — `ns1.ps.kz`, `ns2.ps.kz`, `ns3.ps.kz`. Возможность RFC 2136 на этой зоне не подтверждена. Поэтому по умолчанию конфигурация создаёт инвентарь записей.

Для управления записями из Terraform используйте авторитетную зону с подтверждённым RFC 2136 или свяжите этот же инвентарь с провайдером фактического DNS API. Перед сменой делегирования перенесите всю зону, включая существующие AAAA, MX, TXT, CAA и настройки DNSSEC. Для RFC 2136 задайте `dns_update_server`, фактический TTL, а также `DNS_UPDATE_KEYNAME`, `DNS_UPDATE_KEYALGORITHM` и `DNS_UPDATE_KEYSECRET` из хранилища. Импортируйте уже существующие записи по FQDN с точкой:

```bash
for host in kezekai.kz api.kezekai.kz dev.kezekai.kz obs.kezekai.kz; do
  terraform import "dns_a_record_set.public[\"$host\"]" "$host."
done
terraform plan
```

Сравните план с ответами авторитетных NS до применения любых DNS-изменений. [Документация PS.kz](https://docs.ps.kz/ru/domains/dns-management/manage-dns-records) · [Импорт в hashicorp/dns](https://registry.terraform.io/providers/hashicorp/dns/latest/docs/resources/a_record_set).

## GitHub Actions

Создайте environments `dev` и `prod` и добавьте в каждый следующие GitHub Secrets:

| Secret | Значение |
|---|---|
| `SERVER_HOST` | DNS-имя или IPv4 узла, например `5.222.95.115` |
| `SSH_USER` | Имя выделенного Linux-пользователя для этого окружения |
| `SSH_PRIVATE_KEY` | Приватный ключ CI для этого SSH-пользователя |
| `SSH_KNOWN_HOSTS` | Проверенная строка OpenSSH known_hosts для `SERVER_HOST` с публичным host key узла |

Получите host key из доверенного канала администрирования и сверьте fingerprint перед записью секрета. Выделите отдельный SSH-ключ и kubeconfig для каждого окружения. Подключите к SSH-аккаунту публичный ключ и защищённый kubeconfig с клиентским сертификатом, чей CN равен `deploy_kubernetes_users[окружение]`. Terraform ограничивает эту Kubernetes-идентичность операциями над Deployment `api` и `web` и чтением ReplicaSet в выделенном namespace. Проверьте доступ к `kubectl` с этим kubeconfig из неинтерактивной SSH-сессии. Для prod ограничьте GitHub Environment веткой `main`, для dev разрешите только доверенные ветки. GHCR publish использует встроенный `GITHUB_TOKEN` с `packages: write`. Дайте обоим пакетам право записи из репозитория. Для pull используйте публичные пакеты либо заранее добавьте `imagePullSecrets` в оба Deployment каждого окружения для приватных пакетов. Используйте отдельный токен с правом `read:packages` и храните его в Kubernetes Secret.

Push в `main` выкладывает prod. Ручной запуск выбирает `dev` или `prod`, причём prod доступен только с `main`. CI собирает amd64, проверяет оба образа до публикации, публикует теги коммита и канала и выкладывает по digest. На время выкладки нужен рабочий Deployment обоих компонентов с историей ревизий. Образ web сохраняет порт 80 через namespaced sysctl `net.ipv4.ip_unprivileged_port_start`, который CI и overlays задают для Pod.

При ошибке обновления или rollout скрипт откатывает изменённые Deployment к сохранённым ревизиям и ждёт их готовности. Ошибка выкладки остаётся видимой в GitHub Actions. Откат приложения не отменяет миграции Alembic. Проверяйте обратную совместимость схемы с предыдущим API и сохранность его образа до prod-релиза. Теги `latest` и `dev` обозначают опубликованную сборку. Действующий релиз определяют image digest в Deployment и успешный rollout.

Для проверки после настройки запустите `workflow_dispatch` в dev. Сохраните ссылку на run, подтвердите образы и probes через `kubectl -n kezekai-dev get deploy,pods`. В контролируемом dev-прогоне с недоступным образом подтвердите отказ rollout, возврат обеих предыдущих ревизий и ошибку job. Production применяйте после успешной dev-проверки.
