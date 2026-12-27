# Runs offline: every provider is mocked, so nothing here signs in or creates anything.
mock_provider "azurerm" {
  mock_data "azurerm_client_config" {
    defaults = { object_id = "00000000-0000-0000-0000-000000000004" }
  }
  mock_resource "azurerm_container_app_environment" {
    defaults = { id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg/providers/Microsoft.App/managedEnvironments/cae", default_domain = "example.azurecontainerapps.io" }
  }
}
override_resource {
  target          = azurerm_user_assigned_identity.this
  override_during = plan
  values          = { id = "/subscriptions/00000000-0000-0000-0000-000000000001/resourceGroups/rg/providers/Microsoft.ManagedIdentity/userAssignedIdentities/id", principal_id = "00000000-0000-0000-0000-000000000021", client_id = "00000000-0000-0000-0000-000000000022" }
}
mock_provider "azuread" {
  mock_resource "azuread_application" {
    defaults = { id = "/applications/00000000-0000-0000-0000-000000000005", client_id = "00000000-0000-0000-0000-000000000006" }
  }
  mock_resource "azuread_service_principal" {
    defaults = { object_id = "00000000-0000-0000-0000-000000000007" }
  }
  mock_data "azuread_application_published_app_ids" {
    defaults = { result = { MicrosoftGraph = "00000000-0000-0000-0000-000000000009" } }
  }
  mock_data "azuread_service_principal" {
    defaults = {
      client_id = "00000000-0000-0000-0000-000000000009"
      object_id = "00000000-0000-0000-0000-000000000008"
      oauth2_permission_scope_ids = {
        openid      = "00000000-0000-0000-0000-000000000011"
        profile     = "00000000-0000-0000-0000-000000000012"
        email       = "00000000-0000-0000-0000-000000000013"
        "User.Read" = "00000000-0000-0000-0000-000000000014"
      }
    }
  }
}
mock_provider "time" {}

variables {
  subscription_id           = "00000000-0000-0000-0000-000000000001"
  tenant_id                 = "00000000-0000-0000-0000-000000000002"
  scope_ids                 = ["/subscriptions/00000000-0000-0000-0000-000000000001"]
  user_object_ids           = ["00000000-0000-0000-0000-000000000003"]
  budget_start_date         = "2026-12-01T00:00:00Z"
  local_admin_password_hash = "pbkdf2$sha256$210000$AAAAAAAAAAAAAAAAAAAAAA==$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="
  image_digests = {
    web      = "sha256:0000000000000000000000000000000000000000000000000000000000000000"
    api      = "sha256:0000000000000000000000000000000000000000000000000000000000000000"
    migrator = "sha256:0000000000000000000000000000000000000000000000000000000000000000"
  }
}

run "defaults" {
  command = plan

  assert {
    condition     = azurerm_resource_group.this.name == "rg-ne-appliance-demo-cus-01"
    error_message = "The resource group must follow the naming convention."
  }
  assert {
    condition     = azurerm_resource_group.this.tags["application"] == "networkeyes" && azurerm_resource_group.this.tags["managedBy"] == "terraform"
    error_message = "cleanup.ps1 deletes only a group that carries these tags."
  }
  assert {
    condition     = !azurerm_container_app.api.ingress[0].external_enabled
    error_message = "The API must not be reachable from the internet."
  }
  assert {
    condition     = azuread_service_principal.web.app_role_assignment_required
    error_message = "Only assigned people may sign in."
  }
  assert {
    condition = (
      azuread_application_federated_identity_credential.web.issuer == "https://login.microsoftonline.com/${var.tenant_id}/v2.0" &&
      azuread_application_federated_identity_credential.web.audiences == tolist(["api://AzureADTokenExchange"]) &&
      azuread_application_federated_identity_credential.web.subject == "00000000-0000-0000-0000-000000000021" &&
      !contains(keys(local.web_secrets), "AZURE_AD_CLIENT_SECRET")
    )
    error_message = "Sign-in must use the managed identity: many tenants forbid a client secret."
  }
  assert {
    condition     = endswith(azuread_application.web.notes, "Deployment: /subscriptions/${var.subscription_id}/resourceGroups/rg-ne-appliance-demo-cus-01")
    error_message = "cleanup.ps1 recognises the registration by the full resource group id at the end of its notes."
  }
  assert {
    condition     = !azurerm_key_vault.this.purge_protection_enabled && azurerm_key_vault.this.soft_delete_retention_days == 7
    error_message = "Purge protection would keep the vault's name after a clean-up."
  }
  assert {
    condition     = !azurerm_storage_account.this.shared_access_key_enabled && !azurerm_storage_account.this.allow_nested_items_to_be_public
    error_message = "Storage must accept Entra identities only."
  }
  assert {
    condition     = alltrue([for role in azurerm_role_assignment.reader : role.role_definition_name == "Reader"])
    error_message = "The scan must never hold a write role."
  }
}

run "longest_names_fit" {
  command = plan
  variables {
    environment    = "stage"
    location_short = "cus"
  }
}

run "extra_tags_cannot_replace_the_cleanup_tags" {
  command = plan
  variables {
    tags = { application = "other", managedBy = "hand", costCenter = "x" }
  }
  assert {
    condition     = azurerm_resource_group.this.tags["application"] == "networkeyes" && azurerm_resource_group.this.tags["managedBy"] == "terraform" && azurerm_resource_group.this.tags["costCenter"] == "x"
    error_message = "Extra tags must be added without replacing the clean-up tags."
  }
}

run "no_ai" {
  command = plan
  variables {
    ai_enabled = false
  }
  assert {
    condition     = length(azurerm_cognitive_account.ai) == 0 && length(azurerm_cognitive_deployment.chat) == 0
    error_message = "ai_enabled = false must create no AI resource."
  }
}

run "refuses_a_plain_password" {
  command = plan
  variables {
    local_admin_password_hash = "not-a-hash"
  }
  expect_failures = [var.local_admin_password_hash]
}

run "refuses_a_moving_tag" {
  command = plan
  variables {
    image_digests = { web = "web-latest", api = "api-latest", migrator = "migrator-latest" }
  }
  expect_failures = [var.image_digests]
}
