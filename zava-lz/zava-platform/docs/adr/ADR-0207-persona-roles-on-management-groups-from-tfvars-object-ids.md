# ADR-0207: Persona roles on management groups from tfvars object IDs

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0053: Full RBAC persona model with ALZ custom roles](ADR-0053-full-rbac-persona-model-with-alz-custom-roles.md)<br>[platform ADR-0052: Privileged access on Entra ID Free: break-glass, security defaults, minimal standing roles](ADR-0052-privileged-access-on-entra-id-free-break-glass-security-defa.md)<br>[platform ADR-0105: Entra security groups use the persona names](ADR-0105-entra-security-groups-use-the-persona-names.md) |

## Context and problem statement

Persona groups need standing roles (platform ADR-0053). The platform identities have no Microsoft Graph rights, so group names can't be resolved.

## Considered options

- **Object IDs in tfvars** (chosen)
- **Graph lookup** — needs Group.Read.All for platform

## Decision outcome

Chosen option: **Object IDs in tfvars**.

Defaults (each environment applies them to its own tree): Platform-Owners → Owner at root;
Platform-Contributors → Contributor at Platform; Network-Ops → ALZ Network-Management at Platform + Reader at
root; Security-Ops → ALZ Security-Operations at root; AI-Platform-Ops → Contributor at AI Platform;
FinOps-Readers → Cost Management Reader at root; Auditors → Reader at root. Groups without an object ID in
`persona_group_object_ids` are skipped. App and portal groups get their roles from vending.

### Consequences

- Good: No Graph permission for the platform layer.
- Bad: Object IDs are copied from identity/ outputs into tfvars by PR.
