# zava-agent-portal

Shared public agent portal: React SPA on Static Web Apps, Python FastAPI backend on Container Apps, agents
through the AI gateway (A2A).

Status: **written; tested with mocks and fakes; nothing deployed.** Changes other repositories need first:
[docs/handover-to-platform.md](docs/handover-to-platform.md).

- Design: [docs/design.md](docs/design.md) · Decisions: [docs/adr/README.md](docs/adr/README.md)
- Overall architecture: [../zava-platform/docs/architecture.md](../zava-platform/docs/architecture.md)

## Layout (portal ADR-0100)

| Path | What | Checks |
|---|---|---|
| [app/frontend](app/frontend/README.md) | React 19 + TypeScript 7 SPA (Vite 8, MSAL Browser 5): agents, chat, history | `npm run typecheck`, `npm test` (Vitest), `npm run build` |
| [app/backend](app/backend/README.md) | FastAPI backend: token validation, OBO, API Center catalogue, A2A client, Cosmos DB index; Dockerfile | `ruff check`, `pytest` |
| [infra](infra/README.md) | Terraform root, one state per environment (`environments/dev|prod.tfvars`) in `sub-portal` | `terraform fmt/validate/test`, tflint |
| [pipelines](pipelines/README.md) | `portal.yml` (infra plan/apply/destroy, build, deploy), `ci.yml`; tests | `python -m unittest discover -s pipelines/tests` |
| `docs` | Design, ADRs, hand-over | — |

Root files: `.terraform-version` (1.16.5), `.tflint.hcl`, `.checkov.baseline` (reviewed, portal ADR-0116),
`.gitleaks.toml`, `.gitignore`.

## Running the checks locally

This folder sits in OneDrive: keep `node_modules`, virtual environments and `.terraform` outside it. Copy the
repository (with `zava-platform` next to it) to a scratch folder, or point the tools elsewhere:

```bash
# Terraform (needs ../zava-platform)
cd infra
TF_DATA_DIR=/tmp/portal-tfdata terraform init -backend=false
TF_DATA_DIR=/tmp/portal-tfdata terraform test

# Backend
cd app/backend
python3.13 -m venv /tmp/portal-venv && . /tmp/portal-venv/bin/activate
pip install --require-hashes -r requirements.txt -r requirements-dev.txt
ruff check . && pytest

# Frontend (in a copy outside OneDrive)
npm ci && npm run typecheck && npm test && npm run build

# Pipelines (needs PyYAML from pipelines/tests/requirements.txt and ../zava-platform)
python -m unittest discover -s pipelines/tests
```

## First deployment

1. The hand-over's steps 1–4 (vending access and providers, Graph read, firewall, gateway API Center changes).
2. Create the Azure DevOps pipelines (`zava-agent-portal-ci`, `portal`) and run `portal` on `develop`.
3. Register the outputs in identity and gateway config (redirect URI, backend principal ID; hand-over §2, §5).
4. Run `portal` on `develop` again, then `main` for prod (approval on `portal-prod`).

Teardown: run `portal` with `action: destroy` and `allowProtectedDeletes: true` on `main`, then `develop`
(platform ADR-0122).
