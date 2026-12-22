#!/bin/sh
set -eu

cd /workspace/uis/website
npm run dev -- --host 0.0.0.0 --port 3000 &
website_pid=$!

cd /workspace/uis/backoffice
npm run dev -- --host 0.0.0.0 --port 3001 &
backoffice_pid=$!

cleanup() {
  kill "$website_pid" "$backoffice_pid" 2>/dev/null || true
  wait "$website_pid" "$backoffice_pid" 2>/dev/null || true
}
trap cleanup INT TERM

while kill -0 "$website_pid" 2>/dev/null && kill -0 "$backoffice_pid" 2>/dev/null; do
  sleep 1
done

cleanup
