# zava-staff-knowledge-assistant

First agent application (Corp-PHI): the staff knowledge assistant of the fictional Zava General Hospital.
It answers staff questions from synthetic policies, SOPs and a small formulary, with citations, and refuses
clinical decisions and out-of-scope requests. Built on the agent landing zone template; models only through
the AI gateway.

Status: **written and tested offline; nothing deployed.** Terraform is mock-tested, Python is unit-tested,
pipelines are parsed and their template references checked. Not run against Azure or Azure DevOps.

- Design: [docs/design.md](docs/design.md) · decisions: [docs/adr/README.md](docs/adr/README.md) (ska ADR-0001–0005, 0100–0119)
- What other repositories must add: [docs/handover-to-platform.md](docs/handover-to-platform.md)
- Overall architecture: [../zava-platform/docs/architecture.md](../zava-platform/docs/architecture.md)

## Layout

| Path | What |
|---|---|
| `infra/` | Terraform root: one instance of `zava-ai-platform/agent-landing-zone` per environment, plus the release identity's data-plane roles. `environments/<env>/infra.tfvars`, state key `infra.tfstate` (ADR-0100, 0101) |
| `knowledge/documents/` | 20 synthetic Markdown documents: `policies/` (8), `sops/` (7), `formulary/` (5) (ADR-0106, 0119) |
| `knowledge/search/` | AI Search definitions: `blob/` (index, data source, skillset, indexer with integrated vectorisation through the gateway) and `sharepoint/` (permission-trimmed, off by default) (ADR-0107, 0109) |
| `knowledge/ska_knowledge/` | `python -m ska_knowledge.deploy`: corpus upload, definitions over REST, indexer runs, smoke query (ADR-0108) |
| `knowledge/sharepoint-seed/` | Synthetic content and permissions for the two SharePoint sites (uploaded by the owner) |
| `agent/` | `agent.yaml`, `instructions.md` and `python -m ska_agent.deploy` (azure-ai-projects; ADR-0103, 0104, 0105, 0116) |
| `evaluation/` | `datasets/qa.jsonl` (53), `datasets/guardrails.jsonl` (13), `thresholds.json`, `python -m ska_eval.run` (azure-ai-evaluation; ADR-0110) |
| `common/` | Sign-in (`AzurePipelinesCredential` in pipelines) and infra-output loading (ADR-0112, 0113, 0118) |
| `pipelines/` | `ci.yml`, `infra.yml` (plan / apply / destroy), `release.yml` (knowledge → agent → evaluation), templates, per-environment variables, YAML tests (ADR-0111) |
| `requirements.txt` | Pinned Python dependencies (ADR-0114) |
| `.checkov.baseline`, `.gitleaks.toml`, `.tflint.hcl`, `.terraform-version` | CI configuration (ADR-0117) |

## How it fits together

```text
infra.yml (develop → dev, main → prod after approval)
  plan_ska_<env>_infra ─► apply_ska_<env>_infra        terraform-layer.yml@zava-platform
      key SKA-ASSISTANT-LLM-KEY from the gateway Key Vault → TF_VAR_ai_gateway_subscription_key
                    │ on success
release.yml         ▼
  outputs_ska_<env> (terraform output -json) ─► release_ska_<env> (deployment job, ska-<env>)
      1 knowledge: upload changed documents → index/data sources/skillset/indexers → run → smoke query
      2 agent:     new version if agent.yaml/instructions changed → endpoint 100 % (Responses, A2A)
      3 evaluate:  ask the agent (smoke in dev, full in prod) → score → gate
```

## Running locally (no Azure needed for any of this)

Keep everything that is generated outside this OneDrive folder.

```bash
export SCRATCH=/tmp/ska; mkdir -p "$SCRATCH"
python3 -m venv "$SCRATCH/venv" && "$SCRATCH/venv/bin/pip" install -r requirements.txt
export PYTHONPATH=common:knowledge:agent:evaluation PYTHONPYCACHEPREFIX="$SCRATCH/pycache"
for s in common knowledge agent evaluation pipelines; do "$SCRATCH/venv/bin/python" -m unittest discover -s $s/tests; done
"$SCRATCH/venv/bin/python" -m ska_knowledge.deploy --environment dev --outputs pipelines/tests/fixtures/infra-outputs-dev.json --dry-run "$SCRATCH/rendered"
"$SCRATCH/venv/bin/python" -m ska_agent.deploy --environment dev --outputs pipelines/tests/fixtures/infra-outputs-dev.json --dry-run
```

Terraform (the sibling repositories must sit next to this one):

```bash
cd infra
export TF_DATA_DIR="$SCRATCH/tfdata" TF_PLUGIN_CACHE_DIR="$SCRATCH/plugins"
terraform init -backend=false && terraform fmt -check -recursive && terraform validate && terraform test
tflint --init --config "$PWD/../.tflint.hcl" && tflint --config "$PWD/../.tflint.hcl"
```

Against Azure (after the landing zone exists), with `az login` as someone holding the release roles:
`terraform output -json > "$SCRATCH/outputs.json"`, then the same modules without `--dry-run`
(`SKA_SEARCH_EMBEDDINGS_KEY` must hold the embeddings contract key).

## What was verified (2026-11-16)

| Check | Result |
|---|---|
| `terraform fmt -check`, `init -backend=false`, `validate` (infra) | pass (one upstream deprecation warning inside AVM cosmos 0.12.0) |
| `terraform test` (infra, mocked providers, plan only) | 8 / 8 runs pass |
| tflint 0.66.0 (azurerm ruleset 0.33.0) | no findings |
| checkov 3.4.5 against `.checkov.baseline` | pass (12 baselined CKV_TF_1 findings, all in the template's registry module calls) |
| gitleaks 8.30.1 (`dir` scan; no git history yet) | no leaks |
| Python unit tests (common 5, knowledge 23, agent 15, evaluation 17, pipelines 10) | 70 pass, with the pinned SDKs installed |
| JSON definitions | valid; rendered for dev and prod (dry run) |
| Pipeline YAML | parses; every `template:` reference resolves (local and `@zava-platform`) and passes only declared parameters |

**Not verified** (needs Azure / Azure DevOps): every call to Search, Storage, Foundry and the gateway; AI Search
reaching the internal APIM; the agent endpoint/A2A configuration; which identity the Search tool uses; the
SharePoint ACL preview; the pipelines in Azure DevOps; evaluation thresholds against real answers. Details in
[docs/design.md §9](docs/design.md#9-what-is-not-verified).
