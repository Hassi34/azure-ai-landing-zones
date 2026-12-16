# zava-platform

Platform team repository: architecture and organisation-wide decisions, bootstrap, Entra identity,
management groups, policy, management, connectivity, subscription vending, shared Terraform modules and
Azure DevOps pipeline templates.

Status: **design only** — no Terraform code yet.

| Folder | Contents |
|---|---|
| [docs](docs/architecture.md) | architecture, [ADRs](docs/adr/README.md), [design](docs/design.md), discovery |
| [bootstrap](bootstrap/README.md) | platform-layer state and identities, DevOps spoke, Managed DevOps Pool |
| [identity](identity/README.md) | Entra groups and app registrations |
| [platform](platform/README.md) | management groups, policy, management, connectivity |
| [vending](vending/README.md) | landing zone subscriptions, spokes, state and identities |
| [modules](modules/README.md) | naming, tags, private-endpoint, subnet-baseline, budget |
| [pipelines](pipelines/README.md) | shared Azure DevOps YAML templates |
