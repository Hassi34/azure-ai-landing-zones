"""In-VNet smoke test (lab guide page 13), run by the Container Apps job `caj-agent-sta-asst-test-<env>` as
`python -m smoke`.

It proves the private path from inside the app VNet: T1 (chat and embeddings through the gateway), T3 (the key but no
token -> 401), T14 (a token but no key -> 401, ADR-053), T4 (not onboarded, even with the agent's key -> 403), T6
(prompt injection -> 403), T8 (no direct path to Foundry), T11 (synthetic personal data masked at the gateway and
restored in the answer), the gateway's private DNS answer, an optional end-to-end call of the app, and T5 (token limit
-> 429) last, because it uses up the app's per-minute budget. The agent's gateway key is read once from Key Vault with
the agent's identity and never printed. The package is
independent of `staff_assistant`, so an app bug cannot hide a gateway failure.
"""
