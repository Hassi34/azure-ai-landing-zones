# 4. Progress log

## Timeline

| Date | What happened |
|---|---|
| 2026-11-14 | Studied the three Microsoft reference repos in depth. Agreed that every decision is asked first. Terraform chosen as the IaC language. |
| 2026-11-14/15 | Planning rounds in chat: ~49 open decisions (OD-01…OD-49) asked and answered — topology, management groups, network, identity, policy, gateway, agent hosting (Foundry managed agents and Hosted Agents), user channel (a single-page web app), prompt/tool-call tracing, Defender at lowest cost. Architecture and ADRs written. |
| 2026-11-15 | Owner found too many folders → researched repo topologies → **five repositories** (platform ADR-0090). Bootstrap phase 1 written; identity layer written (admin-run assignments root after Graph docs showed ownership can't assign app roles — ADR-0112). Owner changed the decision style: decide small details with CAF + cheapest, ask only big ones. Pipelines written (templates, CI, identity, drift). Owner chose the free-trial subscription as the single platform subscription `sub-platform` (ADR-0120). Four parallel sessions started: platform-lz, vending, ai-gateway, agent-lz. |
| 2026-11-16 | Sessions finished; all code verified (fmt, validate, mocked tests) and integrated (ADR indexes, design docs, checkov baseline). Platform and vending pipelines + bootstrap wiring (ADR-0121). **Cost decision by the owner**: build everything, tear down within a day, rebuild on demand (ADR-0122, OD-50). Cross-landing-zone rights via vending `access:` (ADR-0123). LLM logs kept out of the central workspace (ADR-0124). AI platform pipelines written by a parallel session (ai-platform ADR-0180–0184, platform ADR-0130–0131). This `project-context/` folder created. |
| 2026-11-16 (evening) | Pipeline gaps closed (gateway-config CI, nightly gateway drift, checkov parse fix; ai-platform ADR-0185, gateway-config ADR-0102). **Agent portal** and **staff knowledge assistant** written by two parallel sessions (portal ADR-0100–0119, ska ADR-0100–0119), stopped once by a usage limit and resumed. Their hand-overs integrated: firewall rules, vending access for the portal, portal admin consent, per-contract secret readers, API Center readers + `requiredRoles`, Foundry purge on destroy (platform ADR-0125, ai-platform ADR-0162, 0186, 0187). Assistant vectorisation off — the owner's decision OD-51 (ska ADR-0120). Runbook and diagrams updated. |
| 2026-11-26 | Docs and diagrams: network guide, sticky Home navigation on every page, clearer DNS / standard-setup / knowledge walk-throughs. **AI Search embeddings (OD-52):** the owner chose custom Web API skill + vectorizer → a gateway adapter API, so Search sends the contract key **and** a gateway token; the contract is unchanged (ska ADR-0121, ai-platform ADR-0188). Vectors stay off until a narrow network entry for AI Search is approved by Security-Ops (hand-over item 2). Capability hosts kept over capability settings (ai-platform ADR-0153 review). |
| 2026-11-27 | **First real build started.** Step 0 done (Owner on the Tenant Root Group granted by the other owner, sub-canary, Azure DevOps organization `contoso-healthcare`). Bootstrap phase 1 applied in part: Azure state, identities, roles and Dev Center created; fixes on the way — PAT scope list (Work Items and three more), clipboard PAT line, per-step terminal variables in the setup guide (page 14). The pool hit 0 Managed DevOps Pools quota on the free trial (not eligible for adjustment): **OD-53**, pool + Dev Center move to sub-canary (platform ADR-0126). |

## Status by folder (2026-11-16)

Legend: ✅ written + mock-tested · 📝 design only · ⏳ not started. **Nothing is deployed.**

| Folder | Status | Tests |
|---|---|---|
| `zava-platform/bootstrap` | ✅ phase 1 (phase 2 = peering + private state, after connectivity) | 7 |
| `zava-platform/identity` + `assignments` | ✅ | 5 + 4 |
| `zava-platform/platform/governance` | ✅ | 14 |
| `zava-platform/platform/management` | ✅ | 6 |
| `zava-platform/platform/connectivity` | ✅ | 12 |
| `zava-platform/vending` + `modules/landing-zone` | ✅ (placeholder subscription IDs) | 14 + 9 |
| `zava-platform/modules` (naming, tags, private-endpoint, subnet-baseline, budget) | ✅ | 4/–/3/6/7 |
| `zava-platform/pipelines` | ✅ ci, identity, platform, vending, drift + templates (stack/varFiles/action/multi-repo) | 6+ script tests |
| `zava-ai-platform/gateway` | ✅ 6 stacks, 9 modules | ~240 |
| `zava-ai-platform/agent-landing-zone` + `examples/ska` | ✅ | 25 + 3 |
| `zava-ai-platform/pipelines` | ✅ gateway (plan/apply/destroy), CI, nightly drift | script tests |
| `zava-ai-gateway-config` | ✅ dev/prod values, 2 contracts per env (all plan cleanly), CI | via check-config |
| `zava-agent-portal` | ✅ SPA (React, MSAL), FastAPI backend, infra, pipelines | 13 Terraform + 61 pytest (+ Vitest, run by its session) |
| `zava-staff-knowledge-assistant` | ✅ infra, agent, 20 synthetic documents, index/skillset/indexer, 63-row evaluation, pipelines | 8 Terraform + 70 unit tests |

Static checks: checkov clean against each repo's reviewed `.checkov.baseline`; gitleaks; tflint.

## Known gaps (code side)

- AI Search embeddings: auth solved in code (OD-52, ska ADR-0121: custom Web API skill + vectorizer send key + token
  to the gateway's search-embeddings adapter, ai-platform ADR-0188). Vectors stay off (OD-51, ADR-0120) until AI
  Search has a network entry to the internal APIM: a narrow, key + token + source-filtered path that needs
  Security-Ops approval (ska hand-over item 2). Not verified: Search sending the header and the token together.
- Unverified offline: the portal's Docker image build, Static Web Apps header forwarding and deploy stage;
  API Center kind `a2a`; Container Apps environment needing no subscription-level right.
- Values known only after deployment: see the runbook's "Values known only after a deployment".
- Mock-tested only: ALZ Library content, built-in role and policy IDs, Foundry → internal APIM reachability,
  Log Analytics Reader enough to link App Insights across subscriptions, the ADR-0028 LLM-log test.
- Pipeline definitions for `zava-ai-platform` and first-run resource permits are manual in Azure DevOps.
