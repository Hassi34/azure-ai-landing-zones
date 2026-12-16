# ADR-0030: Assign the policy baseline in audit mode first, then enforce

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0032: Resolve policy conflicts with narrow exemptions managed as code](ADR-0032-resolve-policy-conflicts-with-narrow-exemptions-managed-as-c.md)<br>[platform ADR-0031: Assign the HIPAA HITRUST initiative for audit at the intermediate root](ADR-0031-assign-the-hipaa-hitrust-initiative-for-audit-at-the-interme.md) |

## Context and problem statement

Assigning the full ALZ baseline with enforcement on day one can block deployments unexpectedly.

## Considered options

- **Audit first, then enforce** (chosen) — DoNotEnforce, review compliance in canary and production, enforce before the first workload
- **Enforce from day one**

## Decision outcome

Chosen option: **Audit first, then enforce**.

All ALZ and Zava assignments are first deployed with `enforcementMode = DoNotEnforce`. After
compliance review in the canary and production trees, enforcement is switched on — before the first
workload (AI gateway) is deployed.

### Consequences

- Good: Surprises surface as compliance findings, not failed deployments.
- Bad: DeployIfNotExists/Modify remediation doesn't run while not enforced.
