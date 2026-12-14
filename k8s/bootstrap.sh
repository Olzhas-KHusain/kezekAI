#!/bin/sh
set -eu
case "${1:-}" in
  prod|dev) lane=$1 ;;
  *) echo "Usage: $0 prod|dev" >&2; exit 2 ;;
esac
namespace="kezekai-$lane"
kubectl apply -f "$(dirname "$0")/$lane/namespace.yaml"
runtime=$(kubectl -n "$namespace" get secret runtime --ignore-not-found -o name)
if [ -z "$runtime" ]; then
  pvc=$(kubectl -n "$namespace" get pvc pgdata --ignore-not-found -o name)
  test -z "$pvc" || {
    echo 'Restore the original runtime Secret before using an existing PVC.' >&2
    exit 1
  }
  admin=$(openssl rand -hex 32)
  app=$(openssl rand -hex 32)
  jwt=$(openssl rand -hex 48)
  kubectl create -f - <<YAML
apiVersion: v1
kind: Secret
metadata: {name: runtime, namespace: "$namespace"}
type: Opaque
stringData:
  POSTGRES_PASSWORD: "$admin"
  APP_PASSWORD: "$app"
  JWT_SECRET: "$jwt"
YAML
fi
kubectl -n "$namespace" get secret runtime -o name
