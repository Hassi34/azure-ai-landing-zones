# ADR-0153: Foundry account and projects with Agent Service standard setup through AzAPI

| | |
|---|---|
| Status | Accepted |
| Date | 2026-11-16 |
| Scope | zava-ai-platform — agent-landing-zone |
| Decided by | Claude, under the owner's standing instruction (CAF practice, Microsoft reference repos, lowest cost) |
| Related | ai-platform ADR-0018 / ADR-0020: Foundry per landing zone with standard setup<br>ai-platform ADR-0029: no model deployments<br>ai-platform ADR-0033: conversations in the Agent Service store |

## Context and problem statement

There is no Azure Verified Module that covers a Foundry account with network injection, projects, BYO connections and capability hosts without creating model deployments or DNS. Microsoft's Agent Landing Zone uses raw AzAPI for these resources.

## Considered options

- **Raw AzAPI at the GA API 2026-05-01** (chosen)
- **AVM pattern avm-ptn-aiml-ai-foundry**
- **avm-res-cognitiveservices-account**

## Decision outcome

Chosen option: **Raw AzAPI at the GA API 2026-05-01**.

- Account `aif-<wl>-<env>-eus2-<sfx>` (AIServices, S0, system identity): `publicNetworkAccess = Disabled`,
  `disableLocalAuth = true`, network ACL deny, `allowProjectManagement`, and
  `networkInjections = [{ scenario = "agent", subnetArmId = <agent subnet>, useMicrosoftManagedNetwork = false }]`.
  The service creates the account capability host for injected accounts.
- One project per `foundry_projects` key (`proj-<wl>-<key>-<env>-eus2-001`, system identity); each gets
  Entra-auth connections to the BYO Cosmos DB, Storage and AI Search and a capability host `caph-agents`
  with thread, file and vector store connections.
- Order follows Microsoft's standard setup: connections → role assignments → 60 s wait → capability host →
  conditional Storage Blob Data Owner and Cosmos DB data role on `enterprise_memory` (ai-platform ADR-0159).
  Children of the account share an AzAPI lock and retry on 409 conflicts.
- No `accounts/deployments` resource exists in the template.
- API 2026-05-01 is the newest GA version in azapi 2.13.0; every body except the gateway connection
  passes the provider's schema validation.

### Consequences

- Good: Full control of the request bodies; matches Microsoft's reference implementation.
- Bad: We maintain the Foundry wiring ourselves; the request bodies are verified against the schema and mocks only until the first dev apply.

### Review 2026-11-26: capability hosts vs capability settings

Microsoft Learn now also describes **capability settings**: properties on the account and project that name
the Cosmos DB, Storage and AI Search resource IDs, with the service creating the connections itself. Kept
capability hosts, because:

- The capability hosts article is "retained for reference" with no deprecation or retirement date.
- The "Configure agent capability settings" article redirects to the environment setup page, so no property
  names or API version are published to build against.
- Microsoft's private-network standard setup sample (foundry-samples `15-private-network-standard-agent-setup`),
  the same BYO VNet case as ours, still creates `accounts/projects/capabilityHosts` with connection lists.

Either way the choice is fixed per project (neither can be updated in place; changing means recreating the
project), so moving later costs a project rebuild, which the same-day lab teardown (platform ADR-0122) already does.
Revisit when the capability settings article is published with a GA API version, or a capability host
retirement is announced. The project identity's storage role follows the sample (Storage Blob Data Contributor
on the account); the Learn article's prose lists Storage Account Contributor instead.
