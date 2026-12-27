#Requires -Version 7.4
# Runs the real cleanup.ps1 against a pretend Azure: `az` and the Graph calls are replaced by functions over a list in
# memory, in a temporary copy of the folder. Nothing signs in and nothing real is read or removed.
#   pwsh -NoProfile -File cleanup.tests.ps1
$ErrorActionPreference = 'Stop'
$source = Split-Path $PSScriptRoot
$sub = '00000000-0000-0000-0000-000000000001'
$otherSub = '00000000-0000-0000-0000-000000000021'
$groupId = "/subscriptions/$sub/resourceGroups/rg-ne-appliance-demo-cus-01"
$deletedAiBase = "/subscriptions/$sub/providers/Microsoft.CognitiveServices/locations/centralus/resourceGroups"
$failures = 0

function global:Start-Sleep { }

function global:az {
    $line = $args -join ' '
    $global:LASTEXITCODE = 0
    $cloud = $global:Cloud
    $given = { param($name) $args2 = $line -split ' '; $args2[[array]::IndexOf($args2, $name) + 1] }
    $result = switch -Wildcard ($line) {
        'account show*' { @{ id = $sub; name = 'pretend'; tenantId = '00000000-0000-0000-0000-000000000002' } }
        'account get-access-token*' { @{ accessToken = 'pretend' } }
        'group exists*' { [bool]$cloud.Group }
        'group show*' { $cloud.Group }
        'resource list*' { , @($cloud.Resources) }
        'identity list*' { , @(@{ principalId = 'p-ours' }) }
        'role assignment list*' { , @($cloud.Roles | Where-Object sub -EQ (& $given '--subscription')) }
        'keyvault list-deleted*' { , @($cloud.DeletedVaults) }
        'cognitiveservices account list-deleted*' { , @($cloud.DeletedAi) }
        'cognitiveservices account purge*' { $name = & $given '--name'; $cloud.DeletedAi = @($cloud.DeletedAi | Where-Object name -NE $name); $cloud.Log += "purge $name" }
        'rest --method get*Microsoft.Consumption/budgets*' { @{ value = @($cloud.Budgets) } }
        'rest --method delete*' { $cloud.Budgets = @($cloud.Budgets | Where-Object { $line -notlike "*$($_.id)?*" }); $cloud.Log += 'budget' }
        'role assignment delete*' { $id = & $given '--ids'; $cloud.Roles = @($cloud.Roles | Where-Object id -NE $id); $cloud.Log += "role $id" }
        '*workspace delete*' { $cloud.Log += "workspace force=$($line -match '--force true')" }
        'group delete*' {
            $cloud.Group = $null; $cloud.Log += 'group'
            # The form Azure really returns, seen on 2026-12-27.
            $cloud.DeletedAi += @{ name = 'oai-ours'; location = 'centralus'; id = "$deletedAiBase/rg-ne-appliance-demo-cus-01/deletedAccounts/oai-ours" }
            $cloud.DeletedVaults += @{ name = 'kv-ours'; id = 'v'; properties = @{ vaultId = "$groupId/providers/x/kv-ours"; location = 'centralus' } }
        }
        'keyvault purge*' { $name = & $given '--name'; $cloud.DeletedVaults = @($cloud.DeletedVaults | Where-Object name -NE $name); $cloud.Log += "purge $name" }
        default { $global:LASTEXITCODE = 1; Write-Error "unexpected: az $line" -ErrorAction Continue }
    }
    if ($null -ne $result) { ConvertTo-Json -InputObject $result -Depth 9 }
}

