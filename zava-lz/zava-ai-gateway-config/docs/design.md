# zava-ai-gateway-config — Design

Status: dev and prod values and the first two access contracts written; they plan cleanly against the gateway stacks with mocked providers; not deployed. Decisions: [adr/README.md](adr/README.md) · gateway code:
[../../zava-ai-platform/docs/design.md](../../zava-ai-platform/docs/design.md) · overall:
[../../zava-platform/docs/architecture.md](../../zava-platform/docs/architecture.md)

## 1. Responsibility

Environment values for the AI gateway stacks and every access contract (platform ADR-0015). No Terraform
code; gateway pipelines check out this repository alongside `zava-ai-platform`. Kept separate so
frequent onboarding PRs from app teams don't wait for a gateway code release, and app teams can submit
here without access to gateway code (platform ADR-0090).

```text
zava-ai-gateway-config/
├── dev/
│   ├── <stack>.tfvars …
│   └── access-contracts/<use-case>.tfvars
└── prod/
    └── …
```

## 2. Onboarding (ADR-0001)

1. App team opens a PR adding `access-contracts/<use-case>.tfvars`. Its build validation
   (`pipelines/ci.yml`, ADR-0102) runs fmt, gitleaks and the gateway's `check-config.sh` against the gateway
   code of the target branch.
2. AI-Platform-Ops reviews (allowed models, limits, MCP/A2A grants, app roles) and approves; contracts
   for PHI-classified workloads also need Security-Ops approval (ADR-0003).
3. Branch flow (platform ADR-0056): merge to `develop` applies dev; release to `main` applies prod after
   approval (the push runs `zava-ai-platform/pipelines/gateway.yml`). One Terraform state per contract.

Every contract requires the subscription key **and** an Entra token with app roles
(ai-platform ADR-0011). PII anonymisation and content safety are enforced in the LLM API policies, so contracts can't
turn them off (ai-platform ADR-0031).

## 3. Limits (ADR-0002)

| Limit | Default |
|---|---|
| Tokens per minute | 10,000 |
| Tokens per month | 1,000,000 |

Higher values need a justification in the PR. First contracts (ska ADR-0004): assistant dev 10k TPM / 1M,
assistant prod 20k TPM / 2M, AI Search embeddings 50k TPM; plus the agent portal backend contract.

## 4. Open decisions

None.
