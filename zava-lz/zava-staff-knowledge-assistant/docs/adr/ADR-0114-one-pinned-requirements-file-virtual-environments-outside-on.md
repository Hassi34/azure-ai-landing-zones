# ADR-0114: One pinned requirements file; virtual environments outside OneDrive

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — repository |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0016: Exact version pins per repository](../../../zava-platform/docs/adr/ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md) |

## Context and problem statement

The three Python tools share most dependencies. The working copy lives in OneDrive, where virtual environments and caches must not be created.

## Considered options

- **Single `requirements.txt` with exact pins of releases at least two weeks old** (chosen)
- Per-folder requirements
- pyproject.toml with an installed package
- Lock file with hashes

## Decision outcome

Chosen option: **Single `requirements.txt` with exact pins of releases at least two weeks old**.

- Pins: azure-ai-projects 2.10.0, azure-ai-evaluation 1.18.10, azure-identity 1.27.0, azure-storage-blob 12.31.1, requests 2.34.2, PyYAML 6.0.3. Transitive versions resolve at install; the pipeline records `pip freeze`.
- Code runs from source with `PYTHONPATH=common:knowledge:agent:evaluation` (ADR-0118); local runs keep the venv and `PYTHONPYCACHEPREFIX` outside the folder.

### Consequences

- Good: Small, reviewable dependency surface; no build artifacts in OneDrive.
- Bad: Transitive dependencies can move between runs; a hashed lock file is the next step if that bites.
