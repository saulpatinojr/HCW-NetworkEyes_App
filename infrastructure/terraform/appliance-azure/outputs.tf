output "web_url" {
  description = "Where people sign in."
  value       = local.web_url
}

output "resource_group_name" {
  value = azurerm_resource_group.this.name
}

output "migrator_job_name" {
  value = azurerm_container_app_job.migrator.name
}

output "key_vault_name" {
  value = azurerm_key_vault.this.name
}
