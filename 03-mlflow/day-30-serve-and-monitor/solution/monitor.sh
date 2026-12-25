#!/usr/bin/env bash
# Exit 0 if the served model is healthy, 1 otherwise.
URL="${1:-http://localhost:5001/health}"
STATUS=$(curl -s -o /dev/null --max-time 5 -w "%{http_code}" "$URL")

if [ "$STATUS" = "200" ]; then
  echo "Endpoint is healthy (200 OK)."
else
  echo "Endpoint failed or is down (status: $STATUS)."
  exit 1
fi
