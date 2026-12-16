# ADR-0056: GitFlow branches map to environments: develop → dev, main → prod

| | |
|---|---|
| Status | Accepted — amended by [platform ADR-0116: Plan with the plan identity, apply the saved plan in a deployment job](ADR-0116-plan-with-the-plan-identity-apply-the-saved-plan-in-a-deploy.md) |
| Date | 2026-11-15 |
| Scope | zava-platform — organisation-wide |
| Decided by | Zava owner (planning session) |
| Resolves | OD-08 (open decisions in docs/architecture.md) |
| Amends | [platform ADR-0017: GitFlow branching](ADR-0017-gitflow-branching.md) |

## Context and problem statement

GitFlow was chosen without saying which branches deploy where.

## Considered options

- **develop→dev, main→prod** (chosen) — plan on PR, apply on merge, approvals before prod
- **Release branch deploys prod**

## Decision outcome

Chosen option: **develop→dev, main→prod**.

| Event | Terraform run |
|---|---|
| PR into `develop` | plan against dev (canary tree for the platform layer) |
| merge into `develop` | apply to dev (canary for platform) |
| `release/*` branch | plan against prod |
| merge into `main` | apply to prod after environment approval, then tag the release |
| `hotfix/*` | as `release/*` |

### Consequences

- Good: Dev/canary always reflects `develop`; prod only changes through a release.
- Bad: Two long-lived branches to keep in sync.
