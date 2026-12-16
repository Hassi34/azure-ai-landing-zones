# Zava — project context

This folder is **not a repository** and is never deployed. It exists so anyone — the owner, or Claude in a
new session days later — can pick up the Zava programme cold: why it exists, how we work, what is
built, where it is going, and what the solution looks like.

Last updated: **2026-11-16**.

## Read in this order

| # | File | Answers |
|---|---|---|
| 1 | [01-why-this-exists.md](01-why-this-exists.md) | Why was this started? What is it for? What does success look like? |
| 2 | [02-how-we-work.md](02-how-we-work.md) | The owner's standing instructions: decision style, accounts, cost, safety rules |
| 3 | [03-architecture-at-a-glance.md](03-architecture-at-a-glance.md) | The whole solution on two pages, with the key values |
| 4 | [04-progress-log.md](04-progress-log.md) | What happened, day by day; status of every folder |
| 5 | [05-trajectory.md](05-trajectory.md) | What's next, what the owner must do, the road to a running lab |
| 6 | [06-key-decisions.md](06-key-decisions.md) | The decisions that shape everything, and where all ADRs live |
| 7 | [07-resume-guide.md](07-resume-guide.md) | Practical: paths, commands, tools, gotchas, how to verify |
| — | [diagrams/index.html](diagrams/index.html) | **The way in to everything**: the animated diagrams, every network-guide section, and these documents as web pages (also opens from `index.html` in this folder) |
| — | [diagrams/13-network-guide.html](diagrams/13-network-guide.html) | The network end to end, explained from scratch: CIDR, VNets, peering, routing, firewall, DNS, with a calculator |
| [diagrams/14-setup-guide.html](diagrams/14-setup-guide.html) | **Start here to build**: the first build step by step — prerequisites in the portal and Azure DevOps, bootstrap, every pipeline, with commands (copy buttons), checks, values to fill in and teardown; tick boxes save your progress |

Open the diagrams in a browser (double-click `diagrams/index.html`); each page is a single self-contained file that works offline. They are generated from `diagrams/src` (`python3 build.py`), where `data.py` holds every value shown.

## The one-paragraph version

The owner is preparing to join a **US hospital as an AI Platform Engineer**. To rehearse, they use their own
Entra tenant **Zava** (contoso.com) as a greenfield stand-in for the hospital and build, in
**Terraform** with **Azure DevOps**, a production-shaped Azure estate following the **Cloud Adoption
Framework**: a platform landing zone (management groups, policy, hub-and-spoke network, logging), an
**AI gateway** (APIM in front of Azure OpenAI with PII anonymisation, content safety and access contracts),
**agent landing zones** (Foundry Agent Service, AI Search, Cosmos DB) and a shared **agent portal**. HIPAA
is mimicked with synthetic data only. The lab is built, explored and torn down within a day, then rebuilt on
demand. As of 2026-11-16 every layer — platform, AI gateway, agent landing zone, the agent portal and the staff
knowledge assistant — is written and tested offline; nothing has been deployed yet.

## Where things are

```text
LandingZones/
├── Enterprise-Scale/                  Microsoft reference (ALZ)            — read only
├── terraform-ai-gateway-landing-zone/ Microsoft reference (AI Citadel)     — read only
├── agent-landing-zone/                Microsoft reference (agent LZ)       — read only
└── zava-lz/
    ├── project-context/               ← you are here (not a repo)
    ├── zava-platform/            repo 1: architecture, ADRs, bootstrap, identity, platform, vending, modules, pipelines
    ├── zava-ai-platform/         repo 2: AI gateway (forked Citadel stacks), agent landing zone template, pipelines
    ├── zava-ai-gateway-config/   repo 3: gateway environment values and access contracts
    ├── zava-agent-portal/        repo 4: shared agent portal (design only)
    └── zava-staff-knowledge-assistant/  repo 5: first agent application (design only)
```

The authoritative technical documents stay in the repositories:
[architecture.md](../zava-platform/docs/architecture.md) (overall design),
each repo's `docs/design.md`, and the ADR indexes under `docs/adr/`. This folder summarises and links;
when the two disagree, the repositories win — then update this folder.

## Keeping this folder current

Update `04-progress-log.md` and `05-trajectory.md` at the end of every working session, and the diagrams
whenever names, address ranges or components change. Values in the diagrams come from the code (cited in
each diagram's footer).
