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

Write-Host "3. Registering global hooks (session-guard, secret-guard, proof-guard) at: $env:USERPROFILE\.gemini\config\hooks.json"
$HooksDst = Join-Path $env:USERPROFILE ".gemini\config\hooks.json"
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $HooksDst) | Out-Null
$GuardScript = Join-Path $TargetDir "hooks\session-guard.py"
$SecretGuardScript = Join-Path $TargetDir "hooks\secret-guard.py"
$ProofGuardScript = Join-Path $TargetDir "hooks\proof-guard.py"
$GuardSpec = [ordered]@{
    PreInvocation = @(
        [ordered]@{
            type    = "command"
            command = "python `"$GuardScript`""
            timeout = 5
        }
    )
}
$SecretGuardSpec = [ordered]@{
    PreToolUse = @(
        [ordered]@{
            matcher = "edit_file|write_file|run_command"
            hooks   = @(
                [ordered]@{
                    type    = "command"
                    command = "python `"$SecretGuardScript`""
                    timeout = 5
                }
            )
        }
    )
}
$ProofGuardSpec = [ordered]@{
    PreToolUse = @(
        [ordered]@{
            matcher = "run_command"
            hooks   = @(
                [ordered]@{
                    type    = "command"
                    command = "python `"$ProofGuardScript`""
                    timeout = 5
                }
            )
        }
    )
}
if (Test-Path $HooksDst) {
    $rawHooks = Get-Content -Raw -Encoding UTF8 $HooksDst
    if ([string]::IsNullOrWhiteSpace($rawHooks)) {
        $hooksObj = [ordered]@{
            "session-guard" = $GuardSpec
            "secret-guard"  = $SecretGuardSpec
            "proof-guard"   = $ProofGuardSpec
        }
    } else {
        $hooksObj = $rawHooks | ConvertFrom-Json
        if ($null -eq $hooksObj -or ($hooksObj -isnot [PSCustomObject])) {
            throw "Existing hooks.json at $HooksDst is not a JSON object; aborting merge."
        }
        $hooksObj | Add-Member -NotePropertyName "session-guard" -NotePropertyValue $GuardSpec -Force
        $hooksObj | Add-Member -NotePropertyName "secret-guard" -NotePropertyValue $SecretGuardSpec -Force
        $hooksObj | Add-Member -NotePropertyName "proof-guard" -NotePropertyValue $ProofGuardSpec -Force
    }
} else {
    $hooksObj = [ordered]@{
        "session-guard" = $GuardSpec
        "secret-guard"  = $SecretGuardSpec
        "proof-guard"   = $ProofGuardSpec
    }
}
$hooksJson = $hooksObj | ConvertTo-Json -Depth 10
[System.IO.File]::WriteAllText($HooksDst, $hooksJson, [System.Text.UTF8Encoding]::new($false))

Write-Host "`n[DONE] Global Tools installed!"
Write-Host "  - Standalone library: $TargetDir"
Write-Host "  - Master Index:       $TargetDir\MASTER-INDEX.md"
Write-Host "  - Global Skill:       $SkillDst"
Write-Host "  - Global Hooks:       $HooksDst (session-guard, secret-guard, proof-guard)"
Write-Host "`nIn any new Antigravity chat, say: 'Use global-tools to bootstrap [ProjectName].'"
