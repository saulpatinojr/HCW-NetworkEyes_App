#Requires -Version 7.4
<#
.SYNOPSIS
Removes everything deploy.ps1 created, including what Azure and Entra keep in their recycle bins.
.DESCRIPTION
Can be run again after a failure. It touches only the resource group named in terraform.tfvars, the role assignments of
its identity, its Entra registration, and the deleted copies of those. The group must carry the deployment id recorded in
terraform.tfstate; without that file, give the id yourself with -DeploymentId (the group's "deployment" tag).
.EXAMPLE
./cleanup.ps1 -ListOnly
Shows what it would remove and removes nothing.
.EXAMPLE
./cleanup.ps1
Shows the list, asks you to type the resource group's name, then removes it and checks that nothing is left.
#>
param(
    [switch]$ListOnly,
    [string]$DeploymentId,
    # Skips the question. For a run that somebody has already approved.
    [switch]$Approved
)
. (Join-Path $PSScriptRoot 'common.ps1')

$target = Get-Target
Assert-Target $target
$fact = Get-StateFact
Assert-StateMatch $target $fact
$inGroup = "$($target.GroupId)/*"
$marker = "*Deployment: $($target.GroupId)"
# Azure writes the id of a deleted AI account in another form than that of a live one.
$deletedAi = "/subscriptions/$($target.Subscription)/providers/Microsoft.CognitiveServices/locations/*/resourceGroups/$($target.ResourceGroup)/deletedAccounts/*"
$budgets = "https://management.azure.com/subscriptions/$($target.Subscription)/providers/Microsoft.Consumption/budgets?api-version=2023-05-01"
$subscription = @('--subscription', $target.Subscription)

# The identity can hold Reader in other subscriptions too: those in terraform.tfvars now, and those in the state.
$settings = (Get-Content (Join-Path $PSScriptRoot 'terraform.tfvars')) -notmatch '^\s*#' -join "`n"
$scopeText = "$settings`n$($fact ? ($fact.ReaderScopes -join "`n") : '')"
$roleSubscriptions = @($target.Subscription) + @([regex]::Matches($scopeText, "/subscriptions/($script:GuidPattern)") | ForEach-Object { $_.Groups[1].Value }) |
    ForEach-Object { $_.ToLowerInvariant() } | Select-Object -Unique
# Remembered between looks: once the group is gone, nothing in Azure says who its identity was.
$principals = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
$appIds = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
if ($fact -and $fact.PrincipalId) { [void]$principals.Add($fact.PrincipalId) }
if ($fact -and $fact.AppId) { [void]$appIds.Add($fact.AppId) }

function Get-Leftover {
    $group = Get-OwnedGroup $target
    if ($group) {
        [pscustomobject]@{ Kind = 'group'; Name = $group.name; Id = $group.id; Location = $group.location }
        foreach ($item in @(Invoke-Az (@('resource', 'list', '--resource-group', $target.ResourceGroup) + $subscription))) {
            if (-not $item) { continue }
            [pscustomobject]@{ Kind = 'resource'; Name = "$($item.type) $($item.name)"; Id = $item.id; Location = $item.location }
        }
        foreach ($identity in @(Invoke-Az (@('identity', 'list', '--resource-group', $target.ResourceGroup) + $subscription))) {
            if ($identity) { [void]$principals.Add($identity.principalId) }
        }
    }
    # Role assignments outside the group outlive it, as entries for an "unknown" identity.
    if ($principals.Count -gt 0) {
        foreach ($id in $roleSubscriptions) {
            foreach ($role in @(Invoke-Az @('role', 'assignment', 'list', '--all', '--fill-principal-name', 'false', '--subscription', $id))) {
                if ($role -and $principals.Contains($role.principalId) -and "$($role.scope)/" -notlike $inGroup) {
                    [pscustomobject]@{ Kind = 'role'; Name = "$($role.roleDefinitionName) on $($role.scope)"; Id = $role.id; Location = $id }
                }
            }
        }
    }
    foreach ($vault in @(Invoke-Az (@('keyvault', 'list-deleted', '--resource-type', 'vault') + $subscription))) {
        if ($vault -and $vault.properties.vaultId -like $inGroup) {
            [pscustomobject]@{ Kind = 'deleted-vault'; Name = $vault.name; Id = $vault.id; Location = $vault.properties.location }
        }
    }
    foreach ($account in @(Invoke-Az (@('cognitiveservices', 'account', 'list-deleted') + $subscription))) {
        if ($account -and $account.id -like $deletedAi) {
            [pscustomobject]@{ Kind = 'deleted-ai'; Name = $account.name; Id = $account.id; Location = $account.location }
        }
    }
    # A budget outlives its resource group.
    foreach ($budget in @((Invoke-Az @('rest', '--method', 'get', '--url', $budgets)).value)) {
        if ($budget -and $budget.id -like $inGroup) {
            [pscustomobject]@{ Kind = 'budget'; Name = $budget.name; Id = $budget.id; Location = '' }
        }
    }
    $filter = [uri]::EscapeDataString("displayName eq '$($target.Registration)'")
    foreach ($app in @((Invoke-Graph $target GET "applications?`$filter=$filter").value)) {
        if ($app -and $app.notes -like $marker) {
            [void]$appIds.Add($app.appId)
            [pscustomobject]@{ Kind = 'registration'; Name = $app.displayName; Id = $app.id; Location = '' }
        }
    }
    foreach ($app in @((Invoke-Graph $target GET "directory/deletedItems/microsoft.graph.application?`$filter=$filter").value)) {
        if ($app -and $app.notes -like $marker) {
            [void]$appIds.Add($app.appId)
            [pscustomobject]@{ Kind = 'deleted-registration'; Name = $app.displayName; Id = $app.id; Location = '' }
        }
    }
    # Purging a registration leaves its service principal in the recycle bin for 30 days.
    foreach ($principal in @((Invoke-Graph $target GET "directory/deletedItems/microsoft.graph.servicePrincipal?`$filter=$filter").value)) {
        if ($principal -and $appIds.Contains($principal.appId)) {
            [pscustomobject]@{ Kind = 'deleted-principal'; Name = $principal.displayName; Id = $principal.id; Location = '' }
        }
    }
}

