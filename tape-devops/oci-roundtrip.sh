#!/usr/bin/env bash
set -euo pipefail
TAPE="${1:?Ruta del ejecutable Tape Linux requerida}"
mkdir -p reports/oci
[[ ! -e reports/oci/extracted && ! -e reports/oci/attestations.jsonl ]] || { echo "Use a fresh reports/oci directory (preserve old evidence first)"; exit 1; }
"$TAPE" images -D ./examples/tape-local 2>&1 | tee reports/oci/images.log
"$TAPE" package -D ./examples/tape-local --output-image localhost:5000/tape-packed 2>&1 | tee reports/oci/package.log
REF=$(python - <<'PY'
import re
from pathlib import Path
s=Path('reports/oci/package.log').read_text()
m=re.search(r'created package[^\n]*?(localhost:5000/tape-packed:[A-Za-z0-9._-]+@sha256:[0-9a-f]{64})',s)
if not m: raise SystemExit('No se obtuvo referencia OCI real de Tape')
print(m.group(1))
PY
)
printf '%s\n' "$REF" | tee reports/oci/reference.txt
"$TAPE" view --image "$REF" 2>&1 | tee reports/oci/view.log
# Tape exige un destino nuevo; no crear antes.
"$TAPE" pull --image "$REF" -D ./reports/oci/extracted --attestations ./reports/oci/attestations.jsonl 2>&1 | tee reports/oci/pull.log
python tools/verify_oci.py --reference "$REF" --extracted reports/oci/extracted --attestations reports/oci/attestations.jsonl | tee reports/oci/verification.log
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  { echo '## Ciclo real Tape OCI'; echo '```'; cat reports/oci/reference.txt reports/oci/verification.log; echo '```'; } >> "$GITHUB_STEP_SUMMARY"
fi
