# 2. How we work (the owner's standing instructions)

These are instructions the owner gave over the conversations, in force until they change them.

## Decisions

- **Decide small details yourself.** Use the most standard Cloud Adoption Framework / Azure Landing Zones
  practice and the three Microsoft reference repos, and **always prefer the cheapest option to run**. Don't
  ask about tiny details. (Given on 2026-11-15; before that, the planning phase asked about everything.)
- **Ask only about big, costly or hard-to-reverse choices**, or when a choice contradicts an existing ADR in
  a way the owner should see. Ask **in chat** (a question with options), never by writing questions into
  documents.
- **Record every decision as an ADR** (MADR style, per repository, "Decided by: Claude, under the owner's
  standing instruction (CAF practice, Microsoft reference repos, lowest cost)" when Claude decided), and
  summarise new decisions in the closing message so the owner can reverse any.
- Look things up online when a decision depends on current Microsoft guidance; reason from several sources.

## Technology

- Infrastructure as code: **Terraform** only. Pipelines: **Azure DevOps** (Azure Repos, YAML pipelines).
- Five repositories (folders now, Azure Repos later) — consolidated on the owner's request to keep the
  number of repos practical (platform ADR-0090).
- Layers find each other by **deterministic names and data sources**, never `terraform_remote_state`.

## Accounts and subscriptions

- Use **john.doe@contoso.com** throughout. The browser and the terminal (`az login`) are signed in with it.
- Tenant **Zava** `11111111-1111-4111-8111-111111111111` — always pin it. The same `az login` also sees
  45 subscriptions of another tenant (`55555555-…`): **never touch them**.
- `sub-platform` = the free-trial "Azure subscription 1" `22222222-2222-4222-8222-222222222222`, $200 credit,
  renamed by the owner. Spend most lab cost there. The owner accepts that the credit may run out (~10 days of
  a running hub) — platform ADR-0122.
- Other subscriptions (`sub-aigw-dev/prod`, `sub-ska-dev/prod`, `sub-portal`, `sub-canary`) are still to be
  created by the owner; they bill the Customer Agreement directly.

## Cost

- Keep it cheap. Lifecycle (decided 2026-11-16): **build everything, learn it, tear down the cost layers
  within a day, rebuild on demand**. Running everything ≈ $75/day; foundations left after teardown ≈ $1.50–2/day.

## Safety rules (always)

- **No deployments or changes** to Azure, Entra or Azure DevOps without the owner's explicit approval.
  Read-only lookups against the Zava tenant are fine.
- The Azure DevOps **PAT is created by the owner**, exported as `AZDO_PERSONAL_ACCESS_TOKEN`, never written
  to a file. Never enter passwords or credentials anywhere.
- `zava-lz` is **not a git repository**: don't `git init` or commit unless asked.
- Keep `.terraform` out of OneDrive: set `TF_DATA_DIR` and `TF_PLUGIN_CACHE_DIR` to a scratch folder.
- Treat information about the owner as private.

## Ways of working

- **Use parallel sessions** to parallelise independent work (the owner asked for this). Give each session a
  complete brief, an ADR number range and files it must not touch; verify its output before reporting it as
  done.
- Report outcomes faithfully: what was verified, what wasn't, what failed.
- Keep this `project-context/` folder current at the end of each working session.
