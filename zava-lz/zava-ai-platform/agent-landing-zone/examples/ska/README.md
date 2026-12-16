# examples/ska — staff knowledge assistant landing zone

> The real instance is `zava-staff-knowledge-assistant/infra` (dev and prod); this example stays as the template's test fixture.

How `zava-staff-knowledge-assistant` calls the template (ska ADR-0001–ADR-0004). In that repository this
folder becomes `infra/` and `source = "../.."` becomes the `agent-landing-zone/vX.Y.Z` git tag; the
`../../../../zava-platform/modules/naming` path becomes the `modules/naming/vX.Y.Z` tag.

- Spoke VNet and route table are looked up by their vended names; the workload resource group
  `rg-ska-<env>-eus2-001` comes from vending.
- Tags: `PHI`, `HIPAA`, `App-ska-Owners`, `clinical-apps`; criticality Tier2 (dev) / Tier1 (prod).
- One Foundry project `assistant`; prompt agents use `ai-gateway/<model>`.
- Knowledge containers `policies`, `sops`, `formulary`; SharePoint is indexed into the same AI Search.
- No Grounding with Bing (Corp-PHI); Container Apps + Durable Task Scheduler off unless human-approval
  workflows are built.

Pipeline: backend values from the variable group `vg-ska-<env>` (`-backend-config=…`), tfvars from
`environments/<env>.tfvars` (see [ska-dev.tfvars.example](ska-dev.tfvars.example)), and the access
contract key as the secret variable `TF_VAR_ai_gateway_subscription_key` in **both** the plan and the apply
job (ephemeral variables are not saved in the plan file).

Local checks (no Azure access):

```bash
export TF_DATA_DIR=<scratch>/tfdata TF_PLUGIN_CACHE_DIR=<scratch>/plugins
terraform init -backend=false && terraform validate && terraform test
```
