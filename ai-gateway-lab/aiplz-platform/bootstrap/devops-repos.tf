# The repositories by persona (ADR-002), each in its project (ADR-047): aiplz-platform and aiplz-gateway-config in
# the platform project, agent-<name> in its team's project. Created empty: the local folders are pushed into them
# (guide 2.4). Azure DevOps also creates a default repository named after each project, which nothing uses: delete
# it by hand (README, 2.2).

resource "azuredevops_git_repository" "this" {
  #checkov:skip=CKV2_ADO_1:Solo lab (guide page 09): one reviewer, and you may approve your own pull request; the hospital requires two (four-eyes).
  for_each = local.repositories

  project_id = local.project_ids[each.value.project]
  name       = each.value.name

  initialization {
    init_type = "Uninitialized"
  }

  lifecycle {
    ignore_changes = [initialization]
  }
}
