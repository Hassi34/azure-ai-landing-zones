# platform

Management groups, policy, management and connectivity of Zava, built from the ALZ Terraform path:
`avm-ptn-alz` + ALZ Library, `avm-ptn-alz-management`, `avm-ptn-alz-connectivity-hub-and-spoke-vnet`
(platform ADR-0027, ADR-0028, ADR-0201). Design: [../docs/design.md](../docs/design.md#4-platform).

**Status: written and tested with mocked providers (`terraform test`); nothing applied to Azure yet.**

## Roots, state and run order (platform ADR-0200)

| Order | Root | What it builds | State key (platform state account, container `<env>`) | Environments |
|---|---|---|---|---|
| 1 | [governance](governance) | management group tree, ALZ + Zava policy, ALZ custom roles, sub-platform placement, hierarchy settings, persona roles, vending's landing-zone role, exemptions | `governance.tfstate` | canary, prod |
| 2 | [management](management) | central Log Analytics workspace, AMA identity + DCRs, audit-table retention, action group + alerts, sub-platform budget | `management.tfstate` | prod |
| 3 | [connectivity](connectivity) | hub VNet, Firewall Basic + rule collection groups, DNS resolver, private DNS zones, Bastion, jumpbox, AMPLS, AVNM + IP pools, rights for vending and the DNS policies | `connectivity.tfstate` | prod |

Var files: `environments/<env>/platform.tfvars` (common) + `environments/<env>/<root>.tfvars`.
Canary runs governance only; management and connectivity are shared by both trees (platform ADR-0202).
[names](names) holds every deterministic platform name (platform ADR-0209).

```text
Tenant Root Group                         ALZ single-platform-subscription layout (platform ADR-0120)
├── zava                    root: ALZ root + HITRUST/HIPAA (audit) + healthcare tags
│   ├── zava-platform       sub-platform; platform + connectivity/identity "lite" policies (ADR-0216)
│   │   └── zava-ai-platform        ai_platform archetype (ADR-0204)
│   ├── zava-landingzones   ALZ landing zones + private DNS policies (ADR-0205)
│   │   ├── zava-corp
│   │   ├── zava-corp-phi   corp_phi archetype (ADR-0204)
│   │   └── zava-online
│   ├── zava-sandbox
│   └── zava-decommissioned
└── zava-canary             the same tree with -canary suffixes (sub-canary placed by vending)
```

## Running (pipelines do this; shown for reference)

```bash
cd platform/governance
terraform init -backend-config=<platform-prod backend settings> -backend-config="key=governance.tfstate"
terraform plan -var-file=../environments/prod/platform.tfvars -var-file=../environments/prod/governance.tfvars -out=tfplan
```

Tests (no Azure access; keep `.terraform` out of OneDrive with `TF_DATA_DIR`):

```bash
terraform init -backend=false && terraform test
```

## Lab toggles and cost (platform ADR-0059, ADR-0220)

| Variable (connectivity) | Default | Note |
|---|---|---|
| `enable_firewall` | true | Firewall Basic ≈ USD 290/month + data; off = no spoke egress, rule groups removed |
| `enable_dns_resolver` | true | one inbound endpoint (hourly charge); off = spokes can't resolve private zones |
| `enable_bastion` | false | Basic |
| `enable_jumpbox` | false | B2s Windows, auto-shutdown 19:00; uses 2 of the free trial's regional vCPUs |

Other cost guards: workspace daily cap 1 GB (ADR-0210), no DDoS plan (policy audits), no outbound resolver
endpoint, no VPN/ExpressRoute gateway, Defender plans all off except Defender for AI on AI landing zones,
AMBA-minimal alerts (ADR-0212), budget USD 420 on sub-platform with 50/80/100 % alerts.

## Mock-tested only (not verified against Azure)

- The ALZ Library content: the alz provider is mocked, so archetype overrides, custom policy JSON and
  the rollout switch's view of real assignment names are checked only by the first real plan. The
  architecture files are compared with the Terraform map; the rollout logic is tested in isolation.
- The AVM hub module is replaced by its outputs in the connectivity tests.
- Built-in role names `IPAM Pool User`, `Network Manager Read` and `Private DNS Zone Contributor`, the
  HITRUST/HIPAA initiative ID `a169a624-…` and Defender for AI policy `7e92882a-…` were checked against
  Microsoft's documentation and policy repository, not against the tenant.
- Log Analytics table names in `audit_tables` must exist in the workspace when applied.

## Before the first apply

1. Fill `persona_group_object_ids` (governance, connectivity) from `identity/` outputs, and the alert
   mailboxes (`alert_email_addresses`, `security_contact_email`) — shared mailboxes only.
2. Microsoft.Network is registered at the AVNM management groups by connectivity itself
   (`register_network_provider_on_management_groups = true`): bootstrap's management group contributor role
   carries `Microsoft.Network/register/action` (ADR-0214, ADR-0121).
3. Entra AuditLogs export (ADR-0211): an administrator creates the tenant diagnostic setting
   `diag-entra-log-mgmt-eus2-001` (category AuditLogs → `log-mgmt-eus2-001`) in Entra ID → Diagnostic settings.
4. Subscriptions already in the Tenant Root Group are moved once by hand (new ones land in Landing Zones, ADR-0208).
5. Switch `policy_enforcement_mode` to `Default` in canary, review, then prod — before the AI gateway (ADR-0030).

## Decisions

platform ADR-0200 – ADR-0220 in [../docs/adr](../docs/adr): roots (0200), AVM composition (0201), canary
scope (0202), rollout switch (0203), tailored archetypes (0204), DNS policies (0205), vending rights (0206),
persona roles (0207), hierarchy settings (0208), names module (0209), daily cap (0210), Entra export (0211),
alerts (0212), firewall rule files (0213), AVNM IPAM (0214), resolver endpoints (0215), lite policy
placement (0216), jumpbox (0217), tag policies (0218), AMPLS endpoint and private-endpoint module (0219),
toggle defaults (0220). Later: AMPLS delegation and plan reader role (0123), APIM logs without LLM logs
(0124). Built on platform ADR-0027–0053, 0059, 0062, 0063, 0067–0084, 0103, 0120.
