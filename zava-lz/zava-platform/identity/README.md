# identity

Entra groups and app registrations for Zava. Design: [../docs/design.md](../docs/design.md#3-identity).
Decisions: platform ADR-0051–0053, 0098, 0104–0112 ([index](../docs/adr/README.md)).

**Status: written and tested with mocked providers; not applied yet.**

Two Terraform roots, split by privilege (platform ADR-0112):

| Root | Run by | Graph rights | Creates |
|---|---|---|---|
| `identity/` | identity pipeline (`sc-identity-prod-apply`) | `Application.ReadWrite.OwnedBy`, `Group.Create`, `User.ReadBasic.All` | 10 persona groups + membership; `app-aigw-dev/prod` (app roles `Model.Invoke`, `MCP.Invoke`, `Agent.Invoke`, scope `access_as_user`, v2 tokens, assignment required); `app-portal-dev/prod` (SPA redirect URIs, `access_as_user` scope, pre-authorized on the gateway, secretless backend credential) |
| `identity/assignments/` | an administrator, locally, with their own sign-in | the administrator's directory role | every app role assignment: `Agent-Portal-Users` members → portal apps + gateway `Agent.Invoke`; agents / managed identities → gateway roles |

Not here: the SharePoint indexer app (added with the staff knowledge assistant, ADR-0110), break-glass
accounts and Security Defaults ([RUNBOOK-break-glass.md](RUNBOOK-break-glass.md), ADR-0111).

## Entra ID Free notes

- Groups can't be assigned to apps on Free, so `identity/assignments/` assigns each member of
  `Agent-Portal-Users` individually (ADR-0107). Re-run it after changing that group's members.
- Groups aren't role-assignable (needs P1).

## Order of operations

1. Bootstrap phase 1 has run (it created the identity state account, identities and Graph grants).
2. `identity/` is applied **by its pipeline** so the pipeline identity owns the groups and apps it
   creates. Applying it locally as yourself would make *you* the owner and lock the pipeline out of
   later changes. Pipeline: `../pipelines/identity.yml` (plan on PRs/`develop`, apply on `main`).
3. An administrator runs `identity/assignments/` locally:

   ```bash
   cd zava-platform/identity/assignments
   az login --tenant <tenant-id>
   cp assignments.tfvars.example assignments.auto.tfvars   # gitignored
   terraform init -backend-config=<identity backend file> -backend-config=key=assignments.tfstate
   terraform plan -out=tfplan && terraform apply tfplan
   ```

   The backend values come from bootstrap's `state_backends["identity-prod"]` output; bootstrap gives
   the operator write access to that container.
4. After the identity apply, switch the Azure DevOps prod approvals from your user to `Platform-Owners`
   (bootstrap follow-up, ADR-0099).
5. Later, when the portal exists, add its redirect URIs and backend managed identity
   (`portal_redirect_uris`, `portal_backend_identities`) by PR; when agents exist, add them to
   `gateway_role_assignments` and re-run the assignments root.

## Inputs

[environments/prod/identity.tfvars](environments/prod/identity.tfvars) (committed, read by the pipeline — membership changes go through PRs, ADR-0117) · [assignments/assignments.tfvars.example](assignments/assignments.tfvars.example)

## Tests

```bash
terraform init -backend=false && terraform test          # identity/: 5 cases
cd assignments && terraform init -backend=false && terraform test   # 3 cases
```
