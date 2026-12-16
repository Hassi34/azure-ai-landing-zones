# ADR-0109: Container registry: Basic per environment with managed identity pull

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — hosting |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0108: Container Apps on the Consumption workload profile, scale to zero](ADR-0108-container-apps-on-the-consumption-workload-profile-scale-to-.md)<br>[portal ADR-0115: Build once: image and SPA artifacts deployed with the apply service connection](ADR-0115-build-once-image-and-spa-artifacts-deployed-with-the-apply-s.md)<br>[portal ADR-0008: Portal dev and prod in separate resource groups](ADR-0008-portal-dev-and-prod-in-separate-resource-groups.md) |

## Context and problem statement

The backend image needs a registry the container app can pull from. Private endpoints and most hardening
features need Premium (about $50/month per registry), which alone would exceed the portal's budget.

## Considered options

- **ACR Basic per environment, public endpoint, Entra only** (chosen)
- **ACR Premium with private endpoint**
- **One shared registry for dev and prod**
- **Public registry**

## Decision outcome

Chosen option: **ACR Basic per environment, public endpoint, Entra only**.

- `crportal<env>eus2<sfx>` in the environment's resource group: Basic, admin user off, anonymous pull off.
- The backend pulls with its identity (*AcrPull*); the identity that runs the apply (vending's
  `id-portal-apply-<env>-eus2-001`) gets *AcrPush* for the deploy stage.
- One registry per environment keeps dev and prod rights apart (portal ADR-0008).
- Images are scanned with Trivy in the build stage instead of Defender for Containers.

### Consequences

- Good: About $5/month per registry.
- Good: No passwords.
- Bad: Public endpoint (Entra-protected); checkov findings CKV_AZURE_139, 163–167, 233, 237 are Premium features, accepted in the baseline. Production: Premium with private endpoint and dedicated data endpoints.
