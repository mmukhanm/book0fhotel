#!/usr/bin/env bash
# Deploy to Kubernetes. Usage: LOCKBOX_SECRET_ID=... scripts/deploy.sh <image-tag> [--with-logging]
# Used both by CI and by hand. All settings and secrets come from Lockbox.
set -euo pipefail
cd "$(dirname "$0")/.."
TAG=${1:?image tag is required}
: "${LOCKBOX_SECRET_ID:?set LOCKBOX_SECRET_ID (terraform output lockbox_secret_id)}"

payload=$(yc lockbox payload get --id "$LOCKBOX_SECRET_ID" --format json)
get() { printf '%s' "$payload" | python -c 'import json,sys; print(next(e["text_value"] for e in json.load(sys.stdin)["entries"] if e["key"]==sys.argv[1]), end="")' "$1"; }

REGISTRY_ID=$(get REGISTRY_ID)
yc managed-kubernetes cluster get-credentials --id "$(get CLUSTER_ID)" --external --force

render() { sed -e "s/__REGISTRY_ID__/$REGISTRY_ID/g" -e "s/__IMAGE_TAG__/$TAG/g" "$1"; }
secret() { # name KEY=value...
  local name=$1; shift
  local args=()
  for pair in "$@"; do args+=("--from-literal=$pair"); done
  kubectl -n hotel create secret generic "$name" "${args[@]}" --dry-run=client -o yaml | kubectl apply -f -
}

kubectl apply -f k8s/00-namespace.yaml
db=("DB_HOST=$(get DB_HOST)" "DB_NAME=$(get DB_NAME)" "DB_USER=$(get DB_USER)" "DB_PASSWORD=$(get DB_PASSWORD)")
secret auth-service-secret "${db[@]}" "JWT_SECRET=$(get JWT_SECRET)" \
  "ADMIN_EMAIL=$(get ADMIN_EMAIL)" "ADMIN_PASSWORD=$(get ADMIN_PASSWORD)"
secret core-api-service-secret "${db[@]}" "INTERNAL_TOKEN=$(get INTERNAL_TOKEN)" \
  "RAW_BUCKET=$(get RAW_BUCKET)" "PROCESSED_BUCKET=$(get PROCESSED_BUCKET)" \
  "S3_ACCESS_KEY=$(get CORE_API_ACCESS_KEY)" "S3_SECRET_KEY=$(get CORE_API_SECRET_KEY)"
secret worker-service-secret "${db[@]}" "INTERNAL_TOKEN=$(get INTERNAL_TOKEN)" \
  "PROCESSED_BUCKET=$(get PROCESSED_BUCKET)" \
  "S3_ACCESS_KEY=$(get WORKER_ACCESS_KEY)" "S3_SECRET_KEY=$(get WORKER_SECRET_KEY)"

for f in k8s/configmap.yaml k8s/*-service.yaml k8s/hpa-*.yaml; do render "$f" | kubectl apply -f -; done

if [[ "${2:-}" == "--with-logging" ]]; then
  secret fluent-bit-secret "API_KEY=$(get LOGGING_API_KEY)" "FOLDER_ID=$(get FOLDER_ID)"
  kubectl apply -f k8s/logging/
fi

for s in auth-service core-api-service worker-service; do
  kubectl -n hotel rollout status "deployment/$s" --timeout=300s
done
