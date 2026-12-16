# ADR-042: Agent Framework chat client with a callable token provider for the gateway audience

- **Status:** Accepted
- **Date:** 2026-11-29
- **Deciders:** App team (agent-staff-assistant), checked against the installed packages
- **Related:** ADR-008 (keyless calls), ADR-027 (token audience), brief §5.12
- **Amended (2026-12-09):** the gateway also requires the agent's own APIM subscription key (aiplz-platform ADR-053).
  The agent now builds one `AsyncAzureOpenAI` itself and hands it to Agent Framework with `async_client=` (the
  alternative below that was not needed before): the token provider is unchanged, and an httpx transport adds the key,
  read from Key Vault at run time. See "Amendment: the gateway key" at the end.

## Context

The app calls the models only through the private AI gateway (APIM). The gateway accepts a request only when the
bearer token is for **its own** Entra app (`api://app-aigw-<env>`) and the caller's object ID is onboarded. A token for
the usual Azure OpenAI scope (`https://cognitiveservices.azure.com/.default`) is rejected with 401.

In one sentence: *the token must be addressed to the gateway, not to the model behind it.* Like a building pass: the
pass has to be for the front desk you walk up to, not for an office upstairs.

The research notes (facts.md §7) left one question open: does Microsoft Agent Framework's `credential=` parameter keep
a custom scope? We installed the pinned packages (`agent-framework-core` 1.26.0, `agent-framework-openai` 1.18.2,
`openai` 3.60.0, `azure-identity` 1.27.0) and read the source:

- `agent_framework_openai._shared._resolve_azure_credential_to_token_provider`: **a callable is returned unchanged**;
  a credential *object* is wrapped with the hard-coded constant `AZURE_OPENAI_TOKEN_SCOPE =
  "https://cognitiveservices.azure.com/.default"`.
- `load_openai_service_settings` passes the result to `openai.AsyncAzureOpenAI(azure_ad_token_provider=...)`, which
  awaits it if needed and sends `Authorization: Bearer <token>` (no `api-key` header).
- With `azure_endpoint=https://<apim host>` and `model=<deployment>`, requests go to
  `/openai/deployments/<deployment>/chat/completions?api-version=<version>`: the classic paths the gateway imports.
- `default_options={"max_tokens": n}` is sent as `max_completion_tokens` (what reasoning models such as gpt-5-mini need).
- `Agent.run(...)` returns an `AgentResponse`; `.text` joins the message text. HTTP errors surface as
  `ChatClientException` with the openai error as `__cause__`.

## Decision

```python
credential = ManagedIdentityCredential(client_id=AZURE_CLIENT_ID)          # azure.identity (sync)
sync_provider = get_bearer_token_provider(credential, "api://app-aigw-<env>/.default")
async def token_provider() -> str: return await asyncio.to_thread(sync_provider)

agent = Agent(
    client=OpenAIChatCompletionClient(
        model="gpt-5-mini", azure_endpoint="https://<apim host>", api_version="2024-10-21",
        credential=token_provider,                                          # a callable: scope kept
    ),
    instructions=INSTRUCTIONS, name="staff-assistant", default_options={"max_tokens": 800},
)
answer = (await agent.run(message)).text
```

- **`OpenAIChatCompletionClient`** (Chat Completions), not `OpenAIChatClient` (Responses): the gateway's `azure-openai`
  API is imported from the GA 2024-10-21 spec, which has chat completions and embeddings, not `/responses`.
- **`credential=` gets a callable**, never a credential object. No custom `AsyncAzureOpenAI` client is injected: the
  fallback the brief allowed is not needed.
- **The synchronous `azure.identity` credential**, run in a worker thread: `azure.identity.aio` needs aiohttp (found when
  the composition root was started offline), a second HTTP stack in the image for one refresh an hour.
- Embeddings use `openai.AsyncAzureOpenAI(azure_ad_token_provider=token_provider)` directly, with the same provider.
- `agents/staff-assistant/tests/test_gateway.py::test_agent_framework_call_pattern` runs this exact construction against a mock transport
  and asserts the URL, `api-version`, bearer token scope, absence of `api-key`, and `max_completion_tokens`.

## Consequences

- No key anywhere; the app refuses to start if `OPENAI_API_KEY`, `AZURE_OPENAI_API_KEY` or `AZURE_OPENAI_AD_TOKEN` is
  set (some clients would otherwise pick them up).
- The contract test touches one private hook (`agent_framework_openai._shared.create_feature_usage_http_client`) to
  insert the mock transport. An upgrade that moves it fails the test: re-verify the call pattern before upgrading.
- The OpenAI SDK retries 429 and 5xx twice. A token-limit 429 that outlasts the retries reaches the caller as 429 with
  the gateway's `Retry-After`.

## Alternatives considered

- **Pass the `ManagedIdentityCredential` object to `credential=`:** gets a Cognitive Services token; the gateway answers
  401. Rejected.
- **Inject our own `AsyncAzureOpenAI` via `async_client=`:** works, but bypasses the framework's own settings handling
  for no gain once the callable path was verified.
- **`OpenAIChatClient` (Responses API):** Microsoft's current recommendation for new Azure OpenAI work, but the gateway
  would have to import the v1 or preview surface. Revisit when the gateway publishes `/openai/v1`.

## Amendment: the gateway key (2026-12-09, aiplz-platform ADR-053)

The gateway now asks for two things on every call: the token above **and** the caller's own subscription key in the
`api-key` header, and both must belong to the same onboarded caller. Like a building with a pass *and* a door code:
the pass says who you are, the code says which door is yours, and the guard checks they match.

```
Key Vault kvagentsta<env><sfx>                 ┌── GatewayKeyTransport (httpx) ──┐
  secret aiplz-gateway-key-staff-assistant ──► │ adds  api-key: <key>            │──► gateway
  (read once with the agent's identity,        │ on 401 subscription_key_invalid │
   token for https://vault.azure.net)          │   read the secret again, retry  │
                                               └─────────────────────────────────┘
AsyncAzureOpenAI(azure_ad_token_provider=token_provider, http_client=<that transport>)
  ├── embeddings: client.embeddings.create(...)
  └── Agent Framework: OpenAIChatCompletionClient(model=..., async_client=client)
```

- **`async_client=`**, because `credential=` gives no place to add a header the framework did not create. One client
  for embeddings and chat, so the key is read once and both calls see a rotation at the same moment.
- **The key is read at run time**, not injected as a Container Apps secret or a Key Vault reference: the app holds a
  versionless secret URI (`GATEWAY_KEY_SECRET_URI`), so a rotation needs no new revision. After a refusal with
  `subscription_key_invalid` it reads the secret again and retries once; if the vault still holds the refused key, it
  waits 10 seconds before reading again.
- **The same HTTP stack** (`httpx2`, which openai 3.60 already brings) reads Key Vault: no `azure-keyvault-secrets`, no
  second stack in the image. Key Vault refusals and timeouts become `GatewayError` codes (`gateway_key_unavailable_<status>`,
  `gateway_key_unreachable`) without the value.
- **Never in the environment:** `GATEWAY_KEY` is refused at start-up like the other key names; the key is never logged,
  never in a `repr`, never in a span or a smoke report.
- `test_gateway.py` now drives this exact construction (including `async_client=`) against a mock transport and asserts
  the bearer token *and* the `api-key` header on chat and embeddings, the rotation retry and its 10-second pause. The
  private hook mentioned under Consequences is no longer used.
