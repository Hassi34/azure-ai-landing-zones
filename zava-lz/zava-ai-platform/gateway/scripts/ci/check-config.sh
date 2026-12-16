#!/usr/bin/env bash
# Zava: plans every stack with the committed environment values of zava-ai-gateway-config
# (<env>/common.tfvars + <env>/<stack>.tfvars, and every <env>/access-contracts/*.tfvars) against
# mocked providers (stacks/<stack>/tests/examples.tftest.hcl). Replaces upstream's check-examples.sh.
# Run after `terraform init -backend=false` in every stack.
#   scripts/ci/check-config.sh [env...]          (default: dev prod)
#   CONFIG_DIR=<path>                            (default: ../../zava-ai-gateway-config, the config
#                                                 repository checked out next to zava-ai-platform)
set -euo pipefail
cd "$(dirname "$0")/../.." # the gateway folder (zava-ai-platform/gateway)
config="${CONFIG_DIR:-../../zava-ai-gateway-config}"
[[ -d "$config" ]] || { echo "::error::config repository not found at $config (set CONFIG_DIR)"; exit 1; }
config=$(cd "$config" && pwd)
# subscription_id isn't committed (pipelines set TF_VAR_subscription_id from vg-aigw-<env>).
sub="00000000-0000-0000-0000-000000000002"
envs=("$@"); [[ ${#envs[@]} -gt 0 ]] || envs=(dev prod)
fail=0

for env in "${envs[@]}"; do
  d="$config/$env"
  for f in "$d"/*.tfvars "$d"/access-contracts/*.tfvars; do
    [[ -e "$f" ]] || continue
    name=$(basename "$f" .tfvars)
    [[ "$name" == common ]] && continue
    stack="$name"; [[ "$f" == */access-contracts/* ]] && stack=access-contracts
    if [[ ! -d "stacks/$stack" ]]; then echo "::error file=$f::no stack stacks/$stack"; fail=1; continue; fi
    if out=$(cd "stacks/$stack" && terraform test -no-color -filter=tests/examples.tftest.hcl \
      -var-file="$d/common.tfvars" -var-file="$f" -var="subscription_id=$sub" 2>&1); then
      echo "ok    $env/${f#"$d"/}"
    else
      echo "::error file=$f::doesn't plan against stacks/$stack"; grep -E 'Error|error_message|on .* line' <<<"$out" | head -20; fail=1
    fi
  done
done
exit $fail
