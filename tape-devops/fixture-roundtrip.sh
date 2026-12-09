#!/usr/bin/env bash
# A real registry and OCI fixture, entirely local. No Docker Hub or GHCR needed.
set -euo pipefail
TAPE="${1:?native tape binary required}"
FIXTURE="${2:?fixture binary required}"
mkdir -p reports/oci
"$FIXTURE" serve >reports/oci/registry.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
for n in $(seq 1 30); do
  kill -0 "$pid" || { cat reports/oci/registry.log; exit 1; }
  if curl -fsS http://127.0.0.1:5000/v2/ >/dev/null; then break; fi
  sleep 1
done
curl -fsS http://127.0.0.1:5000/v2/ >/dev/null
"$FIXTURE" seed 2>&1 | tee reports/oci/fixture.log
bash tape-devops/oci-roundtrip.sh "$TAPE"
