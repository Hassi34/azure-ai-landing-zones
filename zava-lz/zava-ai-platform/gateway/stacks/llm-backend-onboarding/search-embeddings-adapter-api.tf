# Search embeddings adapter (ai-platform ADR-0188, ska ADR-0121).
#
# AI Search's native embedding skill and vectorizer send the contract key OR a token, never both; every access
# contract needs both (ai-platform ADR-0011). Search's custom Web API skill and vectorizer can send both (a custom
# api-key header + a managed-identity token for the gateway app), but they speak Search's own format:
#   request  {"values": [{"recordId": "0", "data": {"text": "..."}}]}
#   response {"values": [{"recordId": "0", "data": {"vector": [...]}, "errors": null, "warnings": null}]}
# This API only converts that format. It calls this gateway's own Azure OpenAI API, passing the caller's api-key
# and Authorization headers on unchanged, so the contract's key + JWT + Model.Invoke checks, PII anonymisation,
# content safety, token limits and usage events run there exactly as for any other caller. It needs no subscription
# of its own (a request without a valid key and token is rejected one hop later) and logs no bodies.

locals {
  search_embeddings_adapter = var.search_embeddings_adapter

  # ip-filter takes addresses and ranges, not CIDRs.
  search_embeddings_ip_filter = length(local.search_embeddings_adapter.allowed_source_ranges) == 0 ? "" : <<-XML
    <ip-filter action="allow">
    %{for c in local.search_embeddings_adapter.allowed_source_ranges~}
        <address-range from="${cidrhost(c, 0)}" to="${cidrhost(c, -1)}" />
    %{endfor~}
    </ip-filter>
  XML

  search_embeddings_adapter_policy_xml = <<-XML
    <policies>
        <inbound>
            <base />
            ${indent(8, trimspace(local.search_embeddings_ip_filter))}
            <!-- Both credentials must be present; the Azure OpenAI API validates them. -->
            <choose>
                <when condition="@(string.IsNullOrEmpty(context.Request.Headers.GetValueOrDefault("api-key", "")) || !context.Request.Headers.GetValueOrDefault("Authorization", "").StartsWith("Bearer ", StringComparison.OrdinalIgnoreCase))">
                    <return-response>
                        <set-status code="401" reason="Unauthorized" />
                        <set-header name="Content-Type" exists-action="override">
                            <value>application/json</value>
                        </set-header>
                        <set-body>{"error": {"code": "unauthorized", "message": "Send the access contract's key in api-key and a token for the gateway app in Authorization."}}</set-body>
                    </return-response>
                </when>
            </choose>
            <set-variable name="searchRecords" value="@{
                JObject body = null;
                try { body = context.Request.Body.As<JObject>(preserveContent: true); } catch { }
                var values = body == null ? null : body["values"] as JArray;
                return values == null ? "[]" : values.ToString(Newtonsoft.Json.Formatting.None);
            }" />
            <choose>
                <when condition="@(JArray.Parse((string)context.Variables["searchRecords"]).Count == 0)">
                    <return-response>
                        <set-status code="400" reason="Bad Request" />
                        <set-header name="Content-Type" exists-action="override">
                            <value>application/json</value>
                        </set-header>
                        <set-body>{"error": {"code": "invalid_request", "message": "Expected an AI Search custom Web API body with at least one record in values."}}</set-body>
                    </return-response>
                </when>
            </choose>
            <!-- Search format → embeddings request: one input per record, in record order. -->
            <set-body>@{
                var records = JArray.Parse((string)context.Variables["searchRecords"]);
                var input = new JArray();
                foreach (var r in records) { input.Add((string)r.SelectToken("data.text") ?? ""); }
                var request = new JObject();
                request["input"] = input;
                int dimensions;
                if (int.TryParse(context.Request.Url.Query.GetValueOrDefault("dimensions", ""), out dimensions) && dimensions > 0) {
                    request["dimensions"] = dimensions;
                }
                return request.ToString(Newtonsoft.Json.Formatting.None);
            }</set-body>
            <set-query-parameter name="dimensions" exists-action="delete" />
            <set-header name="Content-Type" exists-action="override">
                <value>application/json</value>
            </set-header>
            <rewrite-uri template="/deployments/{deployment-id}/embeddings" copy-unmatched-params="true" />
        </inbound>
        <backend>
            <base />
        </backend>
        <outbound>
            <base />
            <!-- Embeddings response → Search format. Errors pass through: Search marks the records as failed. -->
            <choose>
                <when condition="@(context.Response.StatusCode == 200)">
                    <set-body>@{
                        var records = JArray.Parse((string)context.Variables["searchRecords"]);
                        var data = context.Response.Body.As<JObject>()["data"] as JArray;
                        var vectors = new JToken[records.Count];
                        if (data != null) {
                            foreach (var item in data) {
                                int i = (int)item["index"];
                                if (i >= 0 && i < vectors.Length) { vectors[i] = item["embedding"]; }
                            }
                        }
                        var values = new JArray();
                        for (int i = 0; i < records.Count; i++) {
                            var record = new JObject();
                            record["recordId"] = records[i]["recordId"];
                            var payload = new JObject();
                            if (vectors[i] != null) { payload["vector"] = vectors[i]; }
                            record["data"] = payload;
                            record["errors"] = vectors[i] != null ? JValue.CreateNull() : (JToken)new JArray(new JObject(new JProperty("message", "No embedding was returned for this record.")));
                            record["warnings"] = JValue.CreateNull();
                            values.Add(record);
                        }
                        var result = new JObject();
                        result["values"] = values;
                        return result.ToString(Newtonsoft.Json.Formatting.None);
                    }</set-body>
                </when>
            </choose>
        </outbound>
        <on-error>
            <base />
        </on-error>
    </policies>
  XML
}

locals {
  search_embeddings_adapter_api = {
    name         = "search-embeddings-adapter-api"
    display_name = "Search embeddings adapter"
    description  = "AI Search custom Web API skill and vectorizer → embeddings on the gateway's Azure OpenAI API, with the caller's contract key and token (ai-platform ADR-0188)."
    path         = local.search_embeddings_adapter.path
    # No subscription here: the caller's api-key must reach the Azure OpenAI API unchanged, which checks it.
    subscription_required = false
    # This gateway's own Azure OpenAI API (resolved privately inside the VNet).
    service_url = "${data.azurerm_api_management.this.gateway_url}/${module.llm_api["azure-openai-api"].path}"
    spec        = { format = "openapi+json", value = file("${local.apis_dir}/search-embeddings-adapter-api/openapi.json") }
    policy_xml  = local.search_embeddings_adapter_policy_xml
  }
}

module "search_embeddings_adapter_api" {
  source = "../../modules/gateway-api"
  count  = local.search_embeddings_adapter.enabled ? 1 : 0

  api_management_id   = local.apim_id
  api_management_name = local.apim_name
  resource_group_name = local.resource_group_name

  api = local.search_embeddings_adapter_api

  # No diagnostics: bodies are document text (PHI later); the Azure OpenAI API logs the anonymised request.
  policy_depends_on = local.api_policy_depends_on
}
