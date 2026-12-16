# ADR-0204: Tailored archetypes as library overrides of corp

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0076: Tailored policy content for the ai-platform and corp-phi archetypes](ADR-0076-tailored-policy-content-for-the-ai-platform-and-corp-phi-arc.md)<br>[platform ADR-0029: Management group hierarchy with AI platform and Corp-PHI groups](ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md)<br>[platform ADR-0048: Free CSPM plus Defender for AI services](ADR-0048-free-cspm-plus-defender-for-ai-services.md) |

## Context and problem statement

platform ADR-0076 defines the `ai-platform` and `corp-phi` policy content. The ALZ Library already assigns the guardrail initiatives at Platform and Landing Zones, mostly DoNotEnforce (`Enforce-GR-*0`).

## Considered options

- **Overrides of corp** — `ai_platform` and `corp_phi` archetype overrides with `base_archetype: corp`
- **New archetype definitions** listing every assignment

## Decision outcome

Chosen option: **Overrides of corp**.

- `ai_platform` = corp + `Enforce-GR-APIM0`, `-OpenAI0`, `-CogServ0`, `-EventHub0`, `-CosmosDb0`, `-KeyVault`,
  `-Storage0` + AI DNS policies + Defender for AI.
- `corp_phi` = corp + `Enforce-GR-OpenAI0`, `-CogServ0`, `-MachLearn0`, `-ContApps0`, `-ContReg0`, `-CosmosDb0`,
  `-Storage0`, `-KeyVault`, `-PostgreSQL0` + `Deny-Bing-Grounding` (custom: denies `Microsoft.Bing/accounts`)
  + `Enforce-PHI-Tag` (custom: `DataClassification = PHI` on subscriptions and resource groups) + Defender for AI.
- Defender for AI uses the built-in "Enable threat protection for AI workloads"
  (`7e92882a-2f8a-4991-9bc4-d3147d40abb0`) assigned as `Deploy-MDFC-AI`.
- The guardrails are enforced at these two scopes when the rollout switch is on (platform ADR-0203).

### Consequences

- Good: Library updates to corp flow into both archetypes.
- Bad: Guardrail assignments exist twice (inherited DoNotEnforce + enforced here); compliance shows both.
