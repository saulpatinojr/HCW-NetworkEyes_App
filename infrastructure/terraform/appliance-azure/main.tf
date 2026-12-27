# NetworkEyes appliance on Azure: the published web, api and migrator images on Container Apps, with PostgreSQL, Key
# Vault, Blob Storage and an optional Azure OpenAI model. deploy.ps1 runs this; cleanup.ps1 removes it.
#
# Nothing here names a real tenant, subscription, person or domain: those come from terraform.tfvars, which git ignores.
# The state file holds secrets and is ignored too.
#
# There is no virtual network on purpose. Creating one makes Azure add a network watcher in a resource group of its own,
# and a delegated subnet can hold up its own deletion. The cost of that choice: PostgreSQL has a public address that
# only Azure addresses can reach, over TLS and with a generated password. Use a private network for anything but a demo.
terraform {
  required_version = ">= 1.11.0"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
    azuread = { source = "hashicorp/azuread", version = "~> 3.0" }
    random  = { source = "hashicorp/random", version = "~> 3.7" }
    time    = { source = "hashicorp/time", version = "~> 0.13" }
  }
}

provider "azurerm" {
  subscription_id     = var.subscription_id
  tenant_id           = var.tenant_id
  storage_use_azuread = true
  # Never register services from here (the provider does it during `plan`): deploy.ps1 checks them first.
  resource_provider_registrations = "none"

  # Deleted vaults, AI accounts and workspaces keep their names for days. Remove them for good on destroy.
  features {
    key_vault {
      purge_soft_delete_on_destroy    = true
      recover_soft_deleted_key_vaults = false
    }
    cognitive_account {
      purge_soft_delete_on_destroy = true
    }
    log_analytics_workspace {
      permanently_delete_on_destroy = true
    }
    resource_group {
      prevent_deletion_if_contains_resources = true
    }
  }
}

provider "azuread" {
  tenant_id = var.tenant_id
}

locals {
  # <type>-<short name>-<job>-<environment>-<region>-01, the pattern of the published image (img-ne-appliance-app).
  name = "ne-appliance-${var.environment}-${var.location_short}"
  # Names that must be unique in all of Azure also carry four random characters, new for each deployment, so a name
  # that Azure still holds from an earlier one cannot block the next. Key Vault allows 24 characters, storage 24 without dashes.
  unique       = random_string.unique.result
  vault_name   = "kv-ne-${var.environment}-${var.location_short}-01-${local.unique}"
  storage_name = "stne${var.environment}${var.location_short}01${local.unique}"

  # Written on the group and the Entra registration: cleanup.ps1 removes only what carries exactly this.
  deployment = "/subscriptions/${var.subscription_id}/resourceGroups/rg-${local.name}-01"

  tags = merge(var.tags, {
    application = "networkeyes"
    component   = "appliance"
    environment = var.environment
    managedBy   = "terraform"
    workload    = "ne"
    deployment  = local.unique
  })

  repository = "docker.io/hybridcloudworks/img-ne-appliance-app"
  web_app    = "ca-ne-web-${var.environment}-${var.location_short}-01"
  api_app    = "ca-ne-api-${var.environment}-${var.location_short}-01"
  # Built from the environment, not read from the apps: the web app and its Entra registration need each other.
  web_url = "https://${local.web_app}.${azurerm_container_app_environment.this.default_domain}"
  api_url = "https://${local.api_app}.internal.${azurerm_container_app_environment.this.default_domain}"

  scope_ids = toset([for scope in var.scope_ids : lower(scope)])

  ai_env = var.ai_enabled ? {
    AZURE_OPENAI_ENDPOINT   = azurerm_cognitive_account.ai[0].endpoint
    AZURE_OPENAI_DEPLOYMENT = azurerm_cognitive_deployment.chat[0].name
  } : {}

  shared_env = merge(local.ai_env, {
    AZURE_CLIENT_ID                      = azurerm_user_assigned_identity.this.client_id
    AZURE_TENANT_ID                      = var.tenant_id
    AZURE_STORAGE_ACCOUNT_NAME           = azurerm_storage_account.this.name
    AZURE_STORAGE_CONTAINER_ENGAGEMENTS  = azurerm_storage_container.this["raw-artifacts"].name
    NETWORK_ASSESSMENT_AI_MODE           = "saas"
    NETWORK_ASSESSMENT_AI_ENGINE_DEFAULT = "azure-openai"
    NETWORK_ASSESSMENT_APPLIANCE_CLOUD   = "azure"
  })
}

