# ADR-0101: The gateway finds its vended spoke, route table and pipeline identities by name

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — gateway |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | [platform ADR-0077: The AI gateway gets a vended spoke](../../../zava-platform/docs/adr/ADR-0077-the-ai-gateway-gets-a-vended-spoke.md)<br>[platform ADR-0055: Vending creates the spoke VNet, peering and route table](../../../zava-platform/docs/adr/ADR-0055-vending-creates-the-spoke-vnet-peering-and-route-table.md)<br>[platform ADR-0080: Layers find each other by deterministic names and data lookups](../../../zava-platform/docs/adr/ADR-0080-layers-find-each-other-by-deterministic-names-and-data-looku.md)<br>[platform ADR-0082: Standard subnet sizes inside the /22 spokes](../../../zava-platform/docs/adr/ADR-0082-standard-subnet-sizes-inside-the-22-spokes.md)<br>[platform ADR-0085: Vending creates each landing zone's state, identities and service connections](../../../zava-platform/docs/adr/ADR-0085-vending-creates-each-landing-zone-s-state-identities-and-ser.md)<br>[ai-platform ADR-0004: APIM Developer (internal) in dev, StandardV2 with private endpoint in prod](ADR-0004-apim-developer-internal-in-dev-standardv2-with-private-endpo.md) |

## Context and problem statement

In upstream's `alz_spoke` mode the `network` stack adds subnets to a vended VNet given by ID and creates one route table per subnet from a firewall IP in tfvars, and `platform` takes a `network` object of subnet and DNS zone IDs. Zava's subscription vending creates the workload resource group `rg-aigw-<env>-eus2-001`, the spoke `vnet-aigw-<env>-eus2-001` and its route table `rt-aigw-<env>-eus2-001` (0.0.0.0/0 → hub firewall) in `rg-aigw-network-<env>-eus2-001`, a /22 from the AVNM pool, and the plan/apply identities; layers find each other by name (platform ADR-0080).

## Considered options

- **Look everything up by name** (chosen) — explicit IDs stay possible as overrides
- **Upstream: IDs and the firewall IP in tfvars**

## Decision outcome

Chosen option: **Look everything up by name**.

- `network` (alz_spoke) reads the vended VNet and route table by name, carves the subnets from the VNet's
  /22 (APIM /24, private endpoints /26, Logic App /26; ASE /24 reserved — platform ADR-0082) and
  associates them with the vended route table. Only a classic-injection APIM subnet (dev Developer
  `internal`) gets its own route table `rt-aigw-<env>-eus2-001-apim` with the vended default route's next
  hop plus `ApiManagement → Internet` (ai-platform ADR-0004). `use_vended_route_table = false` keeps
  upstream's per-subnet route tables.
- `platform` and `app-hosting` find those subnets by name when `network` is null; private endpoint DNS
  records come from Azure Policy (platform ADR-0039, ADR-0073), so no zone IDs are passed.
- `platform` gives vending's plan identity `id-aigw-plan-<env>-eus2-001` (in `rg-tfstate-aigw-<env>-eus2-001`)
  Key Vault Secrets User by name (`pipeline_identities.lookup`), so plans can refresh contract secrets.
- The subscription ID isn't committed: pipelines set `TF_VAR_subscription_id` from the variable group
  `vg-aigw-<env>` that vending creates.

### Consequences

- Good: No IDs, IP addresses or address ranges in the config repository; the /22 vending allocates is used as is.
- Good: One route table owner (vending) for every subnet but the classic APIM one.
- Bad: The apply identity needs Network Contributor on the spoke resource group (subnets, NSG and route table joins) and read on the route table.
- Bad: If vending renames anything, `naming.name_overrides` must follow.
