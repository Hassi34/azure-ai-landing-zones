# ADR-038: The caller registry lives in the API policy, not in a fragment

- Status: Accepted (2026-11-29)
- Deciders: gateway operator (owner)
- Refines: brief §5.8 (which drew the registry as a fragment `aiplz-callers`)
- Amended (2026-12-07): with Foundry prompt agents there are two APIs from the same template; each API's policy holds
  the registry of its own onboarding kind (aiplz-platform ADR-050)
- Amended (2026-12-09, aiplz-platform ADR-053): the registry binds each caller to its gateway key. The API policy
  records the subscription and product of the key APIM accepted (`aiplz-subscription`, `aiplz-product`); the app's
  fragment, after its caller match and before the model check, refuses any other subscription with 403
  `subscription_mismatch`, so a valid key never lends its rights to another caller's token. The policy removes the
  `api-key` header and query parameter before the backend call

## Context

The design drew the registry as a generated fragment `aiplz-callers` containing one
`<include-fragment fragment-id="app-<app>"/>` per onboarding file. AI Citadel records twice that **a policy fragment
cannot include another fragment** (`modules/apim-policy-fragments` and its `raise-alert-events` fragment), and works
around it by expanding markers into fragment bodies. A registry fragment that includes app fragments would therefore
be rejected when saved.

## Decision

`stacks/apis` renders the registry (`policies/callers-registry.xml.tftpl`) straight into the API policy
(`policies/api-azure-openai.xml.tftpl`), at the place the design put `<include-fragment fragment-id="aiplz-callers"/>`.
Nothing else changes: the same stack owns it, it lists exactly the files present, and the ordering rules of ADR-037 hold.

## Consequences

- Works whether or not APIM allows nested includes: if APIM does accept nested fragments, keeping the registry in the
  policy is still correct; there is nothing to undo.
- Adding or removing an app re-saves the API policy (one PUT of a few kilobytes), as it would have re-saved the fragment.
- The policy carries a comment naming the registry (`aiplz-callers`) so the portal view still explains it.

## Alternatives considered

- **Registry fragment with the app fragments' bodies inlined**: the apis stack would read every app's XML and own it,
  breaking the one-state-per-app ownership.
- **Per-app operation or product policies**: not keyless-friendly (products imply subscriptions) and scattered.