function global:Invoke-RestMethod {
    param($Method, $Uri, $Authentication, $Token)
    $path = $Uri -replace '^https://graph.microsoft.com/v1.0/', ''
    $cloud = $global:Cloud
    if ($Method -eq 'DELETE') {
        $id = ($path -split '/')[-1]
        $cloud.Log += "graph $path"
        if ($path -like 'applications/*') {
            $app = $cloud.Apps | Where-Object id -EQ $id
            $cloud.DeletedApps += $app
            $cloud.DeletedPrincipals += [pscustomobject]@{ id = "sp-$id"; appId = $app.appId; displayName = $app.displayName }
            $cloud.Apps = @($cloud.Apps | Where-Object id -NE $id)
        }
        $cloud.DeletedApps = @($cloud.DeletedApps | Where-Object { $path -like 'applications/*' -or $_.id -ne $id })
        $cloud.DeletedPrincipals = @($cloud.DeletedPrincipals | Where-Object id -NE $id)
        return
    }
    $value = switch -Wildcard ($path) {
        'applications*' { $cloud.Apps }
        '*microsoft.graph.application*' { $cloud.DeletedApps }
        '*microsoft.graph.servicePrincipal*' { $cloud.DeletedPrincipals }
    }
    [pscustomobject]@{ value = @($value) }
}

function New-Cloud {
    $app = { param($id, $subscription) [pscustomobject]@{ id = $id; appId = "client-$id"; displayName = 'app-ne-appliance-demo-cus-01'
            notes = "Managed by Terraform. Deployment: /subscriptions/$subscription/resourceGroups/rg-ne-appliance-demo-cus-01" } }
    @{
        Group             = @{ id = $groupId; name = 'rg-ne-appliance-demo-cus-01'; location = 'centralus'; tags = @{ application = 'networkeyes'; managedBy = 'terraform'; deployment = 'ab12' } }
        Resources         = @(@{ type = 'Microsoft.OperationalInsights/workspaces'; name = 'log'; id = "$groupId/providers/x/log"; location = 'centralus' })
        Roles             = @(
            @{ id = 'r-home'; sub = $sub; principalId = 'p-ours'; scope = "/subscriptions/$sub"; roleDefinitionName = 'Reader' }
            @{ id = 'r-other'; sub = $otherSub; principalId = 'p-ours'; scope = "/subscriptions/$otherSub"; roleDefinitionName = 'Reader' }
            @{ id = 'r-stranger'; sub = $sub; principalId = 'p-stranger'; scope = "/subscriptions/$sub"; roleDefinitionName = 'Owner' }
        )
        DeletedVaults     = @(@{ name = 'kv-stranger'; id = 's'; properties = @{ vaultId = "/subscriptions/$sub/resourceGroups/rg-other/providers/x/kv"; location = 'centralus' } })
        DeletedAi         = @(@{ name = 'oai-stranger'; location = 'centralus'; id = "$deletedAiBase/rg-other/deletedAccounts/oai-stranger" })
        Budgets           = @(
            @{ name = 'budget'; id = "$groupId/providers/Microsoft.Consumption/budgets/budget" }
            @{ name = 'budget-stranger'; id = "/subscriptions/$sub/providers/Microsoft.Consumption/budgets/budget-stranger" }
        )
        Apps              = @((& $app 'ours' $sub), (& $app 'colleague' $otherSub))
        DeletedApps       = @()
        DeletedPrincipals = @([pscustomobject]@{ id = 'sp-stranger'; appId = 'client-stranger'; displayName = 'app-ne-appliance-demo-cus-01' })
        Log               = @()
    }
}

