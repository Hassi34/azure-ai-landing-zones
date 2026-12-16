# Architecture decision records — zava-platform

Format: MADR-style. Status values: Proposed, Accepted, Superseded. An accepted ADR is not edited in substance; a new ADR amends or supersedes it. Numbers follow the order decisions were made.

| ADR | Title | Area | Status |
|---|---|---|---|
| [0001](ADR-0001-record-decisions-as-adrs-with-a-design-document-per-reposito.md) | Record decisions as ADRs with a design document per repository | organisation-wide | Accepted (amended) |
| [0002](ADR-0002-zava-is-both-a-reusable-blueprint-and-a-lab.md) | Zava is both a reusable blueprint and a lab | organisation-wide | Accepted |
| [0003](ADR-0003-mimic-a-us-hospital-under-hipaa-hitrust.md) | Mimic a US hospital under HIPAA / HITRUST | organisation-wide | Accepted |
| [0004](ADR-0004-synthetic-data-only-with-controls-built-as-if-phi-were-prese.md) | Synthetic data only, with controls built as if PHI were present | organisation-wide | Accepted |
| [0005](ADR-0005-monthly-cost-envelope-of-300-1-000.md) | Monthly cost envelope of $300–$1,000 | organisation-wide | Accepted |
| [0006](ADR-0006-expensive-components-are-toggleable-foundations-stay-deploye.md) | Expensive components are toggleable; foundations stay deployed | organisation-wide | Accepted (amended) |
| [0007](ADR-0007-simulate-separate-teams-assume-a-greenfield-cloud-only-hospi.md) | Simulate separate teams; assume a greenfield, cloud-only hospital | organisation-wide | Accepted |
| [0008](ADR-0008-self-contained-folders-now-one-repository-per-owner-later.md) | Self-contained folders now, one repository per owner later | organisation-wide | Accepted (amended) |
| [0009](ADR-0009-azure-repos-and-azure-devops-pipelines.md) | Azure Repos and Azure DevOps Pipelines | organisation-wide | Accepted |
| [0010](ADR-0010-run-terraform-with-the-plain-cli-in-pipelines.md) | Run Terraform with the plain CLI in pipelines | organisation-wide | Accepted |
| [0011](ADR-0011-managed-devops-pools-as-build-agents.md) | Managed DevOps Pools as build agents | organisation-wide | Accepted |
| [0012](ADR-0012-one-terraform-state-storage-account-per-layer.md) | One Terraform state storage account per layer | organisation-wide | Accepted (amended) |
| [0013](ADR-0013-plan-and-apply-identities-per-layer-and-environment.md) | Plan and apply identities per layer and environment | organisation-wide | Accepted |
| [0014](ADR-0014-canary-management-group-tree-for-the-platform-dev-and-prod-f.md) | Canary management group tree for the platform; dev and prod for workloads | organisation-wide | Accepted (amended) |
| [0015](ADR-0015-environment-values-in-repo-for-platform-separate-repo-for-th.md) | Environment values: in-repo for platform, separate repo for the gateway | organisation-wide | Accepted (amended) |
| [0016](ADR-0016-exact-version-pins-per-repository-with-automated-upgrade-prs.md) | Exact version pins per repository with automated upgrade PRs | organisation-wide | Accepted (amended) |
| [0017](ADR-0017-gitflow-branching.md) | GitFlow branching | organisation-wide | Accepted (amended) |
| [0018](ADR-0018-pr-quality-gates-lint-validate-test-drift-and-delete-guard.md) | PR quality gates: lint, validate, test, drift and delete guard | organisation-wide | Accepted (amended) |
| [0019](ADR-0019-nine-subscriptions-created-manually-under-pay-as-you-go-bill.md) | Nine subscriptions, created manually under pay-as-you-go billing | organisation-wide | Accepted (amended) |
| [0020](ADR-0020-caf-naming-with-a-short-suffix-only-where-uniqueness-require.md) | CAF naming with a short suffix only where uniqueness requires | organisation-wide | Accepted (amended) |
| [0021](ADR-0021-healthcare-tag-set-enforced-by-policy.md) | Healthcare tag set, enforced by policy | organisation-wide | Accepted |
| [0022](ADR-0022-east-us-2-primary-central-us-for-dr-designed-now-deployed-la.md) | East US 2 primary, Central US for DR (designed now, deployed later) | organisation-wide | Accepted |
| [0023](ADR-0023-existing-microsoft-365-tenant-on-entra-id-free.md) | Existing Microsoft 365 tenant on Entra ID Free | organisation-wide | Accepted |
| [0024](ADR-0024-monthly-review-of-upstream-releases.md) | Monthly review of upstream releases | organisation-wide | Accepted |
| [0025](ADR-0025-microsoft-purview-is-out-of-scope.md) | Microsoft Purview is out of scope | organisation-wide | Accepted |
| [0026](ADR-0026-bootstrap-owns-state-pipeline-identities-and-build-agents-fo.md) | Bootstrap owns state, pipeline identities and build agents for every layer | bootstrap | Accepted (amended) |
| [0027](ADR-0027-build-the-platform-with-the-alz-iac-accelerator-terraform-av.md) | Build the platform with the ALZ IaC Accelerator (Terraform, AVM) | platform / identity | Accepted |
| [0028](ADR-0028-policy-as-code-through-the-alz-terraform-path.md) | Policy as code through the ALZ Terraform path | platform / identity | Accepted |
| [0029](ADR-0029-management-group-hierarchy-with-ai-platform-and-corp-phi-gro.md) | Management group hierarchy with AI platform and Corp-PHI groups | platform / identity | Accepted (amended) |
| [0030](ADR-0030-assign-the-policy-baseline-in-audit-mode-first-then-enforce.md) | Assign the policy baseline in audit mode first, then enforce | platform / identity | Accepted |
| [0031](ADR-0031-assign-the-hipaa-hitrust-initiative-for-audit-at-the-interme.md) | Assign the HIPAA HITRUST initiative for audit at the intermediate root | platform / identity | Accepted |
| [0032](ADR-0032-resolve-policy-conflicts-with-narrow-exemptions-managed-as-c.md) | Resolve policy conflicts with narrow exemptions managed as code | platform / identity | Accepted (amended) |
| [0033](ADR-0033-microsoft-managed-encryption-keys.md) | Microsoft-managed encryption keys | platform / identity | Accepted |
| [0034](ADR-0034-hub-and-spoke-virtual-network-topology.md) | Hub-and-spoke virtual network topology | platform / identity | Accepted |
| [0035](ADR-0035-address-plan-10-100-0-0-14-with-22-spokes-from-avnm-ipam-poo.md) | Address plan 10.100.0.0/14 with /22 spokes from AVNM IPAM pools | platform / identity | Accepted (amended) |
| [0036](ADR-0036-azure-firewall-basic-in-the-lab-premium-in-production.md) | Azure Firewall Basic in the lab, Premium in production | platform / identity | Accepted |
| [0037](ADR-0037-default-deny-egress-with-per-landing-zone-allow-lists.md) | Default-deny egress with per-landing-zone allow-lists | platform / identity | Accepted |
| [0038](ADR-0038-landing-zones-change-firewall-rules-only-by-pr-to-this-repos.md) | Landing zones change firewall rules only by PR to this repository | platform / identity | Accepted |
| [0039](ADR-0039-central-private-dns-with-private-dns-resolver-and-policy-cre.md) | Central private DNS with Private DNS Resolver and policy-created records | platform / identity | Accepted (amended) |
| [0040](ADR-0040-central-bastion-and-jumpbox-for-admin-access.md) | Central Bastion and jumpbox for admin access | platform / identity | Accepted |
| [0041](ADR-0041-internal-only-workloads-except-the-public-agent-portal.md) | Internal-only workloads, except the public agent portal | platform / identity | Accepted (amended) |
| [0042](ADR-0042-no-ddos-network-protection-in-the-lab.md) | No DDoS Network Protection in the lab | platform / identity | Accepted |
| [0043](ADR-0043-spoke-to-spoke-traffic-goes-through-the-hub-firewall.md) | Spoke-to-spoke traffic goes through the hub firewall | platform / identity | Accepted |
| [0044](ADR-0044-central-log-analytics-workspace-with-per-application-applica.md) | Central Log Analytics workspace with per-application Application Insights | platform / identity | Accepted (amended) |
| [0045](ADR-0045-90-days-interactive-retention-6-years-long-term-for-audit-da.md) | 90 days interactive retention, 6 years long-term for audit data | platform / identity | Accepted (amended) |
| [0046](ADR-0046-hub-azure-monitor-private-link-scope-with-private-ingestion.md) | Hub Azure Monitor Private Link Scope with private ingestion | platform / identity | Accepted (amended) |
| [0047](ADR-0047-diagnostic-settings-are-created-by-azure-policy.md) | Diagnostic settings are created by Azure Policy | platform / identity | Accepted (amended) |
| [0048](ADR-0048-free-cspm-plus-defender-for-ai-services.md) | Free CSPM plus Defender for AI services | platform / identity | Accepted |
| [0049](ADR-0049-azure-monitor-baseline-alerts-without-sentinel.md) | Azure Monitor Baseline Alerts without Sentinel | platform / identity | Accepted |
| [0050](ADR-0050-backup-and-dr-tiers-designed-minimal-backup-deployed.md) | Backup and DR tiers designed, minimal backup deployed | platform / identity | Accepted |
| [0051](ADR-0051-entra-groups-and-app-registrations-in-a-separate-identity-st.md) | Entra groups and app registrations in a separate identity stack | platform / identity | Accepted |
| [0052](ADR-0052-privileged-access-on-entra-id-free-break-glass-security-defa.md) | Privileged access on Entra ID Free: break-glass, security defaults, minimal standing roles | platform / identity | Accepted |
| [0053](ADR-0053-full-rbac-persona-model-with-alz-custom-roles.md) | Full RBAC persona model with ALZ custom roles | platform / identity | Accepted |
| [0054](ADR-0054-adopt-manually-created-pay-as-you-go-subscriptions.md) | Adopt manually created pay-as-you-go subscriptions | vending | Accepted (amended) |
| [0055](ADR-0055-vending-creates-the-spoke-vnet-peering-and-route-table.md) | Vending creates the spoke VNet, peering and route table | vending | Accepted |
| [0056](ADR-0056-gitflow-branches-map-to-environments-develop-dev-main-prod.md) | GitFlow branches map to environments: develop → dev, main → prod | organisation-wide | Accepted (amended) |
| [0057](ADR-0057-add-iac-secret-and-image-scanning-to-ci.md) | Add IaC, secret and image scanning to CI | organisation-wide | Accepted (amended) |
| [0058](ADR-0058-short-codes-for-regions-workloads-and-subscriptions.md) | Short codes for regions, workloads and subscriptions | organisation-wide | Accepted (amended) |
| [0059](ADR-0059-lab-toggles-are-enable-variables-applied-by-a-lab-on-off-pip.md) | Lab toggles are enable_* variables applied by a lab on/off pipeline | organisation-wide | Accepted |
| [0060](ADR-0060-azurerm-4-x-floor-now-move-to-5-x-together-later.md) | azurerm 4.x floor now; move to 5.x together later | organisation-wide | Accepted |
| [0061](ADR-0061-build-layer-by-layer.md) | Build layer by layer | organisation-wide | Accepted |
| [0062](ADR-0062-budget-and-alerts-per-subscription.md) | Budget and alerts per subscription | organisation-wide | Accepted (amended) |
| [0063](ADR-0063-four-rpo-rto-tiers-aligned-with-the-criticality-tag.md) | Four RPO/RTO tiers aligned with the Criticality tag | organisation-wide | Accepted |
| [0064](ADR-0064-accept-no-sign-in-logs-in-the-audit-trail-on-entra-id-free.md) | Accept no sign-in logs in the audit trail on Entra ID Free | organisation-wide | Accepted |
| [0065](ADR-0065-our-bootstrap-serves-every-layer-the-accelerator-only-genera.md) | Our bootstrap serves every layer; the accelerator only generates platform code | bootstrap | Accepted (amended) |
| [0066](ADR-0066-shared-devops-spoke-and-agent-pool-in-the-management-subscri.md) | Shared DevOps spoke and agent pool in the Management subscription | bootstrap | Accepted (amended) |
| [0067](ADR-0067-avnm-in-connectivity-with-platform-non-prod-and-prod-ip-pool.md) | AVNM in Connectivity with platform, non-prod and prod IP pools | platform / identity | Accepted (amended) |
| [0068](ADR-0068-canary-tree-zava-canary-with-one-canary-subscription.md) | Canary tree zava-canary with one canary subscription | platform / identity | Accepted (amended) |
| [0069](ADR-0069-identity-and-security-subscriptions-are-governed-placeholder.md) | Identity and Security subscriptions are governed placeholders | platform / identity | Accepted (amended) |
| [0070](ADR-0070-bastion-basic-and-a-windows-jumpbox.md) | Bastion Basic and a Windows jumpbox | platform / identity | Accepted (amended) |
| [0071](ADR-0071-ampls-ingestion-open-first-then-privateonly-query-open.md) | AMPLS ingestion Open first, then PrivateOnly; query Open | platform / identity | Accepted |
| [0072](ADR-0072-six-year-retention-for-the-audit-table-set.md) | Six-year retention for the audit table set | platform / identity | Accepted |
| [0073](ADR-0073-custom-dns-policies-for-foundry-and-zones-the-alz-policy-mis.md) | Custom DNS policies for Foundry and zones the ALZ policy misses | platform / identity | Accepted |
| [0074](ADR-0074-accept-azure-firewall-basic-limits-in-the-lab.md) | Accept Azure Firewall Basic limits in the lab | platform / identity | Accepted |
| [0075](ADR-0075-time-boxed-exemptions-expire-after-90-days.md) | Time-boxed exemptions expire after 90 days | platform / identity | Accepted |
| [0076](ADR-0076-tailored-policy-content-for-the-ai-platform-and-corp-phi-arc.md) | Tailored policy content for the ai-platform and corp-phi archetypes | platform / identity | Accepted |
| [0077](ADR-0077-the-ai-gateway-gets-a-vended-spoke.md) | The AI gateway gets a vended spoke | vending | Accepted |
| [0078](ADR-0078-budget-amounts-per-subscription.md) | Budget amounts per subscription | organisation-wide | Accepted (amended) |
| [0079](ADR-0079-high-and-critical-scan-findings-fail-a-pr-any-secret-always.md) | High and Critical scan findings fail a PR; any secret always fails | organisation-wide | Accepted (amended) |
| [0080](ADR-0080-layers-find-each-other-by-deterministic-names-and-data-looku.md) | Layers find each other by deterministic names and data lookups | organisation-wide | Accepted |
| [0081](ADR-0081-no-environment-suffix-for-single-purpose-subscriptions.md) | No environment suffix for single-purpose subscriptions | organisation-wide | Accepted (amended) |
| [0082](ADR-0082-standard-subnet-sizes-inside-the-22-spokes.md) | Standard subnet sizes inside the /22 spokes | organisation-wide | Accepted |
| [0083](ADR-0083-bootstrap-runs-in-two-phases.md) | Bootstrap runs in two phases | bootstrap | Accepted (amended) |
| [0084](ADR-0084-hub-subnet-layout-and-jumpbox.md) | Hub subnet layout and jumpbox | platform / identity | Accepted |
| [0085](ADR-0085-vending-creates-each-landing-zone-s-state-identities-and-ser.md) | Vending creates each landing zone's state, identities and service connections | vending | Accepted (amended) |
| [0086](ADR-0086-portal-subscription-gets-two-spokes-dev-from-non-prod-prod-f.md) | Portal subscription gets two spokes: dev from non-prod, prod from prod | vending | Accepted |
| [0087](ADR-0087-billing-account-is-mosp-pay-as-you-go-manual-subscription-cr.md) | Billing account is MOSP pay-as-you-go: manual subscription creation stays | vending | Accepted |
| [0088](ADR-0088-shared-modules-naming-tags-private-endpoint-subnet-baseline.md) | Shared modules: naming, tags, private-endpoint, subnet-baseline, budget | modules | Accepted |
| [0089](ADR-0089-modules-referenced-by-azure-repos-git-source-with-semver-tag.md) | Modules referenced by Azure Repos git source with semver tags | modules | Accepted |
| [0090](ADR-0090-consolidate-into-five-repositories-by-owner-and-release-cade.md) | Consolidate into five repositories by owner and release cadence | organisation-wide | Accepted |
| [0091](ADR-0091-bootstrap-creates-the-azure-devops-project-repositories-serv.md) | Bootstrap creates the Azure DevOps project, repositories, service connections, environments and pipelines | bootstrap | Accepted (amended) |
| [0092](ADR-0092-bootstrap-and-platform-layer-state-accounts-live-in-sub-mgmt.md) | Bootstrap and platform-layer state accounts live in sub-mgmt, one per layer | bootstrap | Accepted (amended) |
| [0093](ADR-0093-identity-has-one-environment-platform-and-vending-have-canar.md) | Identity has one environment; platform and vending have canary and prod | bootstrap | Accepted |
| [0094](ADR-0094-phase-1-runs-the-managed-devops-pool-without-a-vnet.md) | Phase 1 runs the Managed DevOps Pool without a VNet | bootstrap | Accepted |
| [0095](ADR-0095-managed-devops-pool-standard-d2ads-v5-up-to-2-agents-no-stan.md) | Managed DevOps Pool: Standard_D2ads_v5, up to 2 agents, no standby | bootstrap | Accepted |
| [0096](ADR-0096-devops-spoke-uses-static-10-100-4-0-22.md) | DevOps spoke uses static 10.100.4.0/22 | bootstrap | Accepted |
| [0097](ADR-0097-platform-identities-get-custom-roles-at-the-tenant-root-grou.md) | Platform identities get custom roles at the Tenant Root Group | bootstrap | Accepted (amended) |
| [0098](ADR-0098-bootstrap-grants-microsoft-graph-permissions-to-the-identity.md) | Bootstrap grants Microsoft Graph permissions to the identity layer | bootstrap | Accepted (amended) |
| [0099](ADR-0099-you-approve-prod-applies-until-platform-owners-exists.md) | You approve prod applies until Platform-Owners exists | bootstrap | Accepted |
| [0100](ADR-0100-bootstrap-signs-in-to-azure-devops-with-a-short-lived-pat.md) | Bootstrap signs in to Azure DevOps with a short-lived PAT | bootstrap | Accepted |
| [0101](ADR-0101-bootstrap-uses-azure-verified-modules-and-terraform-1-16.md) | Bootstrap uses Azure Verified Modules and Terraform 1.16 | bootstrap | Accepted |
| [0102](ADR-0102-vending-s-apply-identity-is-an-azure-devops-project-administ.md) | Vending's apply identity is an Azure DevOps project administrator | bootstrap | Accepted |
| [0103](ADR-0103-platform-grants-vending-scoped-rights-on-landing-zone-manage.md) | Platform grants vending scoped rights on landing-zone management groups | platform / identity | Accepted |
| [0104](ADR-0104-identity-stack-assigns-app-roles-through-ownership-not-appro.md) | Identity stack assigns app roles through ownership, not AppRoleAssignment.ReadWrite.All | platform / identity | Accepted (amended) |
| [0105](ADR-0105-entra-security-groups-use-the-persona-names.md) | Entra security groups use the persona names | platform / identity | Accepted |
| [0106](ADR-0106-group-membership-is-managed-in-code.md) | Group membership is managed in code | platform / identity | Accepted (amended) |
| [0107](ADR-0107-direct-user-assignments-instead-of-group-assignment-on-entra.md) | Direct user assignments instead of group assignment on Entra ID Free | platform / identity | Accepted (amended) |
| [0108](ADR-0108-one-ai-gateway-app-registration-per-environment.md) | One AI gateway app registration per environment | platform / identity | Accepted |
| [0109](ADR-0109-one-agent-portal-app-registration-per-environment-secretless.md) | One agent portal app registration per environment, secretless backend | platform / identity | Accepted |
| [0110](ADR-0110-sharepoint-indexer-app-registration-waits-for-the-assistant.md) | SharePoint indexer app registration waits for the assistant build | platform / identity | Accepted |
| [0111](ADR-0111-break-glass-accounts-and-security-defaults-by-documented-run.md) | Break-glass accounts and Security Defaults by documented runbook | platform / identity | Accepted |
| [0112](ADR-0112-app-role-assignments-live-in-an-admin-run-terraform-root.md) | App role assignments live in an admin-run Terraform root | platform / identity | Accepted |
| [0113](ADR-0113-shared-pipeline-templates-in-zava-platform-pipelines.md) | Shared pipeline templates in zava-platform/pipelines | platform / identity | Accepted |
| [0114](ADR-0114-pipeline-tools-installed-by-script-at-pinned-versions.md) | Pipeline tools installed by script at pinned versions | platform / identity | Accepted |
| [0115](ADR-0115-terraform-signs-in-with-workload-identity-federation-and-id.md) | Terraform signs in with workload identity federation and ID-token refresh | platform / identity | Accepted |
| [0116](ADR-0116-plan-with-the-plan-identity-apply-the-saved-plan-in-a-deploy.md) | Plan with the plan identity, apply the saved plan in a deployment job | platform / identity | Accepted |
| [0117](ADR-0117-pipeline-settings-in-variable-groups-environment-values-comm.md) | Pipeline settings in variable groups; environment values committed per layer | platform / identity | Accepted |
| [0118](ADR-0118-checkov-runs-against-a-reviewed-baseline.md) | checkov runs against a reviewed baseline | platform / identity | Accepted |
| [0119](ADR-0119-nightly-drift-pipeline-raises-an-azure-boards-issue.md) | Nightly drift pipeline raises an Azure Boards issue | platform / identity | Accepted |
| [0120](ADR-0120-one-platform-subscription-on-the-free-trial-credit.md) | One platform subscription on the free-trial credit | platform / identity | Accepted |
| [0121](ADR-0121-platform-and-vending-pipelines-and-the-grants-they-need.md) | Platform and vending pipelines, one stage pair per Terraform root, and the grants they need | pipelines / bootstrap | Accepted |
| [0122](ADR-0122-build-the-whole-lab-then-tear-down-the-cost-layers-within-a-day.md) | Build the whole lab, then tear down the cost layers within a day; rebuild on demand | organisation-wide | Accepted |
| [0123](ADR-0123-cross-landing-zone-access-granted-by-vending.md) | Rights outside a landing zone's subscription are declared in its definition and granted by vending | vending / platform | Accepted |
| [0124](ADR-0124-apim-llm-logs-never-reach-the-central-workspace.md) | API Management LLM logs never reach the central workspace | governance | Accepted |
| [0125](ADR-0125-integrate-the-portal-and-assistant-hand-overs-on-the-platform-side.md) | Platform-side changes for the agent portal and the staff knowledge assistant | connectivity, vending, identity/assignments | Accepted |
| [0126](ADR-0126-build-agents-in-sub-canary-while-sub-platform-is-a-free-trial.md) | Build agents in sub-canary while sub-platform is a free trial | bootstrap | Accepted |
| [0130](ADR-0130-stage-template-takes-optional-multi-repository-parameters.md) | Stage template takes optional multi-repository parameters | pipelines | Accepted |
| [0131](ADR-0131-delete-guard-protects-the-ai-services-that-hold-state.md) | Delete guard protects the AI services that hold state | pipelines | Accepted |
| [0200](ADR-0200-three-platform-roots-governance-management-connectivity.md) | Three platform roots: governance, management, connectivity | platform | Accepted |
| [0201](ADR-0201-compose-the-avm-pattern-modules-directly-with-the-alz-librar.md) | Compose the AVM pattern modules directly with the ALZ Library | platform | Accepted |
| [0202](ADR-0202-canary-runs-governance-only-management-and-connectivity-are-.md) | Canary runs governance only; management and connectivity are shared | platform | Accepted |
| [0203](ADR-0203-policy-rollout-switch-over-every-library-assignment.md) | Policy rollout switch over every library assignment | platform | Accepted |
| [0204](ADR-0204-tailored-archetypes-as-library-overrides-of-corp.md) | Tailored archetypes as library overrides of corp | platform | Accepted |
| [0205](ADR-0205-private-dns-policies-at-landing-zones-and-ai-platform.md) | Private DNS policies at Landing Zones and AI Platform | platform | Accepted |
| [0206](ADR-0206-vending-s-rights-landing-zone-owner-role-hub-peering-role-ip.md) | Vending's rights: landing-zone owner role, hub peering role, IP pool roles | platform | Accepted |
| [0207](ADR-0207-persona-roles-on-management-groups-from-tfvars-object-ids.md) | Persona roles on management groups from tfvars object IDs | platform | Accepted |
| [0208](ADR-0208-new-subscriptions-land-in-landing-zones-management-group-cre.md) | New subscriptions land in Landing Zones; management group creation needs authorization | platform | Accepted |
| [0209](ADR-0209-one-names-module-for-all-platform-roots.md) | One names module for all platform roots | platform | Accepted |
| [0210](ADR-0210-daily-cap-of-1-gb-on-the-central-workspace-in-the-lab.md) | Daily cap of 1 GB on the central workspace in the lab | platform | Accepted |
| [0211](ADR-0211-entra-audit-log-export-is-created-by-an-administrator.md) | Entra audit log export is created by an administrator | platform | Accepted |
| [0212](ADR-0212-amba-minimal-alerting-in-terraform.md) | AMBA-minimal alerting in Terraform | platform | Accepted |
| [0213](ADR-0213-firewall-rules-as-one-yaml-file-per-landing-zone.md) | Firewall rules as one YAML file per landing zone | platform | Accepted |
| [0214](ADR-0214-avnm-for-ip-address-management-only.md) | AVNM for IP address management only | platform | Accepted |
| [0215](ADR-0215-dns-resolver-inbound-endpoint-only-gateway-and-outbound-subn.md) | DNS resolver inbound endpoint only; gateway and outbound subnets reserved | platform | Accepted |
| [0216](ADR-0216-alz-lite-policy-placement-at-platform.md) | ALZ lite policy placement at Platform | platform | Accepted |
| [0217](ADR-0217-jumpbox-as-plain-azurerm-resources-on-a-b2s-vm.md) | Jumpbox as plain azurerm resources on a B2s VM | platform | Accepted |
| [0218](ADR-0218-healthcare-tag-policies-as-custom-definitions.md) | Healthcare tag policies as custom definitions | platform | Accepted |
| [0219](ADR-0219-hub-ampls-endpoint-manages-its-own-dns-private-endpoint-modu.md) | Hub AMPLS endpoint manages its own DNS; private-endpoint module defaults to policy DNS | platform | Accepted |
| [0220](ADR-0220-lab-toggle-defaults-for-connectivity.md) | Lab toggle defaults for connectivity | platform | Accepted |
| [0250](ADR-0250-vending-is-one-root-per-environment-built-on-avm-ptn-alz-sub.md) | Vending is one root per environment built on avm-ptn-alz-sub-vending in existing-subscription mode | vending | Accepted |
| [0251](ADR-0251-landing-zones-are-defined-in-one-yaml-file-each.md) | Landing zones are defined in one YAML file each | vending | Accepted |
| [0252](ADR-0252-landing-zone-resource-groups-and-names.md) | Landing-zone resource groups and names | vending | Accepted |
| [0253](ADR-0253-spokes-take-a-22-from-the-pool-and-find-firewall-and-resolve.md) | Spokes take a /22 from the pool and find firewall and resolver by subnet | vending | Accepted |
| [0254](ADR-0254-each-landing-zone-gets-state-identities-service-connections.md) | Each landing zone gets state, identities, service connections, an environment and a variable group | vending | Accepted |
| [0255](ADR-0255-shared-modules-declare-provider-ranges-roots-pin-exactly.md) | Shared modules declare provider ranges; roots pin exactly | modules | Accepted |
| [0256](ADR-0256-budget-module-subscription-budget-plus-a-daily-anomaly-alert.md) | Budget module: subscription budget plus a daily anomaly alert, sent to Owners and a mailbox | modules | Accepted |
| [0257](ADR-0257-subnet-baseline-one-nsg-per-subnet-the-vended-route-table-no.md) | Subnet baseline: one NSG per subnet, the vended route table, no default outbound access | modules | Accepted |
| [0258](ADR-0258-rights-of-landing-zone-pipeline-identities-and-groups.md) | Rights of landing-zone pipeline identities and groups | vending | Accepted (amended) |
| [0259](ADR-0259-the-canary-landing-zone-mirrors-the-staff-knowledge-assistan.md) | The canary landing zone mirrors the staff knowledge assistant | vending | Accepted |
| [0260](ADR-0260-vending-registers-resource-providers-before-it-creates-anyth.md) | Vending registers resource providers before it creates anything | vending | Accepted |
| [0261](ADR-0261-vending-reads-groups-and-azure-devops-with-its-plan-identity.md) | Vending reads groups and Azure DevOps with its plan identity | vending | Accepted |
