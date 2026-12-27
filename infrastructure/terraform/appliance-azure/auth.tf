# Sign-in with Microsoft Entra ID. An Entra registration belongs to the tenant, so it cannot sit in the resource group;
# it carries the resource group's full id in its notes and cleanup.ps1 removes it, from the recycle bin as well.
#
# Only assigned people can sign in (app_role_assignment_required). Entra refuses user consent for such an app, so the
# four sign-in permissions are granted here, once, for the tenant.

data "azuread_application_published_app_ids" "well_known" {}

data "azuread_service_principal" "graph" {
  client_id = data.azuread_application_published_app_ids.well_known.result["MicrosoftGraph"]
}

locals {
  graph_scopes = ["openid", "profile", "email", "User.Read"]
}

resource "azuread_application" "web" {
  display_name            = "app-${local.name}-01"
  notes                   = "NetworkEyes appliance sign-in, managed by Terraform. Deployment: ${local.deployment}"
  sign_in_audience        = "AzureADMyOrg"
  prevent_duplicate_names = true
  owners                  = [data.azurerm_client_config.current.object_id]

  web {
    redirect_uris = ["${local.web_url}/api/auth/callback/microsoft-entra-id"]
  }

  required_resource_access {
    resource_app_id = data.azuread_service_principal.graph.client_id
    dynamic "resource_access" {
      for_each = local.graph_scopes
      content {
        id   = data.azuread_service_principal.graph.oauth2_permission_scope_ids[resource_access.value]
        type = "Scope"
      }
    }
  }
}

resource "azuread_service_principal" "web" {
  client_id                    = azuread_application.web.client_id
  app_role_assignment_required = true
  notes                        = azuread_application.web.notes
  owners                       = [data.azurerm_client_config.current.object_id]
}

resource "azuread_service_principal_delegated_permission_grant" "graph" {
  service_principal_object_id          = azuread_service_principal.web.object_id
  resource_service_principal_object_id = data.azuread_service_principal.graph.object_id
  claim_values                         = local.graph_scopes
}

resource "azuread_app_role_assignment" "users" {
  for_each            = toset(var.user_object_ids)
  app_role_id         = "00000000-0000-0000-0000-000000000000" # the default access role
  principal_object_id = each.value
  resource_object_id  = azuread_service_principal.web.object_id
}

# No client secret: many tenants forbid them, and one would expire. The web app proves who it is with a short-lived token
# of its managed identity (lib/entra-client-auth.ts), and this is what makes Entra accept that token.
resource "azuread_application_federated_identity_credential" "web" {
  application_id = azuread_application.web.id
  display_name   = "web-managed-identity"
  description    = "The appliance's managed identity signs in as this application."
  audiences      = ["api://AzureADTokenExchange"]
  issuer         = "https://login.microsoftonline.com/${var.tenant_id}/v2.0"
  subject        = azurerm_user_assigned_identity.this.principal_id
}
