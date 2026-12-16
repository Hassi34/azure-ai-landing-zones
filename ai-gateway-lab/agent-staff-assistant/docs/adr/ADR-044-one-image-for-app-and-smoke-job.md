# ADR-044: One image for the app and the smoke-test job

- **Status:** Accepted
- **Date:** 2026-11-29
- **Deciders:** App team
- **Related:** ADR-012 (build once, promote the digest), ADR-023 (privacy proven by tests), brief §5.9 and §5.11

## Context

The smoke test (T1, T3–T6, T8, T11) must run inside the app's VNet, as a Container Apps job in the same environment as the
app. It could ship as its own image or inside the app's image.

In one sentence: *the digest that passed the test is the digest that serves.* Like a flight recorder that is part of
the plane: you cannot fly one plane and test another.

## Decision

- `agents/staff-assistant/Dockerfile` is built from the agent's own folder and contains two packages:
  `staff_assistant` (default command `python -m staff_assistant`) and `smoke` (`agents/staff-assistant/smoke`; the
  job's command is `python -m smoke`). Every container agent of the workload follows the same rule with its own image
  and smoke package (aiplz-platform ADR-052).
- CD builds once, pushes `staff-assistant:<Build.BuildId>`, deploys **by digest** to both the app and the job
  (`infra/container-agents.tf`: the same `var.images["staff-assistant"]`), runs the job, and only then moves the
  agent's `env-<env>` tag (§5.9).
- The `smoke` package does not import `staff_assistant`: an app bug cannot hide a gateway failure. It does call the
  app once (when `APP_URL` is set) to prove the whole chain.
- The image is multi-stage: dependencies are installed from a hash-locked requirements file, wheels only, in a build
  stage; the runtime stage holds the virtual environment and the code, runs as uid 10001, and has no compiler.

## Consequences

- One build, one scan, one registry repository, one digest to promote per agent. Prod runs exactly what dev tested.
- The test code ships in the production image (about 30 KB of Python with no extra dependencies). It has no listener
  and runs only as the job's command.
- `.dockerignore` is an allow-list, so infra files, pipelines and local state never enter the build context.

## Alternatives considered

- **A separate smoke image:** two builds, two digests to keep in step, and a test that could pass against an image
  that was never deployed. Rejected.
- **Running the tests from the pipeline agent:** the hosted agent is on the internet and cannot reach the private
  gateway, which is the point (page 13). Rejected.
