#Requires -Version 7.4
<#
.SYNOPSIS
Deploys a released version of NetworkEyes to Azure, or shows what it would create.
.EXAMPLE
./deploy.ps1 -Version 0.10.0 -PlanOnly
Lists every resource and creates nothing.
.EXAMPLE
./deploy.ps1 -Version 0.10.0
Shows the list, asks you to type the resource group's name, then creates it.
#>
param(
    [Parameter(Mandatory)][ValidatePattern('^\d+\.\d+\.\d+$')][string]$Version,
    [switch]$PlanOnly,
    # Goes on although the plan deletes or replaces something that exists, for example the database.
    [switch]$AllowDelete,
    # Goes on without cosign, so without proof that the images were built by this project's workflow.
    [switch]$SkipSignatureCheck,
    # Skips the question. For a run that somebody has already approved.
    [switch]$Approved
)
. (Join-Path $PSScriptRoot 'common.ps1')

if ([version]$Version -lt [version]'0.9.2') {
    throw "Version $Version needs a client secret for Microsoft sign-in, and this deployment creates none. Use 0.9.2 or later."
}

$target = Get-Target
Assert-Target $target

$needed = 'Microsoft.App', 'Microsoft.CognitiveServices', 'Microsoft.Consumption', 'Microsoft.DBforPostgreSQL', 'Microsoft.KeyVault',
    'Microsoft.ManagedIdentity', 'Microsoft.OperationalInsights', 'Microsoft.Storage'
$registered = (Invoke-Az @('provider', 'list', '--subscription', $target.Subscription) | Where-Object registrationState -EQ 'Registered').namespace
$missing = $needed | Where-Object { $_ -notin $registered }
if ($missing) {
    throw "These Azure services are not switched on in the subscription yet. Run:`n" +
        (($missing | ForEach-Object { "az provider register --namespace $_ --subscription $($target.Subscription) --wait" }) -join "`n")
}

$fact = Get-StateFact
Assert-StateMatch $target $fact
if ((Get-OwnedGroup $target) -and -not $fact) {
    throw "$($target.ResourceGroup) already exists, but its terraform.tfstate is not in this folder. Deploy from the folder that has it, or run cleanup.ps1 first."
}

