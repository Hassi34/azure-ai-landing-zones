# ADR-0118: Shared Python code in common/ and PYTHONPATH instead of an installed package

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-staff-knowledge-assistant — repository |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |

## Context and problem statement

The knowledge, agent and evaluation tools share sign-in and settings code, and evaluation reuses the Search client.

## Considered options

- **`common/ska_common` plus one package per folder (`ska_knowledge`, `ska_agent`, `ska_eval`), run as modules with PYTHONPATH** (chosen)
- Duplicate the helpers
- Installable package (pip install -e .)

## Decision outcome

Chosen option: **`common/ska_common` plus one package per folder (`ska_knowledge`, `ska_agent`, `ska_eval`), run as modules with PYTHONPATH**.

- `python -m ska_knowledge.deploy`, `python -m ska_agent.deploy`, `python -m ska_eval.run`; unit tests per folder with `python -m unittest discover -s <folder>/tests`.
- Azure SDK imports are local to the functions that call Azure, so most tests run without credentials.

### Consequences

- Good: No build step and no egg-info in OneDrive; folders match the task layout.
- Bad: Callers must set PYTHONPATH (pipelines do; README shows it).
