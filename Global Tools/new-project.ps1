<#
.SYNOPSIS
    Scaffolds a new project folder pre-wired to Global Tools core/ + selected opt-in packs/.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File ".\Global Tools\new-project.ps1" -Name "TrailPlanner" -Packs "web-app"
    powershell -ExecutionPolicy Bypass -File ".\Global Tools\new-project.ps1" -Name "BookDraft" -Packs "none" -TargetDir "C:\Temp\test"
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$Name,

    [string]$Packs = "none",

    [string]$TargetDir = "."
)

$ErrorActionPreference = "Stop"

$GlobalRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$TemplatesDir = Join-Path $GlobalRoot "templates"
$PacksDir = Join-Path $GlobalRoot "packs"

$SelectedPacks = @()
if ($Packs -and $Packs.Trim().ToLower() -ne "none") {
    foreach ($p in ($Packs -split ",")) {
        $clean = $p.Trim()
        if ($clean) {
            $packPath = Join-Path $PacksDir $clean
            if (-not (Test-Path $packPath)) {
                $avail = (Get-ChildItem $PacksDir -Directory -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name) -join ", "
                throw "Unknown pack '$clean'. Available packs: $avail"
            }
            $SelectedPacks += $clean
        }
    }
}

$OutRoot = Resolve-Path $TargetDir -ErrorAction SilentlyContinue
if (-not $OutRoot) {
    New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
    $OutRoot = Resolve-Path $TargetDir
}
$ProjectDir = Join-Path $OutRoot.Path $Name
$ToolboxDir = Join-Path $ProjectDir "toolbox"
New-Item -ItemType Directory -Force -Path $ToolboxDir | Out-Null

$PackDisplay = if ($SelectedPacks.Count -gt 0) { $SelectedPacks -join ", " } else { "none (core only)" }
$Today = (Get-Date).ToString("yyyy-MM-dd")

function Copy-TemplateWithSubs {
    param([string]$TemplateName, [string]$DestPath)
    $src = Join-Path $TemplatesDir $TemplateName
    $content = Get-Content -Raw -Encoding UTF8 $src
    $content = $content.Replace("[PROJECT_NAME]", $Name)
    $content = $content.Replace("[Project Name]", $Name)
    $content = $content.Replace("[PROJECT]", $Name)
    $content = $content.Replace("[ACTIVE_PACKS]", $PackDisplay)
    $content = $content.Replace("YYYY-MM-DD", $Today)
    Set-Content -Path $DestPath -Value $content -Encoding UTF8 -NoNewline
}

Copy-TemplateWithSubs "BRAIN-template.md" (Join-Path $ProjectDir "BRAIN.md")
Copy-TemplateWithSubs "PLAYBOOK-template.md" (Join-Path $ProjectDir "PLAYBOOK.md")
Copy-TemplateWithSubs "PROOF-template.md" (Join-Path $ProjectDir "PROOF.md")
Copy-TemplateWithSubs "SUGGESTIONS-template.md" (Join-Path $ProjectDir "SUGGESTIONS.md")
Copy-TemplateWithSubs "TOOLBOX-INDEX-template.md" (Join-Path $ToolboxDir "INDEX.md")

$AgentsDest = Join-Path $OutRoot.Path "AGENTS.md"
if (-not (Test-Path $AgentsDest)) {
    Copy-TemplateWithSubs "AGENTS-template.md" $AgentsDest
}

Write-Host "Scaffolded project '$Name' at $ProjectDir"
Write-Host "Active Packs: $PackDisplay"
Write-Host "Next step: Run Phase 0 (core/0-strategy/ambition-rewriter.md) or Phase 1 (core/1-loop/playbook-interview.md)."
