# ADR-0015: Environment values: in-repo for platform, separate repo for the gateway

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0090: Consolidate into five repositories by owner and release cadence](ADR-0090-consolidate-into-five-repositories-by-owner-and-release-cade.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0008: Self-contained folders now, one repository per owner later](ADR-0008-self-contained-folders-now-one-repository-per-owner-later.md) |

## Context and problem statement

Environment-specific tfvars can live with the code or in a separate configuration repository. The AI
gateway reference keeps them in a private config repo because teams onboard often.

## Considered options

- **Mixed** (chosen) — platform and vending: `environments/<env>/` in the repo; AI gateway: separate config repo
- **Always in-repo**
- **Always separate config repo**

## Decision outcome

Chosen option: **Mixed**.

- `platform-landing-zone`, `subscription-vending` (and other layers by default): values in
  `environments/<env>/` inside the repository, reviewed with the code. No secrets in tfvars.
- AI gateway: values and access contracts in `ai-gateway-config`; `ai-gateway-landing-zone` holds code only.

### Consequences

- Good: Onboarding PRs from app teams don't touch gateway code.
- Bad: Gateway pipelines must check out two repositories.
