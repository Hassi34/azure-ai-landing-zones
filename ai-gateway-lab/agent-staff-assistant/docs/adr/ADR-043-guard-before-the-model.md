# ADR-043: Refuse clinical and patient questions in code, before any model call

- **Status:** Accepted
- **Date:** 2026-11-29
- **Deciders:** App team
- **Related:** data.py APP ("refuses clinical and patient questions"), ADR-018 (content safety at the gateway)

## Context

The staff assistant answers admin questions (leave, IT access, badges, parking, training, shift swaps). In a hospital
the riskiest wrong answer is a clinical one, and the riskiest data to send anywhere is patient data. A model can be
told to refuse, but instructions are advice to the model, not a control: they can be talked round, and the question has
already left the app by the time the model decides.

In one sentence: *a question we will refuse anyway should never leave the container.* Like a receptionist who says
"that's one for the ward, not me" before picking up the phone.

## Decision

- `staff_assistant/guard.py` checks every question **before** retrieval and before the gateway. Patient references
  (patient, MRN, medical or health record, EHR, bed numbers, ...) and clinical requests (diagnosis, symptoms, treatment,
  dosing such as "40mg", medication names, contraindications, triage, ...) are refused with a fixed message that points
  to the approved clinical resources. The response says `refused: true` and why (`patient_information` or
  `clinical_advice`).
- Refused questions cause **no** embedding call, no chat call and no log of the text (only the outcome and reason).
- The agent's instructions repeat the rule as a second line of defence, and the gateway's content safety (Prompt
  Shields) is the third.
- The rules prefer a false refusal to a clinical answer. Admin phrasings that contain clinical-sounding words are
  allowed on purpose and covered by tests: "sick leave", "drug and alcohol policy", "where do clinical staff park".

## Consequences

- Deterministic, testable behaviour (`agents/staff-assistant/tests/test_guard.py`, `test_service.py`); the smoke job checks a refusal end
  to end in Azure.
- Keyword rules miss paraphrases a model would catch, so the instructions and the gateway stay in place; new misses are
  added as test cases first.
- A clinician asking an admin question that happens to mention a patient gets a refusal. Acceptable for an admin tool.

## Alternatives considered

- **Instructions only:** no control before the data leaves the app. Rejected.
- **A classifier model call per question:** another model call (cost, latency) that still sends the text out. Rejected
  for the lab; a hospital could add Azure AI Content Safety custom categories at the gateway instead.
