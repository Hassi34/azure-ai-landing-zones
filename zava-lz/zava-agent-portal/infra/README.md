# infra

Terraform root for one portal environment (portal ADR-0100, ADR-0111, ADR-0112). State: vending's account in
`sub-portal`, container `<env>`, key `infra.tfstate`; the pipeline passes the backend settings from
`vg-portal-<env>`. Var files: `environments/dev.tfvars`, `environments/prod.tfvars` (no IDs committed).

## What it creates (per environment, in `rg-portal-<env>-eus2-001`)

| Resource | Name | ADR |
|---|---|---|
| Subnets + NSGs in the vended spoke (`modules/subnet-baseline`) | `snet-portal-<env>-eus2-001-aca` (/24, delegated), `-pe` (/26) | 0117 |
| User-assigned identity | `id-portal-backend-<env>-eus2-001` | 0104 |
| Container registry (Basic) + AcrPull (backend), AcrPush (apply identity) | `crportal<env>eus2<sfx>` | 0109 |
| Container Apps environment (workload profiles, Consumption, external) | `cae-portal-<env>-eus2-001` | 0108 |
| Container app (placeholder image first; the pipeline deploys) | `ca-portal-api-<env>-eus2-001` | 0108, 0115 |
| Static Web App (Standard) + linked backend (AzAPI) | `stapp-portal-<env>-eus2-001` | 0101 |
| Cosmos DB serverless, database `portal`, container `conversations`, data role, private endpoint (`modules/private-endpoint`, DNS by policy) | `cosmos-portal-<env>-eus2-<sfx>`, `pep-portal-<env>-eus2-001-cosmos` | 0107 |
| Application Insights on the AI trace workspace, hub AMPLS scoped resource, Monitoring Metrics Publisher | `appi-portal-<env>-eus2-001` | 0110 |

## What it reads (by name)

`rg-portal-<env>-eus2-001`, `vnet-portal-<env>-eus2-001` and `rt-portal-<env>-eus2-001` in
`rg-portal-network-<env>-eus2-001` (vending); `sub-aigw-<env>` → APIM, API Center, gateway Key Vault
(`modules/naming` suffix), `log-aigw-trace-<env>-eus2-001`; `sub-platform` → `ampls-hub-eus2-001`;
Entra apps `app-portal-<env>`, `app-aigw-<env>`. Overrides: `gateway.subscription_id`,
`monitoring.platform_subscription_id`, `entra.*_client_id`.

## Outputs the pipeline and the hand-over use

`resource_group_name`, `static_web_app` (name, host, `redirect_uri`), `backend` (container app, registry,
image repository, identity client and principal IDs), `spa_config` (written to `/config.json`), `gateway`,
`data`, `subnets`.

## Tests

`tests/portal.tftest.hcl` — 13 runs with mocked providers: lookups by name, the dev environment end to end
(names, tags, subnets, ingress, identity, settings, linked backend, Cosmos DB, registry, monitoring, outputs),
prod, explicit IDs, without AMPLS, non-/22 spokes, missing gateway subscription and input validation.

```bash
TF_DATA_DIR=<scratch> terraform init -backend=false && TF_DATA_DIR=<scratch> terraform test
```

The lock file covers linux_amd64, darwin_arm64, darwin_amd64 and windows_amd64.
