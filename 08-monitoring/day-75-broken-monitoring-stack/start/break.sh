#!/bin/sh
# Put three faults into a COPY of the monitoring stack, one per file.
# Try to find them yourself before you read this script.
# Usage: sh break.sh ~/monitoring-broken
set -eu
cd "$1"
if [ -e .git ] || [ -e ../day-75-broken-monitoring-stack ]; then
  echo "This looks like the original stack. Give me a copy." >&2
  exit 1
fi

change() { # change <file> <awk program>
  awk "$2" "$1" > "$1.new"
  mv "$1.new" "$1"
}

change docker-compose.yml '{ print }
  /container_name: metric-emitter/ {
    print "    command: [\"python3\", \"-m\", \"http.server\", \"5000\"]"
  }'
change prometheus.yml '{ sub(/metric-emitter:5000/, "metric-emitter:8000"); print }'
change grafana/datasources/prometheus.yml '{ sub(/:9090/, ":9091"); print }'
echo "Three files changed."
