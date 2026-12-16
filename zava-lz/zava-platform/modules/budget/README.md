# budget

Subscription budget with alerts at 50/80/100 % of actual cost and a daily cost anomaly alert
(platform ADR-0062, ADR-0078, ADR-0256). AzAPI with an explicit subscription scope, so one root can manage
budgets in many subscriptions.

```hcl
module "budget" {
  source = "git::https://dev.azure.com/<org>/zava/_git/zava-platform//modules/budget?ref=modules/budget/v1.0.0"

  subscription_id = "<subscription GUID>"
  name            = "budget-sub-aigw-dev"
  amount          = 100
  contact_roles   = ["Owner"]
  contact_emails  = ["<alert mailbox>"]

  anomaly_alert = {
    name         = "anomaly-sub-aigw-dev"
    display_name = "sub-aigw-dev"
  }
}
```

| Input | Default | Notes |
|---|---|---|
| `subscription_id` | — | GUID |
| `amount` | — | per time grain, billing currency |
| `name` | `budget-monthly` | |
| `time_grain` | `Monthly` | `Monthly`, `Quarterly`, `Annually` |
| `start_date` / `end_date` | first day of the creation month / Azure default (10 years) | `YYYY-MM-01` / `YYYY-MM-DD` |
| `actual_thresholds` | `[50, 80, 100]` | percent |
| `forecast_thresholds` | `[]` | percent; at most five notifications in total |
| `contact_emails`, `contact_roles`, `contact_groups` | `[]`, `["Owner"]`, `[]` | at least one recipient; groups are action group IDs |
| `anomaly_alert` | enabled, `anomaly-daily` | `emails` default to `contact_emails` (email only); `end_date` defaults to five years after creation |

Outputs: `budget_id`, `anomaly_alert_id`, `notification_keys`.

Resources: `Microsoft.Consumption/budgets@2021-10-01`, `Microsoft.CostManagement/scheduledActions@2022-10-01`
(kind `InsightAlert`), `time_static` (fixes the start date). Providers: azapi `>= 2.13.0, < 3.0.0`,
time `>= 0.14.2, < 1.0.0` (platform ADR-0255).

Rights: `Microsoft.Consumption/budgets/*` and `Microsoft.CostManagement/scheduledActions/*` on the subscription.

## Tests

```bash
terraform init -backend=false
terraform test   # 7 runs, mocked providers
```
