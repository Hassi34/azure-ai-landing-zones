#!/usr/bin/env bash
# Plan or apply every access contract of one gateway environment (ai-platform ADR-0181).
# One Terraform state per contract (access-contracts/<use-case>.tfstate).
#
#   contracts.sh plan  <config env dir> <plan dir> <json dir> [-destroy]
#       plans each contract to <plan dir>/<use-case>.tfplan (JSON in <json dir>), lists the contracts
#       with changes in <plan dir>/changed.txt and sets the step output HAS_CHANGES
#   contracts.sh apply <plan dir>
#       applies <plan dir>/<use-case>.tfplan for every contract in <plan dir>/changed.txt
#
# Run in gateway/stacks/access-contracts as the plan or apply identity
# (zava-platform/pipelines/templates/steps/terraform.yml), with the BACKEND_* variables of
# vg-aigw-<env> in the environment and TF_VAR_subscription_id set.
set -euo pipefail
# shellcheck source=common.sh
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

plan() {
  local config="$1" plans="$2" json="$3" flag="${4:-}" uc code changes=false
  mkdir -p "$plans" "$json"
  : > "$plans/changed.txt"
  list_contracts "$config" > "$json/contracts.txt"
  [[ -s "$json/contracts.txt" ]] || echo "no access contracts in $config/access-contracts"
  while IFS= read -r uc <&3; do
    echo "##[group]$uc"
    backend_init "access-contracts/$uc.tfstate"
    set +e
    terraform plan -lock=false -detailed-exitcode $flag -out="$plans/$uc.tfplan" \
      -var-file="$config/common.tfvars" -var-file="$config/access-contracts/$uc.tfvars"
    code=$?
    set -e
    echo "##[endgroup]"
    if [[ "$code" -eq 1 ]]; then
      echo "##vso[task.logissue type=error]plan failed for access contract $uc"
      exit 1
    fi
    terraform show -json "$plans/$uc.tfplan" > "$json/$uc.json"
    if [[ "$code" -eq 2 ]]; then
      echo "$uc" >> "$plans/changed.txt"
      changes=true
    fi
  done 3< "$json/contracts.txt"
  echo "contracts with changes: $(tr '\n' ' ' < "$plans/changed.txt")"
  echo "##vso[task.setvariable variable=HAS_CHANGES;isOutput=true]$changes"
}

apply() {
  local plans="$1" uc
  while IFS= read -r uc <&3; do
    [[ -n "$uc" ]] || continue
    echo "##[group]$uc"
    backend_init "access-contracts/$uc.tfstate"
    terraform apply -input=false "$plans/$uc.tfplan"
    echo "##[endgroup]"
  done 3< "$plans/changed.txt"
}

case "${1:-}" in
  plan) shift; [[ $# -ge 3 ]] || { echo "usage: $0 plan <config env dir> <plan dir> <json dir> [-destroy]" >&2; exit 2; }; plan "$@" ;;
  apply) shift; [[ $# -eq 1 ]] || { echo "usage: $0 apply <plan dir>" >&2; exit 2; }; apply "$@" ;;
  *) echo "usage: $0 plan|apply ..." >&2; exit 2 ;;
esac
