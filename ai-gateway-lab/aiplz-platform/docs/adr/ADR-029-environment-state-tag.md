# ADR-029: Environment state is a tag; CD skips down environments before approval

- Status: Accepted (2026-11-29)
- Repository: aiplz-platform (`bootstrap/resource-groups.tf`, `scripts/lab_state.py`, pipeline templates)

## Context

Both environments run on demand (ADR-025): lab-up brings one up, lab-down takes it down. Between those, merges keep
arriving. A CD pipeline that applies to an environment that is down would rebuild parts of it (a gateway nobody
asked for, ≈ $0.96/hour) or fail on missing resources (gateway-config needs the APIM). It would also ask for a prod
approval for an environment nobody uses. The guide left open how a pipeline knows whether an environment is up.

## Decision

- The single source of truth is the tag **`lab-state`** (`up` | `down`) on `rg-aiplz-net-<env>-eus2`, a resource group
  that exists in both states. The bootstrap creates it `down` and ignores later changes to it.
- **Only the platform apply identity writes it** (Contributor on that resource group): lab-up sets `up` *first*,
  lab-down sets `down` *last*, so a failed teardown stays `up` and the next nightly run retries. Every pipeline
  identity can read it (Reader on that resource group, granted to all 12).
- Every CD and every CI plan starts each environment with a **gate stage**: one small job
  (`jobs/env-gate.yml`, `scripts/lab_state.py gate`) that sets the output `isUp` and writes a warning when the
  environment is down. The environment's plan stages carry
  `condition: … eq(dependencies.<gate>.outputs['gate.check.isUp'], 'true')`: a down environment is skipped *before*
  any approval is requested. Anything other than `up` counts as down.
- lab-down uses the same gate with `force` (tear down even if the tag says down).
- Platform CI gates its environment stacks too (each looks up what the stacks before it created, which an environment
  that was never built does not have); only the shared governance stack is planned and applied without a gate.

## Consequences

- Good: merges while an environment is down cost nothing and ask nothing; the next lab-up applies the latest main.
- Good: the state is visible in the portal and in `az group show`; no extra resource, file or pipeline variable.
- Good: the nightly lab-down of two down environments takes about a minute (two gate jobs).
- Bad: the tag can disagree with reality if someone changes resources by hand; lab-down `force` and lab-up both
  converge it again.
- Bad: on the first build, dev is `down` until a lab-up sets it (guide 2.5: lab-up with `platformOnly`).

## Alternatives considered

- Probe whether the APIM exists: true for the platform's gateway, but not for the agent runtime or partly built
  environments, and every repository would need to know the platform's resources.
- A pipeline variable or variable group value: needs a PAT or a pipeline with rights to edit variable groups.
- Deployment-job conditions: an approval is requested before a job's condition is evaluated.

## Production alternative

Production environments are always on. Environment metadata (owner, cost centre, criticality, maintenance window)
lives in tags and a CMDB, and pipelines read deployment freezes from a change calendar.

## Related

Brief §5.5 · ADR-025 · ADR-028 · ADR-033 · guide pages 09, 12 (2.4–2.5) and 14.
