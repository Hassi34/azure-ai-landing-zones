# 1. Why this exists

## The person and the goal

The owner is about to join a **US hospital as an AI Platform Engineer**. The role is to run the platform
that lets hospital teams build and use AI agents safely: landing zones, an AI gateway in front of the
models, agent hosting, identity, networking, governance and cost control, all under HIPAA.

Rather than wait for the job to start, they are rehearsing it end to end on a tenant they own.

## Zava: the stand-in hospital

**Zava** (contoso.com, the owner's own Entra tenant) plays the hospital:

- **Greenfield and cloud-only.** No on-premises network, no EHR. Separate teams are simulated (platform,
  network, security, AI platform, app teams) with their own Entra groups and least-privilege rights.
- **Regulated like a hospital.** HIPAA / HITRUST controls are built as if PHI were present (policy,
  private networking, 6-year audit retention, PII anonymisation), but **only synthetic data** is ever used.
- **Both a blueprint and a lab.** The code is shaped so it could be carried into the hospital (production
  profile documented next to the lab profile), while the lab itself runs on cheap SKUs.

## What gets built (the three layers the owner asked for)

1. **Platform landing zone** (Cloud Adoption Framework / Azure Landing Zones): management groups, Azure
   Policy, a hub-and-spoke network with firewall and private DNS, central logging, subscription vending.
2. **AI gateway** ("AI Citadel"): Azure API Management in front of Azure OpenAI in Foundry — PII
   anonymisation, content safety, per-team access contracts with token limits, usage showback,
   MCP/A2A tool and agent publishing, an API Center catalogue.
3. **Agent landing zones**: a reusable template for agent applications (Foundry Agent Service standard
   setup with AI Search, Cosmos DB, Storage), instantiated per application — first the **staff knowledge
   assistant** — plus a shared **agent portal** (single-page web app) where staff use the agents they're
   entitled to.

Three Microsoft repositories in the workspace are the references: `Enterprise-Scale` (ALZ),
`terraform-ai-gateway-landing-zone` (AI Citadel) and `agent-landing-zone`.

## What success looks like

- The owner understands every layer well enough to explain and defend each decision in the hospital — every
  decision is recorded as an ADR with options and consequences.
- The estate can be built from code by pipelines, explored, torn down within a day and rebuilt on demand
  ([platform ADR-0122](../zava-platform/docs/adr/ADR-0122-build-the-whole-lab-then-tear-down-the-cost-layers-within-a-day.md)).
- An end-to-end request works: staff member → portal → AI gateway → agent → knowledge (AI Search over
  synthetic documents and SharePoint) → anonymised model call → answer, with traces and usage recorded.

## Constraints that shape every choice

| Constraint | Consequence |
|---|---|
| Personal lab, paid by the owner | Cheapest SKU that still shows the pattern; expensive parts toggleable; build-and-tear-down lifecycle |
| Free-trial subscription with $200 credit | It became `sub-platform`, the single platform subscription (ALZ "lite"), platform ADR-0120 |
| Entra ID Free | No group-based app assignment, no Conditional Access / PIM / sign-in log export — workarounds documented (platform ADR-0107, ADR-0112) |
| Microsoft Customer Agreement (individual) billing | Landing-zone subscriptions are created by hand, then adopted by vending |
| Terraform + Azure DevOps | Azure Repos, Azure Pipelines with workload identity federation, Managed DevOps Pool |
| HIPAA, synthetic data only | Controls built as if PHI were present; PHI-tagged landing zones in Corp-PHI |
