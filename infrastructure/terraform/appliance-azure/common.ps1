# Shared by deploy.ps1 and cleanup.ps1. Every Azure call names the subscription from terraform.tfvars; the Azure CLI's
# current subscription is never used and never changed.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$script:Here = $PSScriptRoot
$script:GuidPattern = '[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}'

function Get-Setting([string]$Name, [string]$Default) {
    $file = Join-Path $script:Here 'terraform.tfvars'
    if (-not (Test-Path $file)) { throw "terraform.tfvars is missing. Copy terraform.tfvars.example to terraform.tfvars and fill it in." }
    $match = [regex]::Match((Get-Content $file -Raw), "(?m)^\s*$Name\s*=\s*""([^""]*)""")
    if ($match.Success) { return $match.Groups[1].Value }
    if ($PSBoundParameters.ContainsKey('Default')) { return $Default }
    throw "terraform.tfvars has no value for $Name."
}

function Get-Target {
    $environment = Get-Setting 'environment' 'demo'
    $short = Get-Setting 'location_short' 'cus'
    $target = [pscustomobject]@{
        Subscription  = Get-Setting 'subscription_id'
        Tenant        = Get-Setting 'tenant_id'
        ResourceGroup = "rg-ne-appliance-$environment-$short-01"
        Registration  = "app-ne-appliance-$environment-$short-01"
    }
    $target | Add-Member GroupId "/subscriptions/$($target.Subscription)/resourceGroups/$($target.ResourceGroup)"
    if ($target.Subscription -notmatch "^$script:GuidPattern$" -or $target.Tenant -notmatch "^$script:GuidPattern$") {
        throw 'subscription_id and tenant_id in terraform.tfvars must be GUIDs.'
    }
    return $target
}

# Runs az and returns its JSON as objects. A failure stops the script unless -AllowFailure is given (then: $null).
function Invoke-Az([string[]]$Arguments, [switch]$AllowFailure) {
    $errorFile = New-TemporaryFile
    try {
        $output = & az @Arguments --only-show-errors --output json 2>$errorFile
        if ($LASTEXITCODE -ne 0) {
            if ($AllowFailure) { return $null }
            throw "az $($Arguments[0..2] -join ' ') failed: $(Get-Content $errorFile -Raw)"
        }
        if ($output) { return ($output | Out-String | ConvertFrom-Json) }
    }
    finally { Remove-Item $errorFile -Force }
}

function Assert-Target($Target) {
    $account = Invoke-Az @('account', 'show', '--subscription', $Target.Subscription) -AllowFailure
    if (-not $account) { throw "This Azure session cannot see subscription $($Target.Subscription). Run: az login --tenant $($Target.Tenant)" }
    if ($account.tenantId -ne $Target.Tenant) { throw "Subscription $($Target.Subscription) belongs to another tenant than tenant_id in terraform.tfvars." }
    Write-Host "Subscription : $($account.name) ($($account.id))"
    Write-Host "Resource group: $($Target.ResourceGroup)"
}

# The group must carry the tags this deployment sets. $null when the group does not exist.
function Get-OwnedGroup($Target) {
    $exists = Invoke-Az @('group', 'exists', '--name', $Target.ResourceGroup, '--subscription', $Target.Subscription)
    if (-not $exists) { return $null }
    $group = Invoke-Az @('group', 'show', '--name', $Target.ResourceGroup, '--subscription', $Target.Subscription)
    $tags = $group.PSObject.Properties['tags']?.Value
    $application = $tags ? $tags.PSObject.Properties['application']?.Value : $null
    $manager = $tags ? $tags.PSObject.Properties['managedBy']?.Value : $null
    if ($application -ne 'networkeyes' -or $manager -ne 'terraform') {
        throw "$($Target.ResourceGroup) exists but does not carry this deployment's tags. It was made by something else: nothing was changed."
    }
    return $group
}

# What terraform.tfstate says exists. $null when there is no state or it is empty.
function Get-StateFact {
    $file = Join-Path $script:Here 'terraform.tfstate'
    if (-not (Test-Path $file)) { return $null }
    $items = foreach ($resource in (Get-Content $file -Raw | ConvertFrom-Json -Depth 100).resources) {
        if ($resource.mode -ne 'managed') { continue }
        foreach ($instance in $resource.instances) {
            [pscustomobject]@{ Address = "$($resource.type).$($resource.name)"; Value = $instance.attributes }
        }
    }
    if (-not $items) { return $null }
    $pick = { param($address, $attribute) @($items | Where-Object Address -EQ $address | ForEach-Object { $_.Value.$attribute }) }
    return [pscustomobject]@{
        GroupId      = & $pick 'azurerm_resource_group.this' 'id' | Select-Object -First 1
        Deployment   = & $pick 'random_string.unique' 'result' | Select-Object -First 1
        PrincipalId  = & $pick 'azurerm_user_assigned_identity.this' 'principal_id' | Select-Object -First 1
        ReaderScopes = & $pick 'azurerm_role_assignment.reader' 'scope'
        AppId        = & $pick 'azuread_application.web' 'client_id' | Select-Object -First 1
    }
}

# Editing the names in terraform.tfvars after a deployment would leave the old one running, unseen and billed.
function Assert-StateMatch($Target, $Fact) {
    if ($Fact -and $Fact.GroupId -and $Fact.GroupId -ne $Target.GroupId) {
        throw "terraform.tfstate describes $($Fact.GroupId), but terraform.tfvars now names $($Target.GroupId). " +
        'Put the old values back in terraform.tfvars and run cleanup.ps1 before you change them. Nothing was changed.'
    }
}

function Invoke-Terraform([string[]]$Arguments) {
    & terraform "-chdir=$script:Here" @Arguments
    if ($LASTEXITCODE -ne 0) { throw "terraform $($Arguments[0]) failed (exit code $LASTEXITCODE)." }
}

# Microsoft Graph for the target tenant. `az ad` would use the tenant of the CLI's current subscription instead.
function Invoke-Graph($Target, [string]$Method, [string]$Path) {
    if (-not (Get-Variable -Name GraphToken -Scope Script -ErrorAction Ignore)) {
        $token = Invoke-Az @('account', 'get-access-token', '--tenant', $Target.Tenant, '--resource-type', 'ms-graph')
        $script:GraphToken = ConvertTo-SecureString $token.accessToken -AsPlainText -Force
    }
    try { Invoke-RestMethod -Method $Method -Uri "https://graph.microsoft.com/v1.0/$Path" -Authentication Bearer -Token $script:GraphToken }
    catch {
        # Already gone is what a deletion wants.
        if ($Method -ne 'DELETE' -or $_.Exception.PSObject.Properties['StatusCode']?.Value -ne 404) { throw }
    }
}

function Confirm-Name([string]$Name, [string]$Question) {
    Write-Host ''
    if ((Read-Host "$Question Type $Name to continue") -cne $Name) { throw 'Not confirmed. Nothing was changed.' }
}
