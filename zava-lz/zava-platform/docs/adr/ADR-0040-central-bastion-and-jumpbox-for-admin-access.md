# ADR-0040: Central Bastion and jumpbox for admin access

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-15 |
| Scope | zava-platform — platform / identity |
| Decided by | Zava owner (planning session) |
| Related | [platform ADR-0006: Expensive components are toggleable; foundations stay deployed](ADR-0006-expensive-components-are-toggleable-foundations-stay-deploye.md) |

## Context and problem statement

There is no on-prem network; private portals and data planes need an admin path.

## Considered options

- **Central Bastion + jumpbox** (chosen) — Bastion in the hub plus a small jumpbox VM
- **P2S VPN to hub**
- **Both, toggleable**
- **Build agents only**

## Decision outcome

Chosen option: **Central Bastion + jumpbox**.

Administrators reach private resources through Azure Bastion in the hub and a jumpbox VM in a hub-attached subnet. Both are toggleable.

### Consequences

- Good: No client software; works from any browser.
- Bad: Jumpbox needs patching and hardening; per-hour cost while on.

## Open follow-ups (not decided here)

- Resolved: Bastion SKU, jumpbox OS/size and subnet — OD-07. (OD-07 → [platform ADR-0070: Bastion Basic and a Windows jumpbox](ADR-0070-bastion-basic-and-a-windows-jumpbox.md))
