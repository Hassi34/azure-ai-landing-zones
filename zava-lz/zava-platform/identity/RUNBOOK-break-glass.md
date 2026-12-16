# Runbook — emergency access (break-glass) accounts and Security Defaults

Decision: platform ADR-0052, ADR-0111. Done by a Global Administrator in the Entra admin center, not by
Terraform, so no password ever reaches Terraform state.

## 1. Create two emergency access accounts

For each of `breakglass1@<tenant>.onmicrosoft.com` and `breakglass2@<tenant>.onmicrosoft.com`:

1. **Entra admin center → Users → New user.** Use the `*.onmicrosoft.com` domain (cloud-only, no
   dependency on custom DNS), a generic display name, no licence, no mailbox.
2. Assign the **Global Administrator** role permanently (Entra ID Free has no PIM).
3. Register **phishing-resistant** credentials: a FIDO2 security key per account (two different keys,
   stored in two separate safe places). Security Defaults requires MFA for every account and allows no
   exclusions, so these accounts use their keys too.
4. Don't add them to any group, app or Azure role assignment beyond Global Administrator.

## 2. Turn on Security Defaults

**Entra admin center → Overview → Properties → Manage security defaults → Enabled.** It requires MFA for
all users and blocks legacy authentication. It can't be combined with Conditional Access, which needs
P1 — Conditional Access, PIM and access reviews remain documented hospital requirements.

## 3. Monitor their use

Entra ID Free can't export sign-in logs (platform ADR-0064), so:

- check the **Sign-in logs** blade for the two accounts after every quarterly test;
- record each test and any real use in the operations log.

## 4. Test quarterly

Sign in with each account and its key, confirm Global Administrator access, sign out. Record the date.