resource "random_string" "unique" {
  length  = 4
  upper   = false
  special = false
}

resource "azurerm_resource_group" "this" {
  name     = "rg-${local.name}-01"
  location = var.location
  tags     = local.tags
}

# ---- identity: one managed identity for both apps; no Azure password exists ----

resource "azurerm_user_assigned_identity" "this" {
  name                = "id-${local.name}-01"
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  tags                = local.tags
}

# What the scan may read. Never a write role.
resource "azurerm_role_assignment" "reader" {
  for_each             = local.scope_ids
  scope                = each.value
  role_definition_name = "Reader"
  principal_id         = azurerm_user_assigned_identity.this.principal_id
  principal_type       = "ServicePrincipal"
}

# ---- monitoring ----

resource "azurerm_log_analytics_workspace" "this" {
  name                = "log-${local.name}-01"
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
  daily_quota_gb      = 1
  tags                = local.tags
}

# ---- storage: uploaded documents and generated reports ----

resource "azurerm_storage_account" "this" {
  name                            = local.storage_name
  location                        = azurerm_resource_group.this.location
  resource_group_name             = azurerm_resource_group.this.name
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false
  tags                            = local.tags
}

resource "azurerm_storage_container" "this" {
  for_each              = toset(["raw-artifacts", "deliverables", "engagements"])
  name                  = each.value
  storage_account_id    = azurerm_storage_account.this.id
  container_access_type = "private"
}

resource "azurerm_role_assignment" "blob" {
  scope                = azurerm_storage_account.this.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.this.principal_id
  principal_type       = "ServicePrincipal"
}

# ---- database ----

resource "random_password" "database" {
  length  = 40
  special = false
}

resource "azurerm_postgresql_flexible_server" "this" {
  name                          = "psql-${local.name}-01-${local.unique}"
  location                      = azurerm_resource_group.this.location
  resource_group_name           = azurerm_resource_group.this.name
  version                       = "17"
  sku_name                      = var.database_sku
  storage_mb                    = 32768
  backup_retention_days         = 7
  administrator_login           = "neadmin"
  administrator_password        = random_password.database.result
  public_network_access_enabled = true
  tags                          = local.tags

  lifecycle {
    ignore_changes = [zone]
  }
}

# 0.0.0.0 is Azure's own marker for "addresses inside Azure only"; it does not open the server to the internet.
resource "azurerm_postgresql_flexible_server_firewall_rule" "azure" {
  name             = "allow-azure-services"
  server_id        = azurerm_postgresql_flexible_server.this.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "0.0.0.0"
}

resource "azurerm_postgresql_flexible_server_database" "this" {
  name      = "networkeyes"
  server_id = azurerm_postgresql_flexible_server.this.id
  charset   = "UTF8"
  collation = "en_US.utf8"
}

# ---- AI model (optional) ----

resource "azurerm_cognitive_account" "ai" {
  count                 = var.ai_enabled ? 1 : 0
  name                  = "oai-${local.name}-01-${local.unique}"
  location              = azurerm_resource_group.this.location
  resource_group_name   = azurerm_resource_group.this.name
  kind                  = "OpenAI"
  sku_name              = "S0"
  custom_subdomain_name = "oai-${local.name}-01-${local.unique}"
  local_auth_enabled    = false
  tags                  = local.tags
}

resource "azurerm_cognitive_deployment" "chat" {
  count                = var.ai_enabled ? 1 : 0
  name                 = "chat"
  cognitive_account_id = azurerm_cognitive_account.ai[0].id

  model {
    format  = "OpenAI"
    name    = var.ai_model.name
    version = var.ai_model.version
  }

  sku {
    name     = var.ai_model.sku
    capacity = var.ai_model.capacity
  }
}

resource "azurerm_role_assignment" "ai" {
  count                = var.ai_enabled ? 1 : 0
  scope                = azurerm_cognitive_account.ai[0].id
  role_definition_name = "Cognitive Services OpenAI User"
  principal_id         = azurerm_user_assigned_identity.this.principal_id
  principal_type       = "ServicePrincipal"
}

# ---- secrets ----

data "azurerm_client_config" "current" {}

