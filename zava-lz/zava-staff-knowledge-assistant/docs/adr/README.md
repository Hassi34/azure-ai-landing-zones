# Architecture decision records — zava-staff-knowledge-assistant

Format: MADR-style. Status values: Proposed, Accepted, Superseded. An accepted ADR is not edited in substance; a new ADR amends or supersedes it. Numbers follow the order decisions were made.

Organisation-wide decisions that also apply here are in [zava-platform/docs/adr](../../../zava-platform/docs/adr/README.md).

| ADR | Title | Area | Status |
|---|---|---|---|
| [0001](ADR-0001-staff-knowledge-assistant-as-the-first-workload-in-corp-phi.md) | Staff knowledge assistant as the first workload, in Corp-PHI | staff knowledge assistant | Accepted |
| [0002](ADR-0002-synthetic-blob-documents-and-sharepoint-online-as-knowledge.md) | Synthetic Blob documents and SharePoint Online as knowledge | staff knowledge assistant | Accepted (amended) |
| [0003](ADR-0003-sharepoint-content-indexed-into-ai-search-with-permissions.md) | SharePoint content indexed into AI Search with permissions | staff knowledge assistant | Accepted |
| [0004](ADR-0004-tag-values-and-contract-limits-for-the-staff-knowledge-assis.md) | Tag values and contract limits for the staff knowledge assistant | staff knowledge assistant | Accepted |
| [0005](ADR-0005-curated-synthetic-evaluation-dataset.md) | Curated synthetic evaluation dataset | staff knowledge assistant | Accepted |
| [0100](ADR-0100-infra-root-instantiates-the-agent-landing-zone-template-one-.md) | Infra root instantiates the agent landing zone template, one state per environment | staff knowledge assistant — infra | Accepted |
| [0101](ADR-0101-release-identity-data-plane-roles-granted-by-the-infra-root.md) | Release identity data-plane roles granted by the infra root | staff knowledge assistant — infra | Accepted |
| [0102](ADR-0102-access-contract-keys-read-from-the-gateway-key-vault-at-run-.md) | Access contract keys read from the gateway Key Vault at run time | staff knowledge assistant — pipelines | Accepted |
| [0103](ADR-0103-foundry-prompt-agent-deployed-with-the-azure-ai-projects-sdk.md) | Foundry prompt agent deployed with the azure-ai-projects SDK, versioned by definition fingerprint | staff knowledge assistant — agent | Accepted |
| [0104](ADR-0104-agent-instructions-grounded-answers-with-citations-refusals-.md) | Agent instructions: grounded answers with citations, refusals, no web grounding | staff knowledge assistant — agent | Accepted |
| [0105](ADR-0105-one-azure-ai-search-tool-per-index-vector-semantic-hybrid-to.md) | One Azure AI Search tool per index, vector-semantic hybrid, top 5, on Basic with the free semantic plan | staff knowledge assistant — knowledge | Accepted |
| [0106](ADR-0106-synthetic-corpus-of-twenty-markdown-documents-in-three-conta.md) | Synthetic corpus of twenty Markdown documents in three containers, metadata from front matter | staff knowledge assistant — knowledge | Accepted |
| [0107](ADR-0107-integrated-vectorisation-through-the-ai-gateway-with-the-emb.md) | Integrated vectorisation through the AI gateway with the embeddings contract key | staff knowledge assistant — knowledge | Accepted (amended) |
| [0108](ADR-0108-knowledge-deployed-by-rest-from-reviewed-json-definitions-wi.md) | Knowledge deployed by REST from reviewed JSON definitions, with change-only upload | staff knowledge assistant — knowledge | Accepted |
| [0109](ADR-0109-sharepoint-online-with-permissions-behind-an-off-by-default-.md) | SharePoint Online with permissions behind an off-by-default switch | staff knowledge assistant — knowledge | Accepted |
| [0110](ADR-0110-evaluation-with-code-based-evaluators-in-azure-ai-evaluation.md) | Evaluation with code-based evaluators in azure-ai-evaluation, no judge model; smoke in dev, full in prod | staff knowledge assistant — evaluation | Accepted |
| [0111](ADR-0111-pipelines-ci-infra-plan-apply-destroy-and-release-gitflow-re.md) | Pipelines: CI, infra (plan / apply / destroy) and release; GitFlow; repositories side by side | staff knowledge assistant — pipelines | Accepted |
| [0112](ADR-0112-release-tools-sign-in-with-azurepipelinescredential.md) | Release tools sign in with AzurePipelinesCredential | staff knowledge assistant — pipelines | Accepted |
| [0113](ADR-0113-infra-outputs-reach-the-release-jobs-as-a-terraform-output-a.md) | Infra outputs reach the release jobs as a terraform output artifact | staff knowledge assistant — pipelines | Accepted |
| [0114](ADR-0114-one-pinned-requirements-file-virtual-environments-outside-on.md) | One pinned requirements file; virtual environments outside OneDrive | staff knowledge assistant — repository | Accepted |
| [0115](ADR-0115-release-jobs-reach-the-private-endpoints-from-the-managed-de.md) | Release jobs reach the private endpoints from the Managed DevOps Pool through the hub firewall | staff knowledge assistant — network | Accepted |
| [0116](ADR-0116-agent-endpoint-routes-all-traffic-to-the-newest-deployed-ver.md) | Agent endpoint routes all traffic to the newest deployed version; rollback by redeploying | staff knowledge assistant — agent | Accepted |
| [0117](ADR-0117-checkov-baseline-and-gitleaks-allowlist-for-this-repository.md) | checkov baseline and gitleaks allowlist for this repository | staff knowledge assistant — repository | Accepted |
| [0118](ADR-0118-shared-python-code-in-common-and-pythonpath-instead-of-an-in.md) | Shared Python code in common/ and PYTHONPATH instead of an installed package | staff knowledge assistant — repository | Accepted |
| [0119](ADR-0119-synthetic-content-rules-enforced-by-tests.md) | Synthetic-content rules enforced by tests | staff knowledge assistant — repository | Accepted |
| [0120](ADR-0120-vectorisation-off-until-ai-search-can-reach-the-gateway.md) | Vectorisation off until AI Search can reach the gateway | knowledge | Accepted (amended) |
| [0121](ADR-0121-embeddings-through-a-custom-web-api-skill-with-the-contract-key-and-a-gateway-token.md) | Embeddings through a custom Web API skill and vectorizer with the contract key and a gateway token | knowledge | Accepted (network entry awaiting Security-Ops) |
