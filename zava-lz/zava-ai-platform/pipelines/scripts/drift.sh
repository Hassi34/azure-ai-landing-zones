#!/usr/bin/env bash
# Drift check of one gateway environment (ai-platform ADR-0185). Plans every stack in apply order and every
# access contract with the plan identity (-lock=false). On drift it adds a plan summary to the run and
# creates or comments on the Azure Boards issue "Drift: aigw-<env>/<stack>" (or ".../access-contracts/<use-case>")
# with zava-platform's plan_summary.py and drift_issue.py. A state with no resources (torn down,
# platform ADR-0122, or never deployed) is skipped. Fails when a plan or the issue update fails.
#
#   drift.sh <env> <config env dir> <zava-platform folder>
#
# Run in zava-ai-platform/gateway as the plan identity (templates/steps/terraform.yml), with the
# BACKEND_* variables of vg-aigw-<env> in the environment and TF_VAR_subscription_id set.
set -euo pipefail
# shellcheck source=common.sh
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

[[ $# -eq 3 ]] || { echo "usage: $0 <env> <config env dir> <zava-platform folder>" >&2; exit 2; }
env="$1" config="$2" platform="$3"
gateway="$PWD"
work="${AGENT_TEMPDIRECTORY:-$(mktemp -d)}/drift-$env"
data="${TF_DATA_DIR:-$work/tfdata}"
mkdir -p "$work"
failed=()

# check <stack> <state key> <var file> <target>: plan one state and report drift on <target>.
check() {
  local stack="$1" key="$2" var_file="$3" target="$4" resources code summary
  echo "##[group]$target"
  cd "$gateway/stacks/$stack"
  export TF_DATA_DIR="$data/$stack" # one data folder per stack; contracts share theirs (-reconfigure)
  if ! backend_init "$key" > "$work/init.log" 2>&1 || ! resources=$(terraform state list); then
    cat "$work/init.log"
    failed+=("$target")
  elif [[ -z "$resources" ]]; then
    echo "$target: nothing deployed, skipped"
  else
    set +e
    terraform plan -lock=false -detailed-exitcode -input=false -out="$work/tfplan" \
      -var-file="$config/common.tfvars" -var-file="$var_file"
    code=$?
    set -e
    summary="$work/summary-${target//\//_}.md"
    if [[ "$code" -eq 0 ]]; then
      echo "$target: no drift"
    elif [[ "$code" -eq 2 ]] &&
      terraform show -json "$work/tfplan" > "$work/tfplan.json" &&
      python3 "$platform/pipelines/scripts/plan_summary.py" "$work/tfplan.json" "$summary" "Drift: $target" &&
      python3 "$platform/pipelines/scripts/drift_issue.py" "$target" "$summary"; then
      echo "##vso[task.uploadsummary]$summary"
    else
      failed+=("$target")
    fi
  fi
  echo "##[endgroup]"
}

for stack in network platform gateway-config llm-backend-onboarding; do
  [[ -f "$config/$stack.tfvars" ]] || continue
  check "$stack" "$stack.tfstate" "$config/$stack.tfvars" "aigw-$env/$stack"
done

list_contracts "$config" > "$work/contracts.txt"
while IFS= read -r uc <&3; do
  check access-contracts "access-contracts/$uc.tfstate" "$config/access-contracts/$uc.tfvars" "aigw-$env/access-contracts/$uc"
done 3< "$work/contracts.txt"

if [[ ${#failed[@]} -gt 0 ]]; then
  echo "##vso[task.logissue type=error]drift check failed for: ${failed[*]}"
  exit 1
fi
