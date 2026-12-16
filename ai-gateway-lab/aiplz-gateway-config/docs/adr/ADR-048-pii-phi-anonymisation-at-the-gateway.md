# ADR-048: PII/PHI anonymisation at the gateway

- Status: Accepted (2026-12-05)
- Amended (2026-12-07): the data classification of each app decides its PII mode; Azure Health Data Services
  de-identification is an optional second detector (owner approval)
- Amended (2026-12-07): agent tool traffic is masked and restored for every app, on both gateway entrances
  (aiplz-platform ADR-050, Foundry prompt agents)
- Deciders: gateway operator (owner), Security
- Builds on: ADR-008 (keyless calls), ADR-018 (content safety through the Foundry account), ADR-037 (onboarding file),
  ADR-040 (uniform errors, no body logging)
- Related: ADR-049 in aiplz-platform (tracing by default, masked content in the central workspace)

## Context

Hospital staff will type names, phone numbers and record numbers into agents. The model does not need them to answer,
and the platform wants prompts and completions in its traces, which it cannot do while they hold patient data. Every
agent calls the models through the gateway, so the gateway is the one place where one control covers all of them.

The core fact, in one line: **the model and the logs see `[[PERSON_1]]`; only the app sees "Jordan Avery".** Like a
cloakroom ticket: the gateway keeps the coat (the value) for the length of one request, hands the model the ticket,
and swaps them back on the way out.

```
app ──"Repeat exactly: Jordan Avery, MRN 4471923"──► APIM
                                                      ├─ token, caller registry (model allow-list, token limit)
                                                      ├─ PII step: Language PII + MRN pattern
                                                      │    Jordan Avery → [[PERSON_1]], 4471923 → [[MRN_1]]
                                                      │    map kept in this request's variable only
                                                      ├─ trace (aiplz-content): "[[PERSON_1]], MRN [[MRN_1]]"
                                                      ├─ content safety, model ◄── masked text only
                                                      ├─ trace: the completion, still masked
app ◄──"Jordan Avery, MRN 4471923"────────────────────┴─ restore placeholders in choices[].message.content
```

## Decision

- **Detection** (the default detector; the optional second one is in its own section below): Azure AI Language PII
  detection on the existing Foundry account (kind AIServices), at the account's
  own host (`<account>.cognitiveservices.azure.com/language/:analyze-text?api-version=2026-05-01`), through the same
  private endpoint as the models, with APIM's managed identity (`send-request` with
  `authentication-managed-identity`). APIM's identity already holds Cognitive Services User on the account (granted by
  aiplz-platform's gateway module for content safety), whose data actions cover analyze-text: no new role.
  Parameters: domain `none`, explicit `piiCategories`, `stringIndexType: Utf16CodeUnit`, `loggingOptOut: true`,
  confidence at least 0.8. Default categories: Person, PhoneNumber, Email, Address, USSocialSecurityNumber,
  USMedicareBeneficiaryId, IPAddress (not the `phi` domain, which leaves out Person and SSN). Age and Date are opt-in
  per app (they carry clinical meaning). A local pattern finds hospital record numbers: the number after `MRN`
  becomes `[[MRN_n]]`.
- **Masking**: each distinct value becomes `[[LABEL_n]]` (PERSON, PHONE, EMAIL, ADDRESS, SSN, MBI, IP, MRN, AGE, DATE;
  an unexpected category is still masked as PII), longest value first, whole words only, and only inside message text:
  chat `messages[].content` of every role (a string or the text of its parts; an agent's tool results, role `tool`,
  included), the string values inside the assistant's tool-call arguments (`tool_calls[].function.arguments`, below) and
  embeddings `input`. The body is parsed and rewritten as JSON, never replaced as raw text. The map lives in the request's `pii-mapping` variable only: never logged, never
  stored. When anything was replaced, a system message tells the model to keep placeholders exactly and never guess.
- **Restore**: on a 200 chat answer, placeholders in `choices[].message.content` and in the string values of
  `choices[].message.tool_calls[].function.arguments` are restored (`[[ LABEL_n ]]` with spaces is accepted; a
  placeholder the request did not create stays as it is), so an agent's tools run with the real values. Embeddings
  answers are vectors: nothing to restore.
