# modules

Shared Terraform modules (platform ADR-0088, ADR-0089). Other repositories reference them by prefixed
tag: `git::https://dev.azure.com/<org>/zava/_git/zava-platform//modules/<name>?ref=modules/<name>/vX.Y.Z`;
folders inside this repository use relative paths.

| Module | Status |
|---|---|
| [naming](naming) | written, tested (4 cases) |
| [tags](tags) | written, validated |
| [private-endpoint](private-endpoint) | written, tested (3 cases) — platform ADR-0219 |
| [subnet-baseline](subnet-baseline) | written, tested (6 cases) — platform ADR-0257 |
| [budget](budget) | written, tested (7 cases) — platform ADR-0256 |

Shared modules declare provider version ranges; the roots that call them pin exact versions (platform ADR-0255).

Design: [../docs/design.md](../docs/design.md#6-modules).
