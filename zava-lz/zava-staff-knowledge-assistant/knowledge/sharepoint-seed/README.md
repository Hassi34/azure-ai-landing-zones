# SharePoint seed content (synthetic)

Synthetic documents for the two SharePoint Online sites the permission-trimmed index reads (ska ADR-0003,
ADR-0109). Nothing in this repository creates sites, groups or users or uploads to Microsoft 365: the owner
does that once, by hand, in the Zava tenant, after the platform has created the indexer app
registration and the test groups (see `docs/handover-to-platform.md`).

| Site | Who can read it | Files |
|---|---|---|
| `/sites/ska-all-staff` | Entra group `Agent-Portal-Users` (all assistant users) | `all-staff/*.md` |
| `/sites/ska-nursing-leadership` | Entra group `ska-test-nursing-leaders` only | `nursing-leadership/*.md` |

Test personas for the permission-trimming cases in `evaluation/datasets/guardrails.jsonl`:

| Persona | Member of |
|---|---|
| `staff` (`ska-test-staff`) | `Agent-Portal-Users` |
| `nursing-leader` (`ska-test-leader`) | `Agent-Portal-Users`, `ska-test-nursing-leaders` |

Upload the Markdown files as they are (or saved as .docx). Grant site access to the **groups**, not to
individual users, and do not use "Anyone" or "People in your organisation" sharing links — the preview
ACL ingestion supports neither.
