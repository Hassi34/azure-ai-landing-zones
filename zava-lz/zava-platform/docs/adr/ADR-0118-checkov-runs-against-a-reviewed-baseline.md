# ADR-0118: checkov runs against a reviewed baseline

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Amends | [platform ADR-0079: High and Critical scan findings fail a PR; any secret always fails](ADR-0079-high-and-critical-scan-findings-fail-a-pr-any-secret-always.md) |

## Context and problem statement

ADR-0079 fails PRs on High/Critical findings. checkov only reports severities with a Prisma Cloud API key; offline it has none. The Microsoft AI gateway repo uses a checkov baseline file.

## Considered options

- **Baseline file; any new finding fails** (chosen)
- **Trivy config scan with severities**
- **Buy a Prisma key**

## Decision outcome

Chosen option: **Baseline file; any new finding fails**.

checkov fails on any finding not in the committed `.checkov.baseline`; accepted findings are added to the baseline by PR with a reason. gitleaks fails on any secret. Trivy (with severities) applies to container images in the repositories that build them.

### Consequences

- Good: Works offline at no cost; stricter than a severity filter.
- Bad: The baseline needs curating when checkov adds checks.
