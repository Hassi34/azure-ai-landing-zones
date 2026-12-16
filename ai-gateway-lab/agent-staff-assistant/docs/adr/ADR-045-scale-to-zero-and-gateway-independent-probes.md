# ADR-045: Scale to zero, and probes that do not depend on the gateway

- **Status:** Accepted
- **Date:** 2026-11-29
- **Deciders:** App team
- **Related:** ADR-021 (cost guardrails), ADR-025/029 (environments on demand), brief §5.5

## Context

The app is used only during study sessions, by the smoke job. Container Apps (Consumption) charges nothing for an app
at zero replicas. A new landing zone also starts before it can reach the gateway: its own CD deploys it first, because
its onboarding file can merge only once its VNet and identity exist (ADR-037), so peering, the DNS link and the
allow-list entry arrive *after* the app's first revision. On a `lab-up` the order is platform → gateway-config → agent
(`agent-staff-assistant-up` follows lab-up's `lab_prove_<env>`, ADR-047), so the app then meets an attached gateway.

In one sentence: *being alive and being useful are different questions, and only the first may decide whether the
deployment succeeds.*

## Decision

- `min_replicas = 0`, `max_replicas = 2` (variable `app_max_replicas`), HTTP scale rule at 10 concurrent requests.
- **Startup, liveness and readiness probes all use `/healthz`** (process up), not `/readyz`. A probe on the snippet
  embeddings would fail the first revision of every new environment (the gateway is not attached yet) and could hold
  the Terraform apply until the revision provisioning times out.
- `/readyz` still reports whether the snippet embeddings are loaded (200 or 503 + `Retry-After`) and tries to load them.
  The smoke job's app check polls it before asking questions, so readiness is proven by the test, not by the platform.
- The app loads the embeddings in the background at start-up and again on demand, with a 10-second cool-down after a
  failure, so it neither crashes nor hammers the gateway while it is not onboarded.

## Consequences

- An idle environment costs nothing for the app; the first question after idle waits for a cold start plus one
  embeddings call (seconds).
- A replica can receive traffic before its embeddings are loaded; it answers 503 `not_ready` with `Retry-After` until
  they are. Acceptable for an internal tool with one caller.
- `verify on the first deployment`: whether Container Apps starts a replica at revision creation for a
  `min_replicas = 0` app, and how long a scale-from-zero takes inside an internal environment.

## Alternatives considered

- **Readiness on `/readyz`:** semantically ideal, but couples the app's first deployment to an onboarding that can only
  merge after it. Rejected.
- **`min_replicas = 1`:** no cold start, but a replica running 24/7 in two environments for no users. Rejected.