- **Tool calls** (every app, both entrances): tool-call arguments are a JSON text inside a JSON string. The PII step
  parses them, checks each string value with its key as context (`patient mrn: 4471923`, so the record-number pattern
  and the detector see what the value is), masks the values in place and writes the arguments back as JSON; keys,
  numbers and structure stay. Arguments that are not a JSON object or array are treated as plain text. The restore does
  the same in reverse, so an original with quotes or backslashes stays valid JSON. Arguments without a placeholder are
  left byte for byte. The traces show each tool call as `[tool call <name>: <masked arguments>]`. The model sees the
  history the agent sends (its earlier tool calls with real values, which the gateway restored) masked again, because
  the masking applies every value found anywhere in the request to every place it appears.
- **Per app** (onboarding file, required block): `data_protection.data_classification` (required) decides the default
  `pii_mode` and the modes the app may choose (next section): `anonymize` | `block` (any entity: 403 `pii_blocked`) |
  `detect` (count and trace masked, forward unchanged) | `off`; `extra_categories` (Age, Date); `log_content` (default
  true; false = sizes and counts only). The app's `app-<app>` fragment sets `data-classification`, `pii-mode`,
  `pii-detector`, `pii-extra-categories` and `log-content`; the shared fragments `aiplz-pii-anonymize` and `aiplz-pii-restore` read
  them.
- **Logging**: the `trace` policy (source `aiplz-content`, metadata direction prompt|completion, app, entrance, model,
  deployment, operation, data_classification, pii_mode, detector, entity_counts, content) carries the masked prompt, then the
  masked completion before it is restored, truncated at 30,000 characters with a marker. The API diagnostic runs at
  verbosity `information` so these traces reach the platform App Insights (and through it the central workspace);
  `body_bytes` stays 0. In detect mode the completion is logged as sizes only (the model saw the original text); off
  mode logs sizes only. A custom metric `PII Entities` (namespace aiplz; dimensions app, env, label, mode,
  classification: five, the most `emit-metric` allows) counts what was found, so calls can be audited by
  classification; the classification adds no time series, since each app has exactly one.
- **Fail closed**: Language unreachable, in error or with a partial answer answers 503 `pii_check_unavailable`, and
  any failure inside the step reaches `aiplz-errors` with stage `pii` (also 503). More text than one call carries
  (5 documents of 5,000 characters) answers 413 `pii_check_too_large`. Anonymize mode answers `"stream": true` with
  400 `streaming_not_supported`.
- **Order** in the API policy (on `/openai` after the private-source check, aiplz-platform ADR-050): token
  validation, caller registry (each app fragment: model allow-list, then token
  limit), the PII step, content safety (on the masked text), backend, token metrics; outbound the masked completion
  trace, the restore, header stripping. The token limit stays inside each app's fragment (ADR-037: limits are per app
  state, and APIM does not let a fragment include another one, ADR-038), so it runs just before the PII step rather
  than just after it. It counts the model's reported usage (`estimate-prompt-tokens="false"`), which is the masked
  request, so the limit still applies to masked text, and a request over its budget is refused before it costs a
  Language call.

## Data classification decides the mode

The Cloud Adoption Framework asks that AI data be governed according to its sensitivity, with one classification model
across platforms ("Govern AI data" in *Govern Azure platform services for AI*; *Data governance and security baselines
with Microsoft Purview*). So the app does not pick a PII mode from nothing: it declares how sensitive its data is, with
Microsoft Purview's default sensitivity label names, and the gateway derives the mode.

| `data_classification` | Meant for | Default `pii_mode` | Also allowed |
|---|---|---|---|
| `public`, `general` | must never hold PHI (demos, analytics, public content) | `block` | `anonymize` |
| `confidential` | business data; PHI may arrive by accident (admin and HR assistants, e.g. staff-assistant) | `anonymize` | `block` |
| `highly_confidential` | needs real patient data (clinical assistants) | `off` | `anonymize`, `block` |

