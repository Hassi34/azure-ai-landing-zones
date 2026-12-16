#!/usr/bin/env bash
# Lists every directory that contains Terraform configuration (roots and modules).
# Usage: scripts/ci/tf-dirs.sh   (one directory per line; task lint and pipelines/ci.yml run tflint in each)
set -euo pipefail
cd "$(dirname "$0")/../.." # the gateway folder (zava-ai-platform/gateway)
git ls-files -co --exclude-standard -- '*.tf' | while IFS= read -r p; do if [[ -e "$p" ]]; then dirname "$p"; fi; done | sort -u
