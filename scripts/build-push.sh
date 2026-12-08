#!/usr/bin/env bash
# Usage: scripts/build-push.sh <registry-id> <image-tag>   (docker must be logged in to cr.yandex)
set -euo pipefail
cd "$(dirname "$0")/.."
for s in auth-service core-api-service worker-service; do
  docker build -t "cr.yandex/$1/$s:$2" "services/$s"
  docker push "cr.yandex/$1/$s:$2"
done
