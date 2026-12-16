# ADR-0100: Repository layout: app, infra and pipelines; platform modules by relative path

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — repository |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0001: One shared agent portal, owned by the AI platform team](ADR-0001-one-shared-agent-portal-owned-by-the-ai-platform-team.md)<br>[platform ADR-0090: Consolidate into five repositories by owner and release cadence](../../../zava-platform/docs/adr/ADR-0090-consolidate-into-five-repositories-by-owner-and-release-cade.md)<br>[platform ADR-0088: Shared modules: naming, tags, private-endpoint, subnet-baseline, budget](../../../zava-platform/docs/adr/ADR-0088-shared-modules-naming-tags-private-endpoint-subnet-baseline.md)<br>[platform ADR-0130: Stage template takes optional multi-repository parameters](../../../zava-platform/docs/adr/ADR-0130-stage-template-takes-optional-multi-repository-parameters.md) |

## Context and problem statement

The design (portal ADR-0001, ADR-0010) fixes what the repository holds — a SPA, a backend API and
their infrastructure — but not how. The other repositories call `zava-platform/modules` either by
relative path (gateway, agent landing zone) or, in the long run, by prefixed git tag (platform ADR-0089).

## Considered options

- **`app/frontend`, `app/backend`, `infra`, `pipelines`, `docs`; modules by relative path** (chosen)
- **One folder per deployable with its own infra**
- **Modules by git tag now**

## Decision outcome

Chosen option: **`app/frontend`, `app/backend`, `infra`, `pipelines`, `docs`; modules by relative path**.

- `app/frontend` (Vite SPA), `app/backend` (FastAPI container), `infra` (one Terraform root, one state per
  environment, `environments/<env>.tfvars`), `pipelines` (Azure DevOps YAML), `docs` (design, ADRs, hand-over).
- `infra` calls `../../zava-platform/modules/{naming,tags,subnet-baseline,private-endpoint}`; pipelines
  check out `zava-platform` next to this repository (`s/zava-agent-portal`, `s/zava-platform`),
  the layout a laptop has. The switch to `?ref=modules/<name>/vX.Y.Z` happens with the other repositories.
- Repository root: `.terraform-version` (1.16.5, same as the platform), `.tflint.hcl`, `.checkov.baseline`,
  `.gitleaks.toml`, `.gitignore`.

### Consequences

- Good: One root, one state per environment: the portal deploys as a unit.
- Good: Same checkout layout and module paths as the gateway, so the shared stage template works unchanged.
- Bad: A change in `zava-platform/modules` on `main` reaches the portal on its next run (no version pin yet).
