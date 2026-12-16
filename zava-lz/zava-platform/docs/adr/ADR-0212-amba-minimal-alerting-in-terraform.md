# ADR-0212: AMBA-minimal alerting in Terraform

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-platform — platform |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0049: Azure Monitor Baseline Alerts without Sentinel](ADR-0049-azure-monitor-baseline-alerts-without-sentinel.md) |

## Context and problem statement

Full AMBA deploys many DeployIfNotExists metric alerts per resource (each a few cents per month) and its own policy set.

## Considered options

- **AMBA-minimal** — action group, free activity-log alerts, two small metric/log alerts
- **Full AMBA policy set**

## Decision outcome

Chosen option: **AMBA-minimal**.

Management: action group `ag-mgmt-eus2-001`, activity-log alerts on workspace delete/purge and action group delete, daily-cap log alert. Connectivity: activity-log alerts on hub VNet, firewall, peering, route table, private zone, resolver and network manager changes; firewall health < 90 % (AMBA threshold). Service health: the ALZ `Deploy-SvcHealth-BuiltIn` assignment with the alert mailboxes.

### Consequences

- Good: Near-zero cost, covers the platform's single points of failure.
- Bad: Workload resources get no baseline alerts; the AMBA policy set is the production-profile option.
