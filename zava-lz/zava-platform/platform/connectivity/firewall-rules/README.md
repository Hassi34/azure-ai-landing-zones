# Firewall rule collection groups

One file per landing zone (platform ADR-0037, ADR-0038, ADR-0213). A landing-zone team changes its file
by PR to `zava-platform`; Network-Ops approves. Each file becomes one rule collection group on
the hub firewall policy (Basic SKU: application rules by FQDN, network rules by IP or service tag — no
FQDNs in network rules, no TLS inspection; platform ADR-0074).

Source addresses (and network rules' destination addresses) may use aliases: `@hub`, `@platform` (platform pool), `@nonprod`, `@prod` (IP pools),
`@jumpbox`, `@devops` (DevOps spoke). Narrow a rule to a spoke's /22 once vending has allocated it.

```yaml
name: rcg-<landing-zone>   # unique
priority: 300              # 100-65000, unique per group
application_rule_collections:
  - name: arc-<purpose>
    priority: 100
    action: Allow
    rules:
      - name: <rule>
        source_addresses: ["@nonprod"]
        destination_fqdns: ["login.microsoftonline.com"]
        protocols: [{ type: Https, port: 443 }]
network_rule_collections:
  - name: nrc-<purpose>
    priority: 200
    action: Allow
    rules:
      - name: <rule>
        source_addresses: ["@nonprod"]
        destination_addresses: ["AzureMonitor"]   # IPs or service tags
        destination_ports: ["443"]
        protocols: [TCP]
```