resource "azurerm_key_vault" "this" {
  name                       = local.vault_name
  location                   = azurerm_resource_group.this.location
  resource_group_name        = azurerm_resource_group.this.name
  tenant_id                  = var.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  # Purge protection cannot be switched off again and would hold the name after a clean-up, so it stays off here.
  soft_delete_retention_days = 7
  purge_protection_enabled   = false
  tags                       = local.tags

  lifecycle {
    precondition {
      condition     = length(local.vault_name) <= 24 && length(local.storage_name) <= 24
      error_message = "The Key Vault or storage name is longer than Azure's 24 characters: shorten environment or location_short."
    }
  }
}

resource "azurerm_role_assignment" "vault_deployer" {
  scope                = azurerm_key_vault.this.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = data.azurerm_client_config.current.object_id
}

resource "azurerm_role_assignment" "vault_app" {
  scope                = azurerm_key_vault.this.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.this.principal_id
  principal_type       = "ServicePrincipal"
}

# A new role assignment takes a while to reach the vault; without the wait the first secret is refused.
resource "time_sleep" "vault_roles" {
  create_duration = "90s"
  triggers = {
    deployer = azurerm_role_assignment.vault_deployer.id
    app      = azurerm_role_assignment.vault_app.id
  }
}

resource "random_password" "session" {
  length  = 64
  special = false
}

resource "random_password" "api_token" {
  length  = 64
  special = false
}

# Base64 of exactly 32 bytes, the only form the images accept.
resource "random_bytes" "encryption" {
  length = 32
}

locals {
  secrets = {
    "database-url" = join("", [
      "postgresql://", azurerm_postgresql_flexible_server.this.administrator_login, ":", random_password.database.result,
      "@", azurerm_postgresql_flexible_server.this.fqdn, ":5432/", azurerm_postgresql_flexible_server_database.this.name,
      "?sslmode=require",
    ])
    "nextauth-secret"           = random_password.session.result
    "api-token"                 = random_password.api_token.result
    "credential-encryption-key" = random_bytes.encryption.base64
    "local-admin-hash"          = var.local_admin_password_hash
  }
  secret_names = toset(["database-url", "nextauth-secret", "api-token", "credential-encryption-key", "local-admin-hash"])

  web_secrets = {
    DATABASE_URL                 = "database-url"
    NEXTAUTH_SECRET              = "nextauth-secret"
    NETWORK_ASSESSMENT_API_TOKEN = "api-token"
    CREDENTIAL_ENCRYPTION_KEY    = "credential-encryption-key"
  }
  api_secrets = {
    DATABASE_URL                 = "database-url"
    NETWORK_ASSESSMENT_API_TOKEN = "api-token"
    CREDENTIAL_ENCRYPTION_KEY    = "credential-encryption-key"
  }
  migrator_secrets = {
    DATABASE_URL         = "database-url"
    LOCAL_ADMIN_PASSWORD = "local-admin-hash"
  }
}

resource "azurerm_key_vault_secret" "this" {
  for_each     = local.secret_names
  name         = each.value
  value        = local.secrets[each.value]
  key_vault_id = azurerm_key_vault.this.id
  depends_on   = [time_sleep.vault_roles]
}

# ---- the apps ----

resource "azurerm_container_app_environment" "this" {
  name                       = "cae-${local.name}-01"
  location                   = azurerm_resource_group.this.location
  resource_group_name        = azurerm_resource_group.this.name
  logs_destination           = "log-analytics"
  log_analytics_workspace_id = azurerm_log_analytics_workspace.this.id
  tags                       = local.tags

  # Azure adds this one (pay per use) by itself. Unwritten, every later deployment would try to remove it.
  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }
}

# Runs once per deployment, started by deploy.ps1: database schema, then the local administrator.
resource "azurerm_container_app_job" "migrator" {
  name                         = "caj-ne-migrator-${var.environment}-${var.location_short}-01"
  location                     = azurerm_resource_group.this.location
  resource_group_name          = azurerm_resource_group.this.name
  container_app_environment_id = azurerm_container_app_environment.this.id
  workload_profile_name        = "Consumption"
  replica_timeout_in_seconds   = 600
  replica_retry_limit          = 1
  tags                         = local.tags

  manual_trigger_config {}

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.this.id]
  }

  dynamic "secret" {
    for_each = toset(values(local.migrator_secrets))
    content {
      name                = secret.value
      identity            = azurerm_user_assigned_identity.this.id
      key_vault_secret_id = azurerm_key_vault_secret.this[secret.value].versionless_id
    }
  }

  template {
    container {
      name   = "migrator"
      image  = "${local.repository}@${var.image_digests.migrator}"
      cpu    = 0.5
      memory = "1Gi"

      dynamic "env" {
        for_each = local.migrator_secrets
        content {
          name        = env.key
          secret_name = env.value
        }
      }
    }
  }
}

