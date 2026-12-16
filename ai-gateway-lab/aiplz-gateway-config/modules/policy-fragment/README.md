# policy-fragment

One API Management **policy fragment**, sent as raw XML.

APIM rewrites the XML it stores, so a resource that compares its body with Azure would show a change on every plan.
This module creates the fragment once (`azapi_resource`, body ignored afterwards) and sends every content change as an
idempotent PUT, triggered by the SHA-256 of the XML and description (ADR-041, AI Citadel `modules/apim-policy-fragments`).
A fragment that a policy uses is never deleted to be replaced.

Used by `stacks/apis` (shared fragments) and `modules/app-onboarding` (the `app-<app>` fragment).

```hcl
module "fragment" {
  source            = "../policy-fragment"
  api_management_id = data.azurerm_api_management.this.id
  name              = "aiplz-token-metrics"
  description       = "Policy 7: token metrics per app, model, env and entrance."
  xml               = file("${path.module}/../../policies/fragments/aiplz-token-metrics.xml")
}
```

Tests: `tests/policy_fragment.tftest.hcl` (mocked azapi).

<!-- BEGIN_TF_DOCS -->
## Requirements

| Name | Version |
|------|---------|
| terraform | >= 1.11, < 2.0 |
| azapi | ~> 2.14 |

## Resources

| Name | Type |
|------|------|
| [azapi_resource.this](https://registry.terraform.io/providers/Azure/azapi/latest/docs/resources/resource) | resource |
| [azapi_resource_action.update](https://registry.terraform.io/providers/Azure/azapi/latest/docs/resources/resource_action) | resource |
| terraform_data.content_hash | resource |

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|:--------:|
| api_management_id | Resource ID of the API Management service that holds the fragment. | `string` | n/a | yes |
| description | Description shown in the portal: who owns the fragment and where its source lives. | `string` | n/a | yes |
| name | Fragment ID, the name policies use in <include-fragment fragment-id=\"...\"/>. | `string` | n/a | yes |
| xml | Fragment XML (raw XML, one <fragment> root element), rendered by the caller. | `string` | n/a | yes |

## Outputs

| Name | Description |
|------|-------------|
| content_sha256 | SHA-256 of the XML and description; a change triggers the update PUT. |
| id | Resource ID of the fragment. |
| name | Fragment ID (what <include-fragment fragment-id> uses). |
| xml | The XML sent to API Management (before APIM reformats it). |
<!-- END_TF_DOCS -->
