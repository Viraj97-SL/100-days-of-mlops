#!/usr/bin/env bash
# Build an image, publish it, and confirm the registry has it.
# Usage: push.sh <folder with a Dockerfile>
set -euo pipefail

REGISTRY="${REGISTRY:-localhost:5555}"
IMAGE="fraud-detector:v1"

docker build -t "$IMAGE" "${1:-.}"
docker tag "$IMAGE" "$REGISTRY/$IMAGE" # a second name for the same image
docker push "$REGISTRY/$IMAGE"         # this is what uploads it

curl -fsS "http://$REGISTRY/v2/fraud-detector/tags/list"
