#!/usr/bin/env bash
# R1: stack -> custom module -> AVM module. A custom module never calls another
# custom module (no relative module sources inside modules/). The shared modules of
# zava-platform are not gateway modules: modules/naming wraps
# zava-platform/modules/naming (ai-platform ADR-0100).
set -euo pipefail
cd "$(dirname "$0")/../.." # the gateway folder (zava-ai-platform/gateway)
hits=$(git ls-files -- 'modules/*.tf' 'modules/**/*.tf' | xargs grep -nE '^\s*source\s*=\s*"\.\.?/' || true)
# examples/ inside a module may call the module itself.
hits=$(grep -vE '/examples/|"(\.\./)+zava-platform/modules/' <<<"$hits" || true)
if [[ -n "$hits" ]]; then
  echo "$hits" | sed 's/^/::error::custom module calls another local module: /'
  exit 1
fi
echo "module depth OK"
