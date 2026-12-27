variable "subscription_id" {
  type        = string
  description = "The subscription to deploy into. No default, and never the Azure CLI's current one."
  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$", var.subscription_id))
    error_message = "subscription_id must be a GUID."
  }
}

variable "tenant_id" {
  type        = string
  description = "The Entra tenant (directory) of that subscription."
  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$", var.tenant_id))
    error_message = "tenant_id must be a GUID."
  }
}

variable "environment" {
  type        = string
  description = "The environment word in every name and tag: demo, dev or test."
  default     = "demo"
  validation {
    condition     = can(regex("^[a-z][a-z0-9]{1,4}$", var.environment))
    error_message = "environment must be 2 to 5 lower-case letters or digits (Key Vault names are short)."
  }
}

variable "location" {
  type        = string
  description = "Azure region."
  default     = "centralus"
}

variable "location_short" {
  type        = string
  description = "The region's short code in every name; change it together with location."
  default     = "cus"
  validation {
    condition     = can(regex("^[a-z0-9]{2,4}$", var.location_short))
    error_message = "location_short must be 2 to 4 lower-case letters or digits."
  }
}

variable "scope_ids" {
  type        = list(string)
  description = "What the scan may read (Reader only): /subscriptions/<guid> or /subscriptions/<guid>/resourceGroups/<name>."
  validation {
    condition     = length(var.scope_ids) > 0 && alltrue([for s in var.scope_ids : can(regex("^/subscriptions/[0-9a-fA-F-]{36}(/resourceGroups/[^/]+)?$", s))])
    error_message = "scope_ids needs at least one /subscriptions/<guid> or /subscriptions/<guid>/resourceGroups/<name>."
  }
}

variable "user_object_ids" {
  type        = list(string)
  description = "Entra object ids of the people (or groups) who may sign in. Nobody else in the tenant can."
  validation {
    condition     = length(var.user_object_ids) > 0 && alltrue([for o in var.user_object_ids : can(regex("^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$", o))])
    error_message = "user_object_ids needs at least one GUID (an Entra object id, not an email address)."
  }
}

variable "image_digests" {
  type        = object({ web = string, api = string, migrator = string })
  description = "The published images by fingerprint. deploy.ps1 fills this in from a release version."
  validation {
    condition     = alltrue([for d in values(var.image_digests) : can(regex("^sha256:[0-9a-f]{64}$", d))])
    error_message = "Each image digest must be sha256: followed by 64 hexadecimal characters."
  }
}

variable "local_admin_password_hash" {
  type        = string
  sensitive   = true
  description = "PBKDF2 hash of the local administrator's password (format: lib/local-admin.ts). deploy.ps1 generates it."
  validation {
    condition     = can(regex("^pbkdf2\\$sha256\\$210000\\$[A-Za-z0-9+/=]+\\$[A-Za-z0-9+/=]+$", var.local_admin_password_hash))
    error_message = "local_admin_password_hash must be pbkdf2$sha256$210000$<salt>$<hash>, never the password itself."
  }
}

variable "database_sku" {
  type        = string
  description = "PostgreSQL size. The default is the smallest."
  default     = "B_Standard_B1ms"
}

variable "ai_enabled" {
  type        = bool
  description = "Create an Azure OpenAI model for analysis, reports and chat. false: discovery and rule checks still work."
  default     = true
}

variable "ai_model" {
  type        = object({ name = string, version = string, sku = string, capacity = number })
  description = "The model. DataZoneStandard keeps processing inside the region's data zone; capacity is in thousands of tokens per minute."
  default     = { name = "gpt-5.4-mini", version = "2026-03-17", sku = "DataZoneStandard", capacity = 50 }
}

variable "monthly_budget" {
  type        = number
  description = "Monthly amount, in the billing currency, the budget emails are measured against. It warns; it does not stop spending."
  default     = 75
}

variable "alert_emails" {
  type        = list(string)
  description = "Who is emailed at 80 and 100 percent. Empty: no budget is created."
  default     = []
}

variable "budget_start_date" {
  type        = string
  description = "First day of the current month, for example 2026-12-01T00:00:00Z. deploy.ps1 fills this in."
  validation {
    condition     = can(regex("^[0-9]{4}-(0[1-9]|1[0-2])-01T00:00:00Z$", var.budget_start_date))
    error_message = "budget_start_date must be the first day of a month, for example 2026-12-01T00:00:00Z."
  }
}

variable "tags" {
  type        = map(string)
  description = "Extra tags for every resource. The tags cleanup.ps1 relies on cannot be overridden."
  default     = {}
}
