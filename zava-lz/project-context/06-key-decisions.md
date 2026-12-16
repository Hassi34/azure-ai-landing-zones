# 6. Key decisions

All decisions are ADRs (MADR style) in each repository's `docs/adr/` with an index `README.md`. They are cited
as "<repo> ADR-nnnn": platform = `zava-platform`, ai-platform = `zava-ai-platform`, gateway-config,
portal, ska.

| Repo | Index | Ranges |
|---|---|---|
| zava-platform | [docs/adr/README.md](../zava-platform/docs/adr/README.md) | 0001–0125 planning, bootstrap, identity, pipelines, cost, integration; 0130–0131 shared templates; 0200–0220 platform roots; 0250–0261 vending |
| zava-ai-platform | [docs/adr/README.md](../zava-ai-platform/docs/adr/README.md) | 0001–0034 design; 0100–0107 gateway; 0150–0162 agent LZ; 0180–0187 pipelines and integration |
| zava-ai-gateway-config | [docs/adr/README.md](../zava-ai-gateway-config/docs/adr/README.md) | 0001–0003, 0100–0102 |
| zava-agent-portal | [docs/adr/README.md](../zava-agent-portal/docs/adr/README.md) | 0001–0011 design; 0100–0119 code |
| zava-staff-knowledge-assistant | [docs/adr/README.md](../zava-staff-knowledge-assistant/docs/adr/README.md) | 0001–0005 design; 0100–0120 code |

## The decisions that shape everything

| Decision | ADR |
|---|---|
| Zava is both a blueprint and a lab; mimic a US hospital under HIPAA/HITRUST; synthetic data only | platform 0002–0004 |
| Expensive components toggleable, foundations stay; build-and-tear-down lifecycle | platform 0006, 0059, **0122** |
| Azure Repos + Pipelines, plain Terraform CLI, Managed DevOps Pool | platform 0009–0011 |
| One state account per layer; plan and apply identities per layer environment (OIDC) | platform 0012, 0013, 0115, 0116 |
| Five repositories by owner and release cadence | platform **0090** |
| One platform subscription (`sub-platform`, free trial) — ALZ lite | platform **0120** |
| Hub-and-spoke, AVNM IP pools, Firewall Basic in the lab, Private DNS Resolver | platform 0034–0040, 0067, 0074, 0214, 0215 |
| ALZ Library via AVM pattern modules; tailored ai_platform / corp_phi archetypes; DoNotEnforce first | platform 0028, 0030, 0076, 0201, 0203, 0204 |
| Subscription vending adopts hand-made subscriptions; one YAML per landing zone | platform 0054, 0085, 0250, 0251 |
| Cross-landing-zone rights declared in definitions, granted by vending | platform **0123** |
| Entra ID Free workarounds: direct user assignments, admin-run assignments root | platform 0107, **0112** |
| Gateway = fork of AI Citadel stacks; APIM Developer (dev) / StandardV2 (prod) | ai-platform 0001, 0004, 0030, 0107 |
| PII anonymisation + content safety in LLM policies; PHI-safe logging (LLM content only in the trace workspace) | ai-platform 0031, 0102, 0103; platform **0124** |
| Models gpt-5-nano + text-embedding-3-small, Data Zone Standard | ai-platform 0104 |
| Agent hosting: Foundry managed agents and Hosted Agents; landing zone owns the Foundry → gateway connection | ai-platform 0029, 0153, 0154 |
| Shared SPA portal on Static Web Apps + FastAPI backend, agents shown by app role | portal 0001–0011 |
| First workload: staff knowledge assistant in Corp-PHI | ska 0001–0005 |

## How decisions are made now

Claude decides small details (CAF, Microsoft reference repos, cheapest), records the ADR and tells the owner.
The owner decides big or costly ones in chat (latest: OD-50, the cost lifecycle; OD-51, AI Search embeddings off for now; OD-52, embeddings through a custom Web API skill with key + token, ska ADR-0121; OD-53, build agents in sub-canary while sub-platform is a free trial, platform ADR-0126).
