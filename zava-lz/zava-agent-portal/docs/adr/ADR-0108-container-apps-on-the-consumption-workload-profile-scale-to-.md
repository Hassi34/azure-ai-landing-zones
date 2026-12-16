# ADR-0108: Container Apps on the Consumption workload profile, scale to zero

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — hosting |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0007: Portal backend in Container Apps inside a vended portal spoke](ADR-0007-portal-backend-in-container-apps-inside-a-vended-portal-spok.md)<br>[portal ADR-0101: Backend ingress restricted by the Static Web Apps linked backend](ADR-0101-backend-ingress-restricted-by-the-static-web-apps-linked-bac.md)<br>[platform ADR-0122: Build the whole lab, then tear down the cost layers within a day; rebuild on demand](../../../zava-platform/docs/adr/ADR-0122-build-the-whole-lab-then-tear-down-the-cost-layers-within-a-day.md) |

## Context and problem statement

portal ADR-0007 places the backend in a VNet-integrated Container Apps environment. Plan, size and scaling
were open; the lab is torn down daily (platform ADR-0122) and has a $50/month budget for both environments.

## Considered options

- **Workload-profiles environment, Consumption profile only, 0.25 vCPU / 0.5 GiB, 0–2 replicas** (chosen)
- **Dedicated workload profile**
- **Always one replica**

## Decision outcome

Chosen option: **Workload-profiles environment, Consumption profile only, 0.25 vCPU / 0.5 GiB, 0–2 replicas**.

- `cae-portal-<env>-eus2-001`: workload profiles with only `Consumption`, external, VNet-integrated in
  `snet-portal-<env>-eus2-001-aca` (/24, delegated, vended route table → hub firewall), logs to Azure Monitor
  (the platform's diagnostic-settings policy routes them). Azure names the managed `ME_…` group (tag-policy
  exempt).
- `ca-portal-api-<env>-eus2-001`: single revision mode, port 8000, HTTP startup/liveness/readiness probes on
  `/healthz`, HTTP scale rule at 20 concurrent requests, min 0 / max 2 replicas (prod max 3).
- Terraform creates the app with Microsoft's hello-world image and ignores image changes afterwards; the app
  pipeline deploys the real image (portal ADR-0115).

### Consequences

- Good: No charge while idle; the lab budget holds.
- Good: UDR egress through the hub firewall is supported on workload profiles.
- Bad: Cold start after idle (seconds) on the first request.
- Bad: **Unverified:** the first revision runs the placeholder image, which doesn't listen on 8000, so it is unhealthy until the deploy stage replaces it; provisioning is expected to succeed (azd uses the same pattern).