# The release's images by fingerprint, so a tag that moves later cannot change what runs.
$repository = 'hybridcloudworks/img-ne-appliance-app'
$token = (Invoke-RestMethod "https://auth.docker.io/token?service=registry.docker.io&scope=repository:${repository}:pull").token
$digests = [ordered]@{}
foreach ($component in 'web', 'api', 'migrator') {
    $response = Invoke-WebRequest -Method Head -Uri "https://registry-1.docker.io/v2/$repository/manifests/$component-$Version" -Headers @{
        Authorization = "Bearer $token"
        Accept        = 'application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.manifest.v1+json'
    }
    $digests[$component] = [string]($response.Headers['Docker-Content-Digest'] | Select-Object -First 1)
}
if (Get-Command cosign -ErrorAction Ignore) {
    foreach ($digest in $digests.Values) {
        & cosign verify "docker.io/$repository@$digest" --certificate-oidc-issuer 'https://token.actions.githubusercontent.com' `
            --certificate-identity 'https://github.com/saulpatinojr/HCW-NetworkEyes_App/.github/workflows/200-build-images.yml@refs/heads/main' *> $null
        if ($LASTEXITCODE -ne 0) { throw "The signature of $digest did not verify. Nothing was deployed." }
    }
    Write-Host 'Image signatures: verified'
}
elseif ($PlanOnly -or $SkipSignatureCheck) { Write-Warning 'cosign is not installed, so the image signatures were NOT checked.' }
else {
    throw 'cosign is not installed, so the image signatures cannot be checked. Install it (winget install sigstore.cosign) and open a ' +
    'new window, or add -SkipSignatureCheck to go on without the check.'
}

# Generated once and kept beside the state (git ignores both). The password is never shown or put on a command line.
$generated = Join-Path $PSScriptRoot 'generated.auto.tfvars.json'
$passwordFile = Join-Path $PSScriptRoot 'local-admin-password.txt'
if (Test-Path $generated) { $hash = (Get-Content $generated -Raw | ConvertFrom-Json).local_admin_password_hash }
else {
    $password = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(20)).ToLowerInvariant()
    $salt = [Security.Cryptography.RandomNumberGenerator]::GetBytes(16)
    $key = [Security.Cryptography.Rfc2898DeriveBytes]::Pbkdf2($password, $salt, 210000, [Security.Cryptography.HashAlgorithmName]::SHA256, 32)
    $hash = 'pbkdf2$sha256$210000$' + [Convert]::ToBase64String($salt) + '$' + [Convert]::ToBase64String($key)
    Set-Content $passwordFile $password -NoNewline
}
@{
    image_digests             = $digests
    local_admin_password_hash = $hash
    budget_start_date         = [DateTime]::UtcNow.ToString('yyyy-MM-01T00:00:00Z')
} | ConvertTo-Json | Set-Content $generated

$plan = Join-Path $PSScriptRoot 'appliance.tfplan'
try {
    Invoke-Terraform @('init', '-input=false', '-no-color') | Out-Null
    Invoke-Terraform @('plan', '-input=false', '-no-color', "-out=$plan") | Out-Null
    $changes = ((Invoke-Terraform @('show', '-json', $plan)) | ConvertFrom-Json -Depth 100).resource_changes |
        Where-Object { $_.mode -eq 'managed' -and ($_.change.actions -join ',') -ne 'no-op' }
    $changes | ForEach-Object {
        $after = $_.change.PSObject.Properties['after']?.Value
        $name = $after ? ($after.PSObject.Properties['name']?.Value ?? $after.PSObject.Properties['display_name']?.Value) : $null
        [pscustomobject]@{ Action = $_.change.actions -join '+'; Resource = $_.address; Name = $name ?? '(decided when created)' }
    } | Format-Table -AutoSize | Out-String -Width 200 | Write-Host
    Write-Host "$(@($changes).Count) changes."
    $deleted = @($changes | Where-Object { $_.change.actions -contains 'delete' })
    if ($deleted) { Write-Warning "This plan deletes or replaces: $($deleted.address -join ', ')" }
    if ($PlanOnly) { Write-Host 'Plan only: nothing was created.'; return }

    if ($deleted -and -not $AllowDelete) { throw 'Stopped because of those deletions. Add -AllowDelete if you mean them. Nothing was changed.' }
    if (-not $Approved) { Confirm-Name $target.ResourceGroup 'This creates resources that cost money.' }
    Invoke-Terraform @('apply', '-input=false', '-no-color', $plan)
}
finally { Remove-Item $plan -Force -ErrorAction Ignore }

$outputs = (Invoke-Terraform @('output', '-json')) | ConvertFrom-Json
$job = $outputs.migrator_job_name.value
Write-Host 'Preparing the database...'
$run = Invoke-Az @('containerapp', 'job', 'start', '--name', $job, '--resource-group', $target.ResourceGroup, '--subscription', $target.Subscription)
$deadline = (Get-Date).AddMinutes(12)
do {
    Start-Sleep -Seconds 10
    $status = (Invoke-Az @('containerapp', 'job', 'execution', 'show', '--name', $job, '--resource-group', $target.ResourceGroup,
            '--subscription', $target.Subscription, '--job-execution-name', $run.name)).properties.status
} while ($status -in 'Running', 'Processing', 'Unknown' -and (Get-Date) -lt $deadline)
if ($status -ne 'Succeeded') { throw "The database job ended as '$status'. Its log is in the portal: $job, Execution history." }

$url = $outputs.web_url.value
$healthy = $false
while (-not $healthy -and (Get-Date) -lt $deadline) {
    try { $healthy = (Invoke-RestMethod "$url/api/health" -TimeoutSec 10).status -eq 'healthy' } catch { Start-Sleep -Seconds 10 }
}
if (-not $healthy) { throw "$url does not answer as healthy yet. Look at the web app's log stream in the portal." }
Write-Host "`nReady: $url"
Write-Host "Local administrator: $url/local-admin (password in $passwordFile)"
