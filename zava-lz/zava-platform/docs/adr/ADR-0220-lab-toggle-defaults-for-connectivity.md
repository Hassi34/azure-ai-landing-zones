# ADR-0220: Lab toggle defaults for connectivity

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0059: Lab toggles are enable_* variables applied by a lab on/off pipeline](ADR-0059-lab-toggles-are-enable-variables-applied-by-a-lab-on-off-pip.md)<br>[platform ADR-0006: Expensive components are toggleable; foundations stay deployed](ADR-0006-expensive-components-are-toggleable-foundations-stay-deploye.md)<br>[platform ADR-0036: Azure Firewall Basic in the lab, Premium in production](ADR-0036-azure-firewall-basic-in-the-lab-premium-in-production.md)<br>[platform ADR-0070: Bastion Basic and a Windows jumpbox](ADR-0070-bastion-basic-and-a-windows-jumpbox.md) |

## Context and problem statement

Each costly connectivity component has an `enable_*` variable (platform ADR-0059).

## Considered options

- **Firewall and resolver on; Bastion and jumpbox off**
- **Everything off**

## Decision outcome

Chosen option: **Firewall and resolver on; Bastion and jumpbox off**.

`enable_firewall = true` and `enable_dns_resolver = true` (spokes need egress and DNS), `enable_bastion = false`, `enable_jumpbox = false` (switched on for admin sessions by the lab on/off pipeline). Turning the firewall off deletes its policy and rule groups (recreated from code when on).

### Consequences

- Good: Admin access costs nothing while unused.
- Bad: Firewall Basic remains the largest steady cost.
