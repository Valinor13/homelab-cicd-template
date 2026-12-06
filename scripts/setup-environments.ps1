<#
.SYNOPSIS
    Bootstraps dev, test, and prod GitHub Environments on an app repository.
.EXAMPLE
    .\scripts\setup-environments.ps1 -Repo "porcupinecactus/my-new-app"
#>

param(
    [Parameter(Mandatory = $true)]
    [string]$Repo,

    [bool]$RequireProdApproval = $true
)

$ErrorActionPreference = "Stop"

$environments = @("dev", "test", "prod")

$userId = $null
if ($RequireProdApproval) {
    $userId = [int](gh api user --jq ".id")
}

foreach ($envName in $environments) {
    Write-Host "Creating/updating GitHub Environment '$envName' on $Repo..." -ForegroundColor Cyan

    if ($envName -eq "prod" -and $RequireProdApproval -and $userId) {
        $payload = @{
            reviewers = @(
                @{
                    type = "User"
                    id   = $userId
                }
            )
        } | ConvertTo-Json -Depth 4

        try {
            $payload | gh api --method PUT "repos/$Repo/environments/$envName" --input - | Out-Null
            Write-Host "  -> '$envName' ready (with required reviewer)." -ForegroundColor Green
        }
        catch {
            Write-Warning "Could not attach reviewer to '$envName' (GitHub Free only supports reviewers on public repos). Creating environment without reviewer..."
            gh api --method PUT "repos/$Repo/environments/$envName" | Out-Null
        }
    }
    else {
        gh api --method PUT "repos/$Repo/environments/$envName" | Out-Null
        Write-Host "  -> '$envName' ready." -ForegroundColor Green
    }
}

Write-Host "`nNext: configure per-environment secrets/variables (DEPLOY_HOST, DEPLOY_USER, DEPLOY_PATH, SSH_PRIVATE_KEY) via:" -ForegroundColor Yellow
Write-Host "  gh secret set SSH_PRIVATE_KEY --repo $Repo --env dev < path\to\id_ed25519"
Write-Host "  gh variable set DEPLOY_HOST --repo $Repo --env dev --body 192.168.1.50"
Write-Host "  gh variable set DEPLOY_USER --repo $Repo --env dev --body deploy"
Write-Host "  gh variable set DEPLOY_PATH --repo $Repo --env dev --body /opt/homelab/dev/my-app"
