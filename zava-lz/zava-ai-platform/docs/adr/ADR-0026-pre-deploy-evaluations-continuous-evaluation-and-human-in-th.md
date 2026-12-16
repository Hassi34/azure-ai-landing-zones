# ADR-0026: Pre-deploy evaluations, continuous evaluation and human-in-the-loop

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Zava owner (planning session) |
| Related | [ai-platform ADR-0010: Keep anonymised prompt, response and tool-call traces for 30 days](ADR-0010-keep-anonymised-prompt-response-and-tool-call-traces-for-30.md) |

## Context and problem statement

AI quality and safety testing options: CI evaluations, continuous evaluation, red teaming, human approval.

## Considered options

- **Pre-deploy evals in CI** (chosen) — groundedness, relevance, safety gate releases
- **Continuous evaluation** (chosen) — sampled production traces evaluated on a schedule
- **Human-in-the-loop** (chosen) — human approval for clinical-impact actions
- **AI red teaming**

## Decision outcome

Chosen option: **Pre-deploy evals in CI + Continuous evaluation + Human-in-the-loop**.

Foundry evaluations gate agent releases in Azure DevOps; sampled traces are evaluated on a schedule; any action with clinical impact requires human approval in the workflow. Automated red teaming is not included.

### Consequences

- Good: Quality regressions blocked before release; drift spotted after.
- Bad: Evaluation datasets must be built and maintained per agent.
