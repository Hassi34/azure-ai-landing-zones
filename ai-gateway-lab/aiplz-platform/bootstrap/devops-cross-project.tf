# What an agent project's pipelines may read in the platform project (ADR-047), with the job authorization scope still
# limited to their own project (devops-project.tf):
#   - aiplz-platform: the shared templates and scripts (repository resource @platform, checked out in every job) and
#     the Terraform module sources git::.../ai-platform/_git/aiplz-platform//modules/<name>?ref=<tag>;
#   - the lab-up pipeline: <repo>-up's pipeline resources trigger on its lab_prove_<env> stages.
# A job's token is then the project-scoped identity "<project> Build Service (<organisation>)". Microsoft documents
# granting that identity access to another project of the organisation instead of widening the job scope (Learn,
# "Understand job access tokens", Configure permissions for a project to access another project:
# https://learn.microsoft.com/azure/devops/pipelines/process/access-tokens). It joins the platform project's Readers:
# the same read-only rights the team's people have there (view the project and its pipelines, read its repositories).
# The repository resource itself is authorised per pipeline in devops-authorizations.tf.
# verify on the first deployment: the identity exists right after the project is created and the lookup finds it; if
# not, add "<project> Build Service (<organisation>)" to the platform project's Readers by hand (bootstrap README).

# Azure DevOps creates the project's build identity asynchronously; the lookup waits for it (and, as a dependency,
# is read at apply time while the project is new).
resource "time_sleep" "workload_project" {
  for_each = local.workloads

  create_duration = "60s"

  triggers = {
    project_id = azuredevops_project.workload[each.key].id
  }
}

data "azuredevops_identity_user" "workload_build_service" {
  for_each = local.workloads

  name          = "${azuredevops_project.workload[each.key].name} Build Service (${local.ado_organization})"
  search_filter = "General"

  depends_on = [time_sleep.workload_project]
}

# Group memberships go through the Graph API, which takes subject descriptors (the provider passes each member as
# the membership's SubjectDescriptor): subject_descriptor, not the identity descriptor.
resource "azuredevops_group_membership" "workload_build_service_platform_readers" {
  for_each = local.workloads

  group   = data.azuredevops_group.project["platform/Readers"].descriptor
  members = [data.azuredevops_identity_user.workload_build_service[each.key].subject_descriptor]
  mode    = "add"
}
