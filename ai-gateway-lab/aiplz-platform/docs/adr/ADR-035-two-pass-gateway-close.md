# ADR-035: Two-pass apply made concrete the AI Citadel way

- Status: Accepted (2026-11-29)
- Repository: aiplz-platform (`modules/apim-gateway`, `stacks/gateway`)
- Refines: ADR-006 (private gateway: public access closed on the second apply)
- Amended by: ADR-050 (2026-12-07): with `foundry_agents_enabled` the second apply leaves public access on (the private
  endpoint stays) for the Foundry entrance; T9 checks that Azure's value matches the switch

## Context

Azure rejects creating an APIM v2 service with public network access disabled
(`ActivateServiceWithPrivateEndpointAccessNotAllowed`) and disabling it later needs an approved private endpoint
(`DisablingPublicNetworkAccessRequiredPrivateEndpoint`). ADR-006 decided to close it in a second apply but not how
the second apply knows it is the second. Options were a pipeline variable (pass number), a separate
`azapi_update_resource` closing it, or Citadel's existence probe.

## Decision

As in AI Citadel's `modules/apim` (citadel.md §2.2):

```hcl
data "azapi_resource" "existing" {            # Microsoft.ApiManagement/service@2024-05-01
  resource_id      = ".../providers/Microsoft.ApiManagement/service/${var.name}"
  ignore_not_found = true
}
public_network_access_enabled = !data.azapi_resource.existing.exists || var.public_network_access_enabled  # default false
```

- Pass 1 (service absent): creates APIM open, its private endpoint, roles, telemetry and named values. A `check`
  block prints that a second apply is needed.
- Pass 2: the same stack, same tfvars, applied again: the probe finds the service, the plan closes it (or keeps it
  open where `foundry_agents_enabled` is true, below).
- The pipeline's apply job applies the saved plan, re-plans with the apply identity and applies again while changes
  remain (`maxPasses: 2` for the gateway stack, ADR-033). No pipeline variable, nothing to remember.
- No later run changes it on its own; `apim_public_network_access_enabled = true` exists for troubleshooting only. The wanted
  value is `apim_public_network_access_enabled || foundry_agents_enabled`: an environment with Foundry prompt agents
  (ADR-050, dev and prod) keeps public access on after pass 2, and `/openai` then refuses every public source in its
  policy (403 `private_access_only`, T2).
- lab-down destroys the stack; the deleted service stays soft-deleted for 48 hours. The gateway stack's provider sets
  `recover_soft_deleted = true`, so the next lab-up recovers it (the probe still reports "absent", so pass 1 opens
  and pass 2 closes it again, or keeps it open where `foundry_agents_enabled` is true). `purge_soft_delete_on_destroy` stays off because purging needs
  `Microsoft.ApiManagement/locations/deletedservices/delete` on the subscription, which the pipeline identities
  do not hold.
- Amended (2026-12-12): the recovery needs `Microsoft.ApiManagement/locations/deletedservices/read` on the
  subscription. Without it azurerm's lookup of the deleted service gets 403, which it ignores, and the create fails with
  409 `ServiceAlreadyExistsInSoftDeletedState` (the first lab-up after a lab-down did). The bootstrap's custom role
  `aiplz Deleted API Management Reader` (that one action) goes to `id-aiplz-platform-apply-<env>` at subscription scope
  (`bootstrap/rbac-gateway-recovery.tf`).

## Consequences

- Good: idempotent and self-healing: a gateway left by a run that stopped after pass 1 gets its wanted public access
  (closed, or on for the Foundry entrance) from the next run of any kind.
- Good: one code path for create and update; tests cover both passes with `override_data` on the probe.
- Bad: for a few minutes between the passes the gateway accepts public traffic. Its policies still demand an Entra
  token for `app-aigw-<env>` from an onboarded identity, and the nightly lab-down removes a gateway left open. Where
  `foundry_agents_enabled` keeps it open (dev and prod), `/openai` refuses every public source with 403
  `private_access_only` (T2) and only `/foundry/openai` admits the internet, by identity (ADR-050).
- Bad: the plan identity must read the service (Reader) and the probe adds one GET per plan.
- T9 after pass 2 shows `publicNetworkAccess = Disabled`, or `Enabled` where `foundry_agents_enabled` is true.
- Confirmed (2026-12-12, again 2026-12-15): a lab-up after a lab-down recovers the soft-deleted Standard v2 service
  with this sequence, once the apply identity may read deleted services (the amendment above).

## Alternatives considered

- `lifecycle { ignore_changes = [public_network_access_enabled] }` plus `azapi_update_resource` closing it in the
  same apply (facts.md §2): one pass, but the close then hides from the azurerm resource's drift detection and
  depends on the private endpoint's approval timing within a single apply.
- A pipeline variable `pass=1|2`: state outside Terraform; a forgotten second run leaves it open.
- Azure Policy deny on APIM public access: no built-in definition exists, and it would block pass 1 (ADR-036).

## Production alternative

The same probe, or Premium (classic or v2) with VNet injection, which is private by construction (ADR-005).

## Related

ADR-006 · ADR-025 · ADR-033 · ADR-036 · test T9 · citadel.md §2.2 · facts.md §2.
