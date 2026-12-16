#!/usr/bin/env bash
# Repository rules (AI Citadel's scripts/ci checks, adapted). Run from the repository root: make rules.
#   1. no terraform_remote_state: roots find each other's resources by name (naming module)
#   2. the shared root files are identical in every stack (variables.common.tf is identical lab-wide, brief 5.11)
#   3. module depth: a module may call sibling modules only, and those must call no module themselves
#   4. every policy XML file is used by Terraform, and every policy file Terraform reads exists
set -euo pipefail
cd "$(dirname "$0")/.."
fail=0
problem() { echo "rule violated: $*" >&2; fail=1; }

# 1
remote_state=$(grep -rlE --include='*.tf' 'data +"terraform_remote_state"' modules stacks || true)
[ -z "$remote_state" ] || problem "terraform_remote_state is forbidden: $remote_state"

# 2
stacks=(stacks/*/)
for shared in variables.common.tf naming.tf providers.tf terraform.tf; do
  for stack in "${stacks[@]:1}"; do
    cmp -s "${stacks[0]}${shared}" "${stack}${shared}" || problem "${stack}${shared} differs from ${stacks[0]}${shared}"
  done
done

# 3
for module in modules/*/; do
  while IFS= read -r source; do
    if [[ "$source" =~ ^[A-Za-z0-9-]+/[A-Za-z0-9-]+$ ]]; then continue; fi  # namespace/type: a provider, not a module
    if [[ "$source" == ../* ]]; then
      child="modules/${source#../}"
      if grep -qs 'source *= *"\.\./' "$child"/*.tf; then problem "$module calls $child, which calls another module (max one level)"; fi
    else
      problem "$module calls $source (modules may call sibling modules only)"
    fi
  done < <(grep -h 'source *= *"' "$module"*.tf 2>/dev/null | sed -E 's/.*source *= *"([^"]+)".*/\1/')
done

# 4
while IFS= read -r xml; do
  name=$(basename "$xml")
  grep -rqs --include='*.tf' -F "$name" stacks modules || problem "$xml is not used by any stack or module"
done < <(find policies -type f \( -name '*.xml' -o -name '*.tftpl' \))
while IFS= read -r ref; do
  [ -n "$(find policies -name "$ref" -print -quit)" ] || problem "Terraform reads $ref, which is not in policies/"
done < <(grep -rhoE --include='*.tf' '/[A-Za-z0-9_.-]+\.(xml|tftpl)"' stacks | tr -d '/"' | sort -u)

[ "$fail" -eq 0 ] && echo "OK: repository rules"
exit "$fail"