# Runs cleanup.ps1 in a fresh copy; returns the error text ('' when it finished) and whether the state file is still there.
function Invoke-Case([string]$Environment = 'demo', [switch]$NoState, [string]$StateDeployment = 'ab12', [hashtable]$Arguments = @{}) {
    $folder = Join-Path ([IO.Path]::GetTempPath()) "cleanup-test-$([guid]::NewGuid().ToString('N'))"
    New-Item -ItemType Directory $folder | Out-Null
    try {
        Copy-Item (Join-Path $source 'cleanup.ps1'), (Join-Path $source 'common.ps1') $folder
        @("subscription_id = ""$sub""", 'tenant_id = "00000000-0000-0000-0000-000000000002"', "environment = ""$Environment""",
            "scope_ids = [""/subscriptions/$sub""]") | Set-Content (Join-Path $folder 'terraform.tfvars')
        $state = Join-Path $folder 'terraform.tfstate'
        if (-not $NoState) {
            $entry = { param($type, $name, $value) @{ mode = 'managed'; type = $type; name = $name; instances = @(@{ attributes = $value }) } }
            @{ resources = @(
                    (& $entry 'azurerm_resource_group' 'this' @{ id = $groupId })
                    (& $entry 'random_string' 'unique' @{ result = $StateDeployment })
                    (& $entry 'azurerm_user_assigned_identity' 'this' @{ principal_id = 'p-ours' })
                    (& $entry 'azurerm_role_assignment' 'reader' @{ scope = "/subscriptions/$otherSub" })
                    (& $entry 'azuread_application' 'web' @{ client_id = 'client-ours' })
                ) } | ConvertTo-Json -Depth 9 | Set-Content $state
        }
        $message = ''
        try { & (Join-Path $folder 'cleanup.ps1') -Approved @Arguments *> $null } catch { $message = $_.Exception.Message }
        return [pscustomobject]@{ Error = $message; StateKept = Test-Path $state }
    }
    finally { Remove-Item $folder -Recurse -Force }
}

function Assert-That([string]$What, [bool]$Condition) {
    Write-Host "$($Condition ? 'pass' : 'FAIL')  $What"
    if (-not $Condition) { $script:failures++ }
}

$global:Cloud = New-Cloud
$run = Invoke-Case
Assert-That "removes everything of this deployment ($($run.Error))" ($run.Error -eq '' -and -not $run.StateKept -and -not $Cloud.Group)
Assert-That 'removes Reader in the other subscription, and no stranger''s role' (($Cloud.Roles.id -join ',') -eq 'r-stranger')
Assert-That 'deletes the workspace with --force' ($Cloud.Log -contains 'workspace force=True')
Assert-That 'purges its own vault only' (($Cloud.DeletedVaults.name -join ',') -eq 'kv-stranger')
Assert-That 'purges its own AI account only' (($Cloud.DeletedAi.name -join ',') -eq 'oai-stranger')
Assert-That 'deletes its own budget only' (($Cloud.Budgets.name -join ',') -eq 'budget-stranger')
Assert-That 'keeps a colleague''s registration of the same name' (($Cloud.Apps.id -join ',') -eq 'colleague' -and -not $Cloud.DeletedApps)
Assert-That 'purges its own service principal only' (($Cloud.DeletedPrincipals.id -join ',') -eq 'sp-stranger')

$global:Cloud = New-Cloud
$Cloud.Group = $null
$run = Invoke-Case
Assert-That "finds leftover roles after the group was deleted by hand ($($run.Error))" ($run.Error -eq '' -and ($Cloud.Roles.id -join ',') -eq 'r-stranger')

$global:Cloud = New-Cloud
$run = Invoke-Case -Environment 'test'
Assert-That 'refuses when the names were edited after deploying, and keeps the state' ($run.Error -like '*terraform.tfstate describes*' -and $run.StateKept -and -not $Cloud.Log)

$global:Cloud = New-Cloud
$run = Invoke-Case -NoState
Assert-That 'refuses a group it cannot prove is ours' ($run.Error -like '*-DeploymentId ab12*' -and -not $Cloud.Log)
$run = Invoke-Case -StateDeployment 'zz99'
Assert-That 'refuses a group of another deployment' ($run.Error -like '*belongs to deployment*' -and $run.StateKept -and -not $Cloud.Log)
$run = Invoke-Case -NoState -Arguments @{ DeploymentId = 'ab12' }
Assert-That "works without state when the id is given ($($run.Error))" ($run.Error -eq '' -and -not $Cloud.Group)

$global:Cloud = New-Cloud
$run = Invoke-Case -Arguments @{ ListOnly = $true }
Assert-That 'list only removes nothing' ($run.Error -eq '' -and $run.StateKept -and -not $Cloud.Log)

if ($failures) { Write-Host "$failures failed"; exit 1 }