$found = @(Get-Leftover)
if ($found) { $found | Format-Table Kind, Name -AutoSize | Out-String -Width 220 | Write-Host }
Write-Host "$($found.Count) items found."
if ($ListOnly) { Write-Host 'List only: nothing was removed.'; return }

$group = Get-OwnedGroup $target
if ($group) {
    $recorded = $fact ? $fact.Deployment : $DeploymentId
    $actual = $group.tags.PSObject.Properties['deployment']?.Value
    if (-not $recorded) {
        throw "This folder has no terraform.tfstate, so it cannot show that $($target.ResourceGroup) is yours. If it is, run again with -DeploymentId $actual"
    }
    if ($recorded -ne $actual) { throw "$($target.ResourceGroup) belongs to deployment '$actual', not '$recorded'. Nothing was changed." }
}

if ($found) {
    if (-not $Approved) {
        Confirm-Name $target.ResourceGroup 'This deletes everything above for good. (Azure support can restore only the database, for 5 days.)'
    }

    foreach ($role in $found | Where-Object Kind -EQ 'role') {
        Invoke-Az @('role', 'assignment', 'delete', '--ids', $role.Id, '--subscription', $role.Location) | Out-Null
    }
    foreach ($budget in $found | Where-Object Kind -EQ 'budget') {
        Invoke-Az @('rest', '--method', 'delete', '--url', "https://management.azure.com$($budget.Id)?api-version=2023-05-01") | Out-Null
    }
    # Without --force a deleted workspace is kept for 14 days and comes back, with its old data, under the same name.
    foreach ($item in $found | Where-Object { $_.Kind -eq 'resource' -and $_.Name -like 'Microsoft.OperationalInsights/workspaces *' }) {
        Invoke-Az (@('monitor', 'log-analytics', 'workspace', 'delete', '--resource-group', $target.ResourceGroup, '--workspace-name',
                ($item.Id -split '/')[-1], '--force', 'true', '--yes') + $subscription) | Out-Null
    }
    if ($found | Where-Object Kind -EQ 'group') {
        Write-Host 'Deleting the resource group. This usually takes several minutes...'
        Invoke-Az (@('group', 'delete', '--name', $target.ResourceGroup, '--yes') + $subscription) | Out-Null
    }
    foreach ($app in $found | Where-Object Kind -EQ 'registration') { Invoke-Graph $target DELETE "applications/$($app.Id)" | Out-Null }

    # The recycle bins fill up a little after the deletions, so look more than once.
    foreach ($attempt in 1..10) {
        $left = @(Get-Leftover)
        foreach ($item in $left) {
            switch ($item.Kind) {
                'deleted-vault' { Invoke-Az (@('keyvault', 'purge', '--name', $item.Name, '--location', $item.Location) + $subscription) -AllowFailure | Out-Null }
                'deleted-ai' {
                    Invoke-Az (@('cognitiveservices', 'account', 'purge', '--name', $item.Name, '--resource-group', $target.ResourceGroup,
                            '--location', $item.Location) + $subscription) -AllowFailure | Out-Null
                }
                { $_ -in 'deleted-registration', 'deleted-principal' } { Invoke-Graph $target DELETE "directory/deletedItems/$($item.Id)" | Out-Null }
            }
        }
        if (-not $left -and $attempt -ge 3) { break }
        Start-Sleep -Seconds 15
    }
    $left = @(Get-Leftover)
    if ($left) {
        $left | Format-Table Kind, Name -AutoSize | Out-String -Width 220 | Write-Host
        throw "$($left.Count) items are still there. Run cleanup.ps1 again in a few minutes; the local files were kept."
    }
}

# Only now: these files describe resources that no longer exist, and hold their secrets.
foreach ($name in 'terraform.tfstate', 'terraform.tfstate.backup', 'generated.auto.tfvars.json', 'local-admin-password.txt') {
    $file = Join-Path $PSScriptRoot $name
    if (Test-Path $file) { Remove-Item $file -Force }
}
if ($principals.Count -eq 0) {
    Write-Warning ('Neither the resource group nor terraform.tfstate was found, so role assignments could not be checked. If you deployed ' +
        'before, look for "Identity not found" under Access control (IAM) of each scanned subscription.')
}
Write-Host 'Clean: nothing of this deployment was found any more, in use or in a recycle bin. terraform.tfvars was kept.'
