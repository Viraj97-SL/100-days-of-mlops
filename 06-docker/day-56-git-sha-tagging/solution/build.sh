#!/usr/bin/env bash
# Test, build, tag with the Git commit, and push.
# Usage: build.sh <app folder, a Git repository>
set -euo pipefail

APP="${1:-app}"
REGISTRY="${REGISTRY:-localhost:5555}"

# Otherwise the tag would name a commit that is not what was built.
if [ -n "$(git -C "$APP" status --porcelain)" ]; then
  echo "Uncommitted changes in $APP. Commit them first." >&2
  exit 1
fi
SHA=$(git -C "$APP" rev-parse --short HEAD)

echo "=== 1. Test ==="
python3 -m pytest -q "$APP"

echo "=== 2. Build ==="
docker build -t ml-ci-app:latest "$APP"

echo "=== 3. Tag ==="
docker tag ml-ci-app:latest "$REGISTRY/ml-ci-app:$SHA"

echo "=== 4. Push ==="
docker push "$REGISTRY/ml-ci-app:$SHA"
