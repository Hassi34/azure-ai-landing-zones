# 5. Trajectory — where this is going

## Roadmap

```text
 DONE ──────────────────────────────────────────────────────────────── NEXT ──────────────── LATER
 design (OD-01…50)   platform + gateway + agent LZ   portal + ska code      first build (owner     run, learn, tear down,
 five repos          code, pipelines, all tested     pipeline gaps closed   approves each step)    rebuild; hospital notes
                                                     hand-overs integrated
                                                     vectors off (OD-51)
```

### 1. Finish the code — done 2026-11-16

The agent portal and staff knowledge assistant are written; pipeline gaps closed; hand-overs integrated. AI
Search embeddings: vectors off for now (owner's decision OD-51, ska ADR-0120); on 2026-11-26 the owner chose how
they come back (OD-52, ska ADR-0121: custom Web API skill + vectorizer → gateway adapter, key + token), waiting
on a Security-Ops-approved network entry. What follows below
was the plan for this step, kept for reference.

- **Agent portal** (`zava-agent-portal`): React + TypeScript (Vite, MSAL) SPA on Static Web Apps
  Standard; Python FastAPI backend on Container Apps in the vended portal spoke; Cosmos DB serverless
  conversation index; agent discovery from API Center filtered by app role; OBO to the gateway; Terraform
  for its resources; pipelines. Design: portal ADR-0001–0011.
- **Staff knowledge assistant** (`zava-staff-knowledge-assistant`): the landing-zone instance (from the
  agent-landing-zone template, pinned by tag), the agent definition(s), the indexer for synthetic Blob
  documents and SharePoint (with permissions), the evaluation set (~50 Q&A + ~10 refusal/trimming cases),
  pipelines. Design: ska ADR-0001–0005.
- Pipeline gaps: gateway-config CI; gateway drift; the checkov parse issue.
- Done by parallel sessions on 2026-11-16 (agent-portal, ska-assistant, ai-pipelines).

### 2. Owner prerequisites before the first build

1. Azure DevOps organization name (and a short-lived PAT with the scopes in `bootstrap/README.md`).
2. Create `sub-canary`, `sub-aigw-dev`, `sub-aigw-prod`, `sub-ska-dev`, `sub-ska-prod`, `sub-portal`; put their
   IDs in `bootstrap.auto.tfvars` (canary) and the vending definition files.
3. Elevate access (Global Admin → Owner on the Tenant Root Group) for the bootstrap run.
4. After identity: persona group object IDs and alert/security mailboxes in `platform/environments/*`.
5. Create the Entra AuditLogs diagnostic setting by hand (platform ADR-0211).
6. Consider upgrading `sub-platform` to pay-as-you-go before the trial credit runs out.

### 3. First build (each step needs the owner's go-ahead)

Order in [runbook-lab-lifecycle.md](../zava-platform/docs/runbook-lab-lifecycle.md): bootstrap phase 1
(local) → identity → platform (governance canary → governance prod → management → connectivity) → Entra
audit export → vending → bootstrap phase 2 → identity/assignments → gateway dev → agent LZ ska dev →
optional prod. Then the live checks: LLM-log test (ai-platform ADR-0028), Foundry → internal APIM, App
Insights link, policy enforcement switched to Default (canary first).

### 4. Operate the lab

Build → learn → tear down the cost layers the same day (agent LZs and gateway destroyed; hub firewall and
resolver switched off) → rebuild on demand. ≈ $75/day with everything on.

### 5. Towards the hospital

Each repo documents a **production profile** next to the lab profile (Firewall Premium, DDoS, APIM
Premium/PremiumV2, ASE v3 keyless usage pipeline, CMK, Entra P1/P2 with PIM and Conditional Access,
Sentinel, Front Door + WAF, DR region). The ADRs are the talking points.

## Open risks to watch

R16 Foundry managed agents reaching the internal APIM · R17 cost (handled by the lifecycle) · R18 code only
mock-tested until the first real plan · trial credit ends → `sub-platform` disabled until upgraded.
