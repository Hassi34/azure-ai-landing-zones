# ADR-0115: Build once: image and SPA artifacts deployed with the apply service connection

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-agent-portal — pipelines |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [portal ADR-0114: Portal pipeline: one environment per run with infra, build and deploy stages](ADR-0114-portal-pipeline-one-environment-per-run-with-infra-build-and.md)<br>[portal ADR-0109: Container registry: Basic per environment with managed identity pull](ADR-0109-container-registry-basic-per-environment-with-managed-identi.md)<br>[portal ADR-0113: SPA: MSAL redirect sign-in, runtime config.json and a locked-down Static Web App](ADR-0113-spa-msal-redirect-sign-in-runtime-config-json-and-a-locked-d.md)<br>[platform ADR-0115: Terraform signs in with workload identity federation and ID-token refresh](../../../zava-platform/docs/adr/ADR-0115-terraform-signs-in-with-workload-identity-federation-and-id.md) |

## Context and problem statement

The backend image and the SPA must reach an environment without secrets in the pipeline, and what was tested
should be what is deployed.

## Considered options

- **Build stage publishes `spa` and `backend-image` (docker save); deploy pushes and updates with AzureCLI@2** (chosen)
- **Build and push inside the deploy job**
- **ACR Tasks (`az acr build`)**

## Decision outcome

Chosen option: **Build stage publishes `spa` and `backend-image` (docker save); deploy pushes and updates with AzureCLI@2**.

- Build (no Azure): `npm ci && npm run build` → artifact `spa`; `docker build` → `docker save | gzip` →
  artifact `backend-image`; Trivy fails the build on fixable critical vulnerabilities.
- Deploy (deployment job on `portal-<env>`): `terraform output -json` with the apply identity (shared init and
  terraform steps); `AzureCLI@2` with `sc-portal-<env>-apply` (deterministic name, so known at compile time):
  `docker load`, tag `<registry>/portal-api:<commit>`, `az acr login`, `docker push`, `az containerapp update
  --image`.
- SPA: write `config.json` from `spa_config`, read the deployment token with `az staticwebapp secrets list`
  (masked, never stored), deploy with `@azure/static-web-apps-cli@2.1.0` (`SWA_CLI_DEPLOYMENT_TOKEN`, `--env
  production`).

### Consequences

- Good: The deployed artifacts are the tested ones.
- Good: No stored secrets; workload identity federation throughout.
- Bad: The agent pool needs Docker, Node 24 and egress to npm, Docker Hub and the Trivy database (hand-over).
- Bad: The image artifact is ~100 MB per run.
