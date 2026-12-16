# Sourced by contracts.sh and drift.sh (ai-platform ADR-0181, ADR-0185).

# backend_init <state key>: terraform init in the current folder against the environment's state container,
# with the BACKEND_* variables of vg-aigw-<env> (the same settings as
# zava-platform/pipelines/templates/steps/terraform-init.yml).
backend_init() {
  terraform init -reconfigure -input=false \
    -backend-config="tenant_id=${BACKEND_TENANT_ID}" \
    -backend-config="subscription_id=${BACKEND_SUBSCRIPTION_ID}" \
    -backend-config="resource_group_name=${BACKEND_RESOURCE_GROUP_NAME}" \
    -backend-config="storage_account_name=${BACKEND_STORAGE_ACCOUNT_NAME}" \
    -backend-config="container_name=${BACKEND_CONTAINER_NAME}" \
    -backend-config="key=$1" \
    -backend-config="use_azuread_auth=${BACKEND_USE_AZUREAD_AUTH}" \
    -backend-config="use_oidc=true"
}

# list_contracts <config env dir>: the access contracts, one per line: every
# <env>/access-contracts/<use-case>.tfvars (*.tfvars.example never), as `task contracts` and
# gateway/scripts/ci/check-config.sh find them. Fails on a name that isn't lowercase letters, digits and hyphens.
list_contracts() {
  local name
  [[ -d "$1/access-contracts" ]] || return 0
  find "$1/access-contracts" -maxdepth 1 -type f -name '*.tfvars' -exec basename {} .tfvars \; | sort |
    while IFS= read -r name; do
      if [[ ! "$name" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
        echo "##vso[task.logissue type=error]access contract file name '$name' must be lowercase letters, digits and hyphens" >&2
        return 1
      fi
      echo "$name"
    done
}