resource "azurerm_container_app" "api" {
  name                         = local.api_app
  resource_group_name          = azurerm_resource_group.this.name
  container_app_environment_id = azurerm_container_app_environment.this.id
  revision_mode                = "Single"
  workload_profile_name        = "Consumption"
  tags                         = local.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.this.id]
  }

  dynamic "secret" {
    for_each = toset(values(local.api_secrets))
    content {
      name                = secret.value
      identity            = azurerm_user_assigned_identity.this.id
      key_vault_secret_id = azurerm_key_vault_secret.this[secret.value].versionless_id
    }
  }

  # Internal: only the web app, in the same environment, can reach it.
  ingress {
    external_enabled = false
    target_port      = 8080
    transport        = "http"
    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    # Exactly one: discovery runs inside this process, so scaling to zero would stop a running scan.
    min_replicas = 1
    max_replicas = 1

    container {
      name   = "api"
      image  = "${local.repository}@${var.image_digests.api}"
      cpu    = 1
      memory = "2Gi"

      # Not /ready: before the migrator has run, and while the database restarts, that would restart the app as well.
      liveness_probe {
        transport        = "HTTP"
        path             = "/health"
        port             = 8080
        initial_delay    = 15
        interval_seconds = 30
      }

      dynamic "env" {
        for_each = merge(local.shared_env, { NETWORK_ASSESSMENT_SCOPES = join(" ", sort(local.scope_ids)) })
        content {
          name  = env.key
          value = env.value
        }
      }
      dynamic "env" {
        for_each = local.api_secrets
        content {
          name        = env.key
          secret_name = env.value
        }
      }
    }
  }
}

resource "azurerm_container_app" "web" {
  name                         = local.web_app
  resource_group_name          = azurerm_resource_group.this.name
  container_app_environment_id = azurerm_container_app_environment.this.id
  revision_mode                = "Single"
  workload_profile_name        = "Consumption"
  tags                         = local.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.this.id]
  }

  dynamic "secret" {
    for_each = toset(values(local.web_secrets))
    content {
      name                = secret.value
      identity            = azurerm_user_assigned_identity.this.id
      key_vault_secret_id = azurerm_key_vault_secret.this[secret.value].versionless_id
    }
  }

  ingress {
    external_enabled = true
    target_port      = 3000
    transport        = "http"
    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    min_replicas = 1
    max_replicas = 1

    container {
      name   = "web"
      image  = "${local.repository}@${var.image_digests.web}"
      cpu    = 0.5
      memory = "1Gi"

      liveness_probe {
        transport        = "TCP"
        port             = 3000
        initial_delay    = 10
        interval_seconds = 30
      }

      dynamic "env" {
        for_each = merge(local.shared_env, {
          NEXTAUTH_URL                                           = local.web_url
          AZURE_AD_TENANT_ID                                     = var.tenant_id
          AZURE_AD_CLIENT_ID                                     = azuread_application.web.client_id
          NETWORK_ASSESSMENT_API_INTERNAL_URL                    = local.api_url
          NETWORK_ASSESSMENT_IMAGE_UPDATE_CHECK_INTERVAL_MINUTES = "0"
        })
        content {
          name  = env.key
          value = env.value
        }
      }
      dynamic "env" {
        for_each = local.web_secrets
        content {
          name        = env.key
          secret_name = env.value
        }
      }
    }
  }
}

# ---- spend guard: an email at 80 and 100 percent. It warns; it does not stop anything. ----

resource "azurerm_consumption_budget_resource_group" "this" {
  count             = length(var.alert_emails) > 0 ? 1 : 0
  name              = "budget-${local.name}-01"
  resource_group_id = azurerm_resource_group.this.id
  amount            = var.monthly_budget
  time_grain        = "Monthly"

  time_period {
    start_date = var.budget_start_date
  }

  dynamic "notification" {
    for_each = [80, 100]
    content {
      threshold      = notification.value
      operator       = "GreaterThanOrEqualTo"
      threshold_type = "Actual"
      contact_emails = var.alert_emails
    }
  }

  lifecycle {
    ignore_changes = [time_period]
  }
}
