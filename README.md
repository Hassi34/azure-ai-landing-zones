# Landing zones workspace

Azure AI platform landing zone work: an AI gateway lab you can build end to end in your own tenant, and an earlier
enterprise-scale estate.

| Folder | What it is |
|---|---|
| `ai-gateway-lab/lab-guide/` | The step-by-step lab guide: sources in `src/`, pages built by `setup.sh` |
| `ai-gateway-lab/aiplz-platform`, `aiplz-gateway-config`, `agent-staff-assistant` | The lab's three repositories, with example values (see below) |
| `ai-gateway-lab/lab.py` | Asks for your values, copies the three repositories into your own folder with them, publishes changes back |
| `zava-lz/` | The earlier, enterprise-scale estate and its project notes |
| `Enterprise-Scale`, `agent-landing-zone`, `terraform-ai-gateway-landing-zone` | Microsoft reference repositories (cloned by `setup.sh`, pinned) |
| `tools/check_public.py` | The privacy check every push runs |

## Start

You need a Mac with `git` and `python3`, an Azure subscription that holds only this lab, and an Azure DevOps
organisation connected to the same tenant (the guide's chapter 1 checks both).

```bash
git clone <this repository's URL> LandingZones && cd LandingZones
bash setup.sh
open ai-gateway-lab/lab-guide/index.html
```

`setup.sh` clones the reference repositories, asks for your values once (tenant ID, subscription, Azure DevOps
organisation, mailbox, a domain for test users, a folder for your copies) and builds the guide with them. Then follow
**12 · Setup guide** from 1.1. Step 1.2 runs `python3 ai-gateway-lab/lab.py copy`, which copies the three repositories
into your folder (`~/ai-gateway-lab` by default, outside OneDrive and iCloud) with your values written in. You build,
commit and push from there to your Azure DevOps organisation.

## Example values

This repository is public, so it holds example values only:

| | Example | Yours |
|---|---|---|
| Tenant ID | `11111111-1111-4111-8111-111111111111` | `TENANT_ID` |
| Subscription ID | `22222222-2222-4222-8222-222222222222` | `SUB_ID` |
| Azure DevOps organisation | `contoso-healthcare` | `ADO_ORG` |
| Admin mailbox | `john.doe@contoso.com` | `ADMIN_EMAIL` |
| Test-user domain | `contoso.com` | `TENANT_DOMAIN` |
| Name suffix | `a23d5` | `SFX`, worked out from your subscription ID |

Yours live in `~/.aiplz-lab.env` on your computer, never in the repository. `lab.py copy` writes them into your copies.
`lab.py publish` copies the changes you made there back here with the examples put back. The pre-push hook
(`tools/check_public.py`) refuses a push that contains any of your values.
