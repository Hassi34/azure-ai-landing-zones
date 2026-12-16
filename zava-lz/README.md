# Zava landing zones

Zava is a greenfield Azure estate built as a stand-in for a US hospital (HIPAA/HITRUST, synthetic
data only): platform landing zone → AI gateway → agent landing zones, in Terraform, deployed with Azure
DevOps. It is both a reusable blueprint and a lab.

Status: **Terraform written and tested with mocked providers; nothing deployed yet.** Written:
`zava-platform` (bootstrap, identity, platform, vending, modules, pipelines), `zava-ai-platform`
(gateway, agent landing zone template) and `zava-ai-gateway-config`. Design only: the agent portal and
the staff knowledge assistant. Lab lifecycle: build, learn, tear down within a day — [runbook](zava-platform/docs/runbook-lab-lifecycle.md).

Each folder below becomes one Azure Repos repository (organised by owner and release cadence —
[platform ADR-0090](zava-platform/docs/adr/README.md)).

| Repository | Owner | Purpose |
|---|---|---|
| [zava-platform](zava-platform/README.md) | Platform team | Architecture and org-wide decisions, bootstrap, Entra identity, management groups/policy/management/connectivity, subscription vending, shared modules, pipeline templates |
| [zava-ai-platform](zava-ai-platform/README.md) | AI platform team | AI gateway (forked Citadel stacks) and the agent landing zone template |
| [zava-ai-gateway-config](zava-ai-gateway-config/README.md) | AI platform team (app teams submit) | Gateway environment values and access contracts |
| [zava-agent-portal](zava-agent-portal/README.md) | AI platform team | Shared public agent portal |
| [zava-staff-knowledge-assistant](zava-staff-knowledge-assistant/README.md) | App team | First agent application + its landing zone instance |

Start with the overall architecture: [zava-platform/docs/architecture.md](zava-platform/docs/architecture.md).
