# Input validation: bad values are refused at plan time, before anything is created.

mock_provider "azurerm" {
  mock_data "azurerm_client_config" {
    defaults = {
      object_id       = "11111111-1111-1111-1111-111111111111"
      tenant_id       = "00000000-0000-0000-0000-00000000aaaa"
      subscription_id = "00000000-0000-0000-0000-000000000001"
    }
  }
}

mock_provider "time" {}

mock_provider "azuread" {
  mock_data "azuread_application_published_app_ids" {
    defaults = {
      result = { MicrosoftGraph = "00000003-0000-0000-c000-000000000000" }
    }
  }

  mock_data "azuread_service_principal" {
    defaults = {
      object_id = "22222222-2222-2222-2222-222222222222"
      app_role_ids = {
        "Application.ReadWrite.OwnedBy" = "18a4783c-866b-4cc7-a460-3d5e5662c884"
        "Application.Read.All"          = "9a5d68dd-52b0-4cc2-bd40-abcf44ac3a30"
      }
    }
  }
}

mock_provider "azuredevops" {
  mock_data "azuredevops_group" {
    defaults = {
      descriptor = "vssgp.mock"
    }
  }

  mock_data "azuredevops_agent_queue" {
    defaults = {
      id = 7
    }
  }
}

variables {
  tenant_id            = "00000000-0000-0000-0000-00000000aaaa"
  subscription_id      = "00000000-0000-0000-0000-000000000001"
  azure_devops_org_url = "https://dev.azure.com/contoso-test"
  persona_group_object_ids = {
    platform_engineers = "00000000-0000-0000-0000-0000000000a1"
    gateway_operators  = "00000000-0000-0000-0000-0000000000a2"
    security           = "00000000-0000-0000-0000-0000000000a4"
    finops             = "00000000-0000-0000-0000-0000000000a5"
  }
  agent_workloads = {
    sta = {
      repository_name            = "agent-staff-assistant"
      developers_group_object_id = "00000000-0000-0000-0000-0000000000a3"
    }
  }
}

run "tenant_id_must_be_a_guid" {
  command = plan
  variables {
    tenant_id = "contoso.com"
  }
  expect_failures = [var.tenant_id]
}

run "org_url_must_be_dev_azure_com" {
  command = plan
  variables {
    azure_devops_org_url = "https://dev.azure.com/contoso-test/"
  }
  expect_failures = [var.azure_devops_org_url]
}

run "persona_groups_must_be_distinct" {
  command = plan
  variables {
    persona_group_object_ids = {
      platform_engineers = "00000000-0000-0000-0000-0000000000a1"
      gateway_operators  = "00000000-0000-0000-0000-0000000000a1"
      security           = "00000000-0000-0000-0000-0000000000a4"
      finops             = "00000000-0000-0000-0000-0000000000a5"
    }
  }
  expect_failures = [var.persona_group_object_ids]
}

run "region_is_eastus2_only" {
  command = plan
  variables {
    location = "westeurope"
  }
  expect_failures = [var.location]
}

run "suffix_override_is_validated" {
  command = plan
  variables {
    name_suffix = "UPPER"
  }
  expect_failures = [var.name_suffix]
}

run "approval_timeout_has_bounds" {
  command = plan
  variables {
    approval_timeout_minutes = 5
  }
  expect_failures = [var.approval_timeout_minutes]
}

# ---------------------------------------------------------------------------------------------- agent_workloads (ADR-047)
run "workload_code_is_short_and_lowercase" {
  command = plan
  variables {
    agent_workloads = {
      "Staff" = { repository_name = "agent-staff-assistant", developers_group_object_id = "00000000-0000-0000-0000-0000000000a3" }
    }
  }
  expect_failures = [var.agent_workloads]
}

run "workload_code_needs_two_characters" {
  command = plan
  variables {
    agent_workloads = {
      s = { repository_name = "agent-staff-assistant", developers_group_object_id = "00000000-0000-0000-0000-0000000000a3" }
    }
  }
  expect_failures = [var.agent_workloads]
}

run "workload_repository_starts_with_agent" {
  command = plan
  variables {
    agent_workloads = {
      sta = { repository_name = "staff-assistant", developers_group_object_id = "00000000-0000-0000-0000-0000000000a3" }
    }
  }
  expect_failures = [var.agent_workloads]
}

run "workload_group_must_be_a_guid" {
  command = plan
  variables {
    agent_workloads = {
      sta = { repository_name = "agent-staff-assistant", developers_group_object_id = "grp-agent-sta-devs" }
    }
  }
  expect_failures = [var.agent_workloads]
}

run "workload_repositories_are_unique" {
  command = plan
  variables {
    agent_workloads = {
      sta  = { repository_name = "agent-staff-assistant", developers_group_object_id = "00000000-0000-0000-0000-0000000000a3" }
      sta2 = { repository_name = "agent-staff-assistant", developers_group_object_id = "00000000-0000-0000-0000-0000000000a6" }
    }
  }
  expect_failures = [var.agent_workloads]
}

run "workload_projects_are_unique" {
  command = plan
  variables {
    agent_workloads = {
      sta = { repository_name = "agent-staff-assistant", developers_group_object_id = "00000000-0000-0000-0000-0000000000a3", project_name = "agents" }
      wrt = { repository_name = "agent-ward-rota", developers_group_object_id = "00000000-0000-0000-0000-0000000000a6", project_name = "agents" }
    }
  }
  expect_failures = [var.agent_workloads]
}

run "workload_project_is_not_the_platform_project" {
  command = plan
  variables {
    agent_workloads = {
      sta = { repository_name = "agent-staff-assistant", developers_group_object_id = "00000000-0000-0000-0000-0000000000a3", project_name = "ai-platform" }
    }
  }
  expect_failures = [var.agent_workloads]
}

run "workload_group_is_not_a_persona_group" {
  command = plan
  variables {
    agent_workloads = {
      sta = { repository_name = "agent-staff-assistant", developers_group_object_id = "00000000-0000-0000-0000-0000000000a4" }
    }
  }
  expect_failures = [var.agent_workloads]
}

run "no_agent_workload_is_valid" {
  command = plan
  variables {
    agent_workloads = {}
  }
}
