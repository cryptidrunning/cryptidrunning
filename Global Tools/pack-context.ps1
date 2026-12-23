<#
.SYNOPSIS
    Bundles a lean, secret-scrubbed Relay Packet (<2,500 tokens target) for pasting into
    free web chats (claude.ai, gemini.google.com) or a fresh IDE session.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File ".\Global Tools\pack-context.ps1" -Project "Orren"
    powershell -ExecutionPolicy Bypass -File ".\Global Tools\pack-context.ps1" -Project "Orren" -Files "src/app.py" -NoClipboard
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$Project,

    [string]$Files = "",

    [switch]$NoClipboard
)

$ErrorActionPreference = "Stop"

function Scrub-Secrets {
    param([string]$Text)
    # Redact common secret patterns defensively so keys never leave the machine
    $out = $Text
    $out = [regex]::Replace($out, '(?i)(api[_-]?key|secret|token|password|database_url)\s*[:=]\s*[^\s"''`]+', '$1=[REDACTED]')
    $out = [regex]::Replace($out, '\b(GCDC_[A-Za-z0-9_\-]+|AIza[A-Za-z0-9_\-]{20,}|rnd_[A-Za-z0-9_\-]{10,}|sbp_[A-Za-z0-9_\-]{10,}|eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,})\b', '[REDACTED_TOKEN]')
    return $out
}

$Sections = New-Object System.Collections.Generic.List[string]
$Sections.Add("=== RELAY CONTEXT PACKET ($Project) ===")
$Sections.Add("Instructions: Use this compact context to plan, critique, or draft a 10-line Approved Plan. Keep replies concise and actionable.")

foreach ($doc in @("BRAIN.md", "SUGGESTIONS.md", "PROOF.md")) {
    $path = Join-Path $Project $doc
    if (Test-Path $path) {
        $raw = Get-Content -Raw -Encoding UTF8 $path
        $Sections.Add("`n--- $Project/$doc ---")
        $Sections.Add((Scrub-Secrets $raw).Trim())
    }
}

# Compact git status/diff summary if git is available
$gitExe = Get-Command git -ErrorAction SilentlyContinue
if (-not $gitExe -and (Test-Path "C:\Program Files\Git\cmd\git.exe")) {
    $gitExe = "C:\Program Files\Git\cmd\git.exe"
}
if ($gitExe) {
    $status = & $gitExe status --short 2>$null
    $recent = & $gitExe log -n 3 --oneline 2>$null
    $Sections.Add("`n--- GIT SNAPSHOT ---")
    if ($recent) { $Sections.Add("Recent commits:`n" + ($recent -join "`n")) }
    if ($status) { $Sections.Add("Modified files:`n" + ($status -join "`n")) }
}

# Optional explicitly requested files (refuse .env or secret files)
if ($Files) {
    foreach ($f in ($Files -split ",")) {
        $clean = $f.Trim()
        if (-not $clean) { continue }
        if ($clean -match '(?i)(^|[\\/])\.env($|\.)' -or $clean -match '(?i)(secret|credential|token.*\.json|\.pem|\.key)$') {
            Write-Warning "Skipped sensitive file: $clean"
            continue
        }
        if (Test-Path $clean) {
            $lines = Get-Content -Encoding UTF8 $clean
            $capped = if ($lines.Count -gt 120) { ($lines[0..119] -join "`n") + "`n... [truncated to 120 lines]" } else { $lines -join "`n" }
            $Sections.Add("`n--- FILE: $clean ---")
            $Sections.Add((Scrub-Secrets $capped))
        } else {
            Write-Warning "File not found: $clean"
        }
    }
}

$Packet = ($Sections -join "`n").Trim()
$CharCount = $Packet.Length
$EstTokens = [math]::Ceiling($CharCount / 4.0)

if (-not $NoClipboard) {
    Set-Clipboard -Value $Packet
    Write-Host "Relay Packet copied to clipboard! ($CharCount chars, ~$EstTokens est. tokens)"
} else {
    Write-Host "Relay Packet generated ($CharCount chars, ~$EstTokens est. tokens)"
}

if ($EstTokens -gt 2500) {
    Write-Warning "Packet exceeds 2,500 est. tokens. Trim BRAIN.md/SUGGESTIONS.md or pass fewer -Files."
}
