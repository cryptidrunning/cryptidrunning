<#
.SYNOPSIS
    Installs Global Tools outside this project into C:\Users\<User>\Documents\Global Tools
    and registers the global Antigravity skill in ~/.gemini/config/skills/global-tools/SKILL.md.
#>
$ErrorActionPreference = "Stop"

$SourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$TargetDir = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Global Tools"
$SkillDir  = Join-Path $env:USERPROFILE ".gemini\config\skills\global-tools"

Write-Host "1. Copying Global Tools to: $TargetDir"
New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
Copy-Item -Path (Join-Path $SourceDir "*") -Destination $TargetDir -Recurse -Force

Write-Host "2. Registering global Antigravity skill at: $SkillDir\SKILL.md"
New-Item -ItemType Directory -Force -Path $SkillDir | Out-Null
$SkillSrc = Join-Path $TargetDir "templates\SKILL-global-bootstrap.md"
$SkillDst = Join-Path $SkillDir "SKILL.md"
(Get-Content -Raw -Path $SkillSrc).Replace("C:\Users\Chris\Documents\Global Tools", $TargetDir) |
    Set-Content -Path $SkillDst -Encoding UTF8

Write-Host "`n[DONE] Global Tools installed!"
Write-Host "  - Standalone library: $TargetDir"
Write-Host "  - Master Index:       $TargetDir\MASTER-INDEX.md"
Write-Host "  - Global Skill:       $SkillDst"
Write-Host "`nIn any new Antigravity chat, say: 'Use global-tools to bootstrap [ProjectName].'"
