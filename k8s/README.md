# KezekAI on k3s

Deployment work is tracked in [Issue #13](https://github.com/Olzhas-KHusain/kezekAI/issues/13).
The manifests target the single amd64 k3s node for `kezekai.kz`. They use Traefik, cert-manager with Let's Encrypt HTTP-01, and a 10 GiB local-path PostgreSQL volume. Keep ports 80 and 443 available for routing and certificate renewal.

## Deploy

Run from the repository root with Docker, kubectl pointed at the target cluster, and SSH access to the node.

```sh
export KEZEKAI_NODE=root@5.222.95.115

# Install or load the PostgreSQL-only enforcing AppArmor profile on the node.
scp -i ~/.ssh/kezekai_gcp k8s/kezekai-postgres.apparmor "$KEZEKAI_NODE:/etc/apparmor.d/kezekai-postgres"
ssh -i ~/.ssh/kezekai_gcp "$KEZEKAI_NODE" 'apparmor_parser -K -r /etc/apparmor.d/kezekai-postgres'

docker build --platform linux/amd64 -t kezekai/api:ed3896a-k8s1 backend
docker build --platform linux/amd64 --build-arg VITE_API_BASE_URL=/api/v1 -t kezekai/web:ed3896a frontend
docker save --platform linux/amd64 -o /tmp/kezekai-ed3896a.tar kezekai/api:ed3896a-k8s1 kezekai/web:ed3896a
scp -i ~/.ssh/kezekai_gcp /tmp/kezekai-ed3896a.tar "$KEZEKAI_NODE:/tmp/"
ssh -i ~/.ssh/kezekai_gcp "$KEZEKAI_NODE" 'k3s ctr images import --platform linux/amd64 /tmp/kezekai-ed3896a.tar'

sh k8s/bootstrap.sh
kubectl apply -f k8s/
```

Use a new image tag and update both image references in `app.yaml` when deploying a newer revision. The bootstrap script generates credentials only when both the runtime Secret and PVC are absent. Keep the original Secret with the existing database; PostgreSQL reads the initialization script only when creating its data directory. Optional Telegram settings are read from keys in that same Secret.

The PostgreSQL profile contains the containerd filesystem and network restrictions and permits signals to the exact stacked PostgreSQL profile label. This addresses the Ubuntu AppArmor behavior described in [containerd PR #14487](https://github.com/containerd/containerd/pull/14487).

## Verify

```sh
for deployment in postgres api web; do
  kubectl -n kezekai rollout status "deployment/$deployment" --timeout=120s || break
done
kubectl -n kezekai get pods,pvc,certificate
kubectl get clusterissuer kezekai-letsencrypt
curl -fsSI https://kezekai.kz/
curl -sS -o /dev/null -w '%{http_code}\n' https://kezekai.kz/api/v1/auth/me
kubectl -n kezekai exec deploy/postgres -- psql -X -U postgres -d kezekai -v ON_ERROR_STOP=1 \
  -c "SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid = 'public.bookings'::regclass AND conname = 'ex_booking_employee_time_overlap';"
```

The root returns HTTP 200 and the unauthenticated API request returns HTTP 401. The constraint definition includes `EXCLUDE USING gist` and UTC conversions for both ends of the booking range. This revision initializes the schema at FastAPI startup with SQLAlchemy `create_all`. Changes to constraints on existing tables need a separate migration.
