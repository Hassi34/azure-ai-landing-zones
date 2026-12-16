# ADR-0125: Platform-side changes for the agent portal and the staff knowledge assistant

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — connectivity, vending, identity/assignments |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0038: Landing zones change firewall rules only by PR](ADR-0038-landing-zones-change-firewall-rules-only-by-pr-to-this-repos.md)<br>[platform ADR-0043: Spoke-to-spoke traffic goes through the hub firewall](ADR-0043-spoke-to-spoke-traffic-goes-through-the-hub-firewall.md)<br>[platform ADR-0112: App role assignments live in an admin-run root](ADR-0112-app-role-assignments-live-in-an-admin-run-terraform-root.md)<br>[platform ADR-0123: Cross-landing-zone access granted by vending](ADR-0123-cross-landing-zone-access-granted-by-vending.md)<br>[platform ADR-0213: Firewall rules as one YAML file per landing zone](ADR-0213-firewall-rules-as-one-yaml-file-per-landing-zone.md) |

## Context and problem statement

The agent portal and staff knowledge assistant sessions wrote only their own repositories and listed what the
platform must change (`docs/handover-to-platform.md` in each). Their firewall rules name spoke ranges that
vending hasn't allocated yet.

## Considered options

- **Apply the changes now with pool aliases, narrow to /22s after vending** (chosen)
- **Wait for the first vending run and write exact ranges**

## Decision outcome

Chosen option: **Apply now with pool aliases**.

- Firewall: aliases (`@nonprod`, `@prod`, `@devops`…) now also resolve in network rules' destination
  addresses. `portal.yaml` gains Container Apps dependencies, registry, Resource Manager and portal → gateway
  rules; `ska.yaml` gains DevOps pool → ska private endpoints for the release jobs; `platform.yaml` gains the
  pool's npm/Node, container-image and Static Web Apps deploy egress. Each rule is narrowed to the allocated
  /22 once vending has run.
- Vending: the portal definition registers Microsoft.ContainerRegistry and declares
  `access: { hub_ampls, trace_workspace: aigw }`, like the assistant (its Reader on the gateway resource group
  also lets the portal's Terraform find APIM, API Center and the gateway Key Vault by name).
- identity/assignments: admin consent for each portal SPA (its own `access_as_user` and openid, profile,
  offline_access, User.Read), on by default; the example lists the portal pipeline identities for Graph
  `Application.Read.All` and drops the AI Search Model.Invoke entry (Search sends the key only).
- Values known only after a deployment (redirect URIs, backend principal IDs, Foundry project principals,
  contract secret readers) stay in the runbook as post-deploy steps.

### Consequences

- Good: the first build needs no further platform code changes for either application.
- Bad: until narrowed, the rules allow any non-prod (or prod) spoke where only one needs access.
