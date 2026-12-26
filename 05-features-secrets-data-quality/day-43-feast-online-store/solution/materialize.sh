#!/usr/bin/env bash
# Copy features into the online store, up to the given date (default: now).
set -euo pipefail

END_DATE="${1:-$(date -u +%Y-%m-%dT%H:%M:%S)}"
feast materialize-incremental "$END_DATE"
