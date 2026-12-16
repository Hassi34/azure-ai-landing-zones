# functions/usage-ledger

The usage ledger function of the optional per-request usage pipeline (ADR-051): usage events from the event hub
`aiplz-usage` into `AiplzUsage_CL` in the central workspace. Off in the lab; the monitoring stack creates the function
app only with `usage_pipeline_enabled`, and the platform CD deploys this folder to it.

| File | What it is |
|---|---|
| `usage_schema.json` | The ledger's columns and the usage event field each comes from. One source: `modules/usage-pipeline` builds the table and the DCR stream from it, the function maps events with it, aiplz-gateway-config's fragment is tested against it. |
| `usage_ledger.py` | Pure logic (standard library): events → rows. Keeps only the schema's fields; a text field must be a short token, `piiEntities` labels and counts, otherwise the value is replaced and counted. |
| `function_app.py` | Python v2 model, Flex Consumption: Event Hubs trigger (identity connection `UsageEventHub`, consumer group `usage-ledger`, batches) → Logs Ingestion API (`azure-monitor-ingestion`, the function's user-assigned identity). |
| `host.json` | Extension bundle 4.x, retry (exponential, 5 attempts) so a failed upload runs the batch again. |
| `requirements.txt` | Exact pins (Python 3.12: `azure-functions` 1.x). |
| `tests/` | Unit tests (no Azure: stand-ins for the Azure packages) and the cross-repository contract with the gateway's fragment. |

Offline: `make python` from the repository root (ruff and pytest with this folder's `pyproject.toml`). Deployment:
`scripts/deploy_usage_ledger.py`, stage `platform_<env>_usage_ledger` of the CD and lab-up (packages
`.python_packages` for Linux x86_64, zip deployment, tag `usage-ledger-package` = the package's SHA-256).