- `detect` forwards the original text and logs it masked: a diagnostic, allowed in dev for any classification and in
  prod only for `highly_confidential`, whose apps may send the original text anyway.
- The default is derived in one place (`modules/app-onboarding`); the schema, `scripts/check_onboarding.py` (in words,
  with the allowed modes and the default) and the onboarding stack refuse a mode the classification does not allow.
- `highly_confidential` with a Global deployment: a Global deployment may process a prompt in any Azure region, so
  production PHI belongs on Data Zone or regional deployments. The lab's only chat model is Global (the trial has no
  Data Zone chat quota), so CI and the onboarding stack warn instead of refusing (lab compromise "PHI apps on Global
  deployments"). The deployments that are Global are listed in `environments/<env>/onboarding.tfvars`.
- The classification is a declaration the reviewers check (Security reviews every onboarding pull request); nothing
  reads the app's data to verify it. The lab's data stays synthetic whatever the classification (the top-level
  `data_origin: synthetic`).

AI Citadel's access contracts (ACCESS_CONTRACTS_GUIDE §5.8) make PII handling a choice per use case: anonymization,
blocking and an audit event are policy snippets a contract adds when it wants them, and a contract without them sends
prompts unchanged. We keep the per-use-case choice but deliberately differ on the starting point: **secure by default
instead of opt-in**. The classification is required, every class below `highly_confidential` is masked or blocked
without asking, and turning detection off is possible only by declaring data that needs the real values, which the
reviewers then see in the pull request.

## Detector: AI Language (default) or Health Data Services de-identification (option)

The core fact: **both detectors feed the same masking, restore, traces and error codes; only the question "where is the
personal data?" goes to a different service.** Language knows common personal data; the de-identification service is
built for clinical text and knows the 18 HIPAA identifiers and more.

| | `language` (default) | `deid` (option) |
|---|---|---|
| Service | Azure AI Language PII on the Foundry account | Azure Health Data Services de-identification (`Microsoft.HealthDataAIServices/deidServices`) |
| Call | `analyze-text` (5 documents of 5,000 characters) | real-time `POST <service URL>/deid?api-version=2024-11-15`, operation `Tag` (one text of up to 48,000 characters) |
| Finds | Person, phone, e-mail, address, SSN, MBI, IP (Age, Date opt-in) | 27 categories: patients, doctors, record and health plan numbers, IDs, devices, URLs, locations ... (Age, Date, Hospital, Organization, Profession opt-in) |
| Identity | Cognitive Services User on the account | DeID Realtime Data User on the service (a preview built-in role) |
| Cost | Language text records | per MB processed (50 MB a month free) |
| Lab | always there | **off**; `deid_enabled` per environment |

- **When to use which** follows the classification: `highly_confidential` apps that mask (anonymize, block or detect)
  should use `deid` where it exists (CI and the onboarding stack warn otherwise); everything else stays on `language`.
  An app chooses with `data_protection.detector` in its onboarding file; `deid` is refused where the environment does
  not run the service, and Hospital, Organization and Profession (clinical meaning, opt-in) exist only with `deid`.
- **How it is wired**: the platform creates the service only with `deid_enabled` (stacks network, ai-services,
  gateway): public network access off, a private endpoint in snet-pe behind its own ASG and nsg-pe rule 120 (only
  snet-apim-out), its private DNS zone linked to the hub only, and DeID Realtime Data User for APIM's identity
  (delegable by the platform apply identity, bootstrap). Its private DNS zone is not in Microsoft's private endpoint DNS
  table, so the zone name and the endpoint's group ID are read from the service's `privateLinkResources`. The service
  URL is generated (`<id>.api.<region>.deid.azure.com`); gateway-config reads it from the service by name. The PII step
  sends one `Tag` call with the message texts joined (as for Language), reads each entity's UTF-16 offset and length,
  and maps its category to the same labels (Patient and Doctor to `PERSON`, MedicalRecord to `MRN`, HealthPlan to
  `HEALTHPLAN`, locations to `ADDRESS`, account and device numbers to `ID`, ...). The MRN pattern still runs. Every
  entity the service returns is masked (no threshold); its answers are not reversible, so our own map restores them.
- **Limits**: English (en-US) is generally available, other locales in preview; 100 requests or 1 MB per 5 seconds per
  service; 48,000 characters per call (more answers 413 `pii_check_too_large`); the role is in preview.
- **How it lines up**: AI Citadel calls Language only, with a pluggable Language endpoint (`pii_service`: the Foundry
  account, a dedicated Language account or a URL); we keep Language as the default and add a health-specific detector,
  chosen per app by its classification, as the Cloud Adoption Framework asks controls to follow the data.
- **Switching it on**: register `Microsoft.HealthDataAIServices` in the subscription (guide step 1.3); set
  `deid_enabled = true` in aiplz-platform `environments/<env>/{network,ai-services,gateway}.tfvars` and run the platform
  CD; then `deid_enabled = true` in this repository's `environments/<env>/{apis,onboarding}.tfvars`; then an app's
  onboarding file sets `detector: deid`. verify on the first deployment: the service lists one private link resource,
  the gateway reaches it through the private endpoint, and T11 passes with `detector: deid`.

## Consequences

- One control for every agent behind the gateway; app teams declare what their data is, not an implementation.
- Prompts and completions become visible to Security and platform engineers without patient data, in the workspace
  they already read.
- Each chat or embeddings call costs one Language call (one text record per 1,000 characters) and some latency;
  a Language outage stops model traffic for apps that have detection on.
- Limits, said plainly:
  - **Streaming**: refused in anonymize mode; a streamed answer cannot be restored token by token.
  - **Size**: about 25,000 characters of message text per call (5 documents of 5,000); longer conversations are
    refused, never truncated, so apps must trim their history.
  - **Placeholder fidelity**: the model may reword, merge or drop a placeholder; an unknown one stays as it is. A value
    is replaced wherever it appears as a whole word (a detected age 45 also masks "45 mg"). Numbering restarts with
    every request, so `[[PERSON_1]]` names different people in different requests (embeddings of masked text lose
    the difference).
  - **Detector coverage**: Language finds what it recognises at 0.8 confidence and above; a name it misses, or a
    record number written without `MRN`, reaches the model and the traces. The traces are therefore treated as
    sensitive: Security and platform engineers only, 30 days (ADR-049).
  - **Tool calls**: a date-time string inside tool-call arguments is read as a date by the JSON parser and is not
    masked (Date is opt-in anyway); the deprecated `function_call` field is not handled (the 2024-10-21 contract's
    `tools` are). Long agent histories with tool results reach the size limit sooner (413 `pii_check_too_large`).
- A `highly_confidential` app sends patient data to the model unmasked by default (`off`): the reason it is a separate
  class, reviewed by Security, and the reason its Global deployments are flagged.
- Traces and the `PII Entities` metric carry the classification, so Security can audit calls per class (for example,
  any `PERSON` found in a `public` app, which `block` refused).

## Alternatives considered

- **Agent-side middleware** (each app masks before calling): every team re-implements it, and nothing stops an app
  that forgets; the gateway's traces would still depend on each app.
- **Presidio** (open-source analyzer and anonymizer): flexible recognisers, but a service to host, patch and scale in
  the hub, and no managed-identity integration with APIM.
- **Foundry PII guardrail** (content filter on the deployment): checks the output only, and can annotate or block, not
  mask and restore; the prompt still reaches the model and nothing helps the traces.
- **Azure Health Data Services de-identification as the only detector**: it covers the 18 HIPAA identifiers, but
  costs per MB, runs as one more private service and its role is in preview; most apps are not clinical. It is the
  optional second detector instead (section above), the one clinical apps use once real patient data is in scope.
- **Logging request and response bodies** through the diagnostic or LLM message logging (ADR-040): rejected; the raw
  body would hold the original values. Only the masked text is logged, through the trace policy.
- **PII handling as an opt-in per use case** (AI Citadel's access contracts): an app that never asks is never
  protected, and nothing in the contract says why. Rejected for the default; the classification keeps the choice per
  app but starts from protection.
- **A free choice of mode per app, without a classification**: every review would judge a mode on its own; the
  classification gives Security one rule to check and a label to audit by.
