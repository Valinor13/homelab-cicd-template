<#
.SYNOPSIS
    Creates a new standalone app repository from porcupinecactus/homelab-cicd-template,
    bootstraps its dev/test/prod GitHub Environments, clones it locally, and stamps
    the app name and owner into architecture collateral and starter config.
.EXAMPLE
    .\scripts\new-app.ps1 -AppName "media-tracker"
.EXAMPLE
    .\scripts\new-app.ps1 -AppName "budget-api" -Visibility public
#>

param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern("^[a-z0-9][a-z0-9-]*$")]
    [string]$AppName,

    [ValidateSet("private", "public")]
    [string]$Visibility = "private",

    [string]$TemplateRepo = "porcupinecactus/homelab-cicd-template",
    [string]$WorkspaceParent = (Join-Path $HOME ".gemini\antigravity\scratch"),
    [bool]$RequireProdApproval = $true
)

$ErrorActionPreference = "Stop"

$owner = (gh api user --jq ".login").Trim()
$displayName = (gh api user --jq '.name // .login').Trim()
$fullRepo = "$owner/$AppName"

if (-not (Test-Path $WorkspaceParent)) {
    New-Item -ItemType Directory -Force -Path $WorkspaceParent | Out-Null
}

$targetDir = Join-Path $WorkspaceParent $AppName

if (Test-Path $targetDir) {
    throw "Target folder already exists: $targetDir"
}

Write-Host "=== 1/4: Creating GitHub repo $fullRepo from $TemplateRepo ===" -ForegroundColor Cyan
gh repo create $fullRepo --template $TemplateRepo "--$Visibility"
if ($LASTEXITCODE -ne 0) { throw "Failed to create repository $fullRepo" }

Write-Host "`n=== 2/4: Waiting briefly for template files, then cloning to $targetDir ===" -ForegroundColor Cyan
Start-Sleep -Seconds 3
git clone "https://github.com/$fullRepo.git" $targetDir
if ($LASTEXITCODE -ne 0) { throw "Failed to clone $fullRepo" }

Write-Host "`n=== 3/4: Bootstrapping dev, test, and prod GitHub Environments ===" -ForegroundColor Cyan
$envScript = Join-Path $targetDir "scripts\setup-environments.ps1"
if (Test-Path $envScript) {
    & $envScript -Repo $fullRepo -RequireProdApproval:$RequireProdApproval
}

Write-Host "`n=== 4/4: Stamping app name and owner into architecture collateral and .env.example ===" -ForegroundColor Cyan
$statusPath = Join-Path $targetDir "docs\architecture\STATUS.md"
if (Test-Path $statusPath) {
    $statusContent = (Get-Content $statusPath -Raw)
    $statusContent = $statusContent.Replace("<Replace with App Name>", $AppName)
    $statusContent = $statusContent.Replace("<Replace with Sponsor / PM Name>", $displayName)
    $statusContent | Set-Content $statusPath -NoNewline
}

$prelimPath = Join-Path $targetDir "docs\architecture\00-principles.md"
if (Test-Path $prelimPath) {
    (Get-Content $prelimPath -Raw).Replace("<owner>/<repo>", $fullRepo) | Set-Content $prelimPath -NoNewline
}

$envExamplePath = Join-Path $targetDir ".env.example"
if (Test-Path $envExamplePath) {
    (Get-Content $envExamplePath -Raw).Replace("homelab-sample-app", $AppName) | Set-Content $envExamplePath -NoNewline
}

Write-Host "`nReady! Next steps:" -ForegroundColor Green
Write-Host "  1. Open $targetDir as your active workspace in Antigravity IDE."
Write-Host "  2. Tell Antigravity: 'Let's start the architecture principles and design brief for $AppName.'"
Write-Host "  3. Test locally anytime with: .\scripts\test-local.ps1 -KeepRunning (Windows) or ./scripts/test-local.sh --keep-running (macOS/Linux)"
