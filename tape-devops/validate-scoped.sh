#!/usr/bin/env bash
# Explicit local-only allowlist, not a claim that the original suite is green.
set -euo pipefail
export GOPROXY=off GOSUMDB=off GOTOOLCHAIN=local
printf 'Scoped: loader, image, imagescanner, Git provenance (requires a clean tracked checkout).\n'
printf 'External integration groups retained in full suite: TestRegistry, TestPackager, TestUpdater, TestImageResover, TestImageCopier.\n'
go vet -mod=vendor ./...
go test -mod=vendor -count=1 -timeout=5m ./manifest/loader ./manifest/image ./manifest/imagescanner ./attest/vcs/git
python -m unittest discover -s tests_ai -v
