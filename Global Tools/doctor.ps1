<#
.SYNOPSIS
    Outside Judge linter for Global Tools and project BRAIN.md files.
    Verifies: (1) 0 broken links in MASTER-INDEX.md, (2) 0 unregistered skills in core/ or packs/,
    (3) 0 project/stack leakage inside core/, (4) all BRAIN.md files under 120 lines.
#>
param(
    [string]$ProjectRoot = "."
)

$ErrorActionPreference = "Stop"
$GlobalRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Failures = @()

Write-Host "=== Global Tools Doctor (Outside Judge) ==="

# Check 1: Every markdown link in MASTER-INDEX.md resolves on disk
$IndexPath = Join-Path $GlobalRoot "MASTER-INDEX.md"
$IndexText = Get-Content -Raw -Encoding UTF8 $IndexPath
$LinkMatches = [regex]::Matches($IndexText, '\]\(\./([^)]+)\)')
$BrokenLinks = @()
$IndexedPaths = @{}
foreach ($m in $LinkMatches) {
    $rel = $m.Groups[1].Value
    $IndexedPaths[$rel.Replace('\', '/')] = $true
    $full = Join-Path $GlobalRoot ($rel.Replace('/', '\'))
    if (-not (Test-Path $full)) {
        $BrokenLinks += $rel
    }
}
if ($BrokenLinks.Count -gt 0) {
    $Failures += "FAIL [links]: Broken links in MASTER-INDEX.md: $($BrokenLinks -join ', ')"
} else {
    Write-Host "PASS [links]: All $($LinkMatches.Count) links in MASTER-INDEX.md resolve."
}

# Check 2: Every skill file in core/ and packs/ is registered in MASTER-INDEX.md
$Unregistered = @()
foreach ($sub in @("core", "packs")) {
    $subPath = Join-Path $GlobalRoot $sub
    if (Test-Path $subPath) {
        Get-ChildItem -Recurse -File -Filter "*.md" $subPath | ForEach-Object {
            $rel = $_.FullName.Substring($GlobalRoot.Length + 1).Replace('\', '/')
            if (-not $IndexedPaths.ContainsKey($rel)) {
                $Unregistered += $rel
            }
        }
    }
}
if ($Unregistered.Count -gt 0) {
    $Failures += "FAIL [registry]: Unregistered skill files not in MASTER-INDEX.md: $($Unregistered -join ', ')"
} else {
    Write-Host "PASS [registry]: Every file in core/ and packs/ is indexed in MASTER-INDEX.md."
}

# Check 3: Zero project/stack-specific leakage inside core/
$LeakTerms = @("Orren", "Garmin", "Render", "Supabase", "Auth0", "cryptidrunning")
$LeakPattern = "\b(" + ($LeakTerms -join "|") + ")\b"
$Leaks = @()
Get-ChildItem -Recurse -File -Filter "*.md" (Join-Path $GlobalRoot "core") | ForEach-Object {
    $text = Get-Content -Raw -Encoding UTF8 $_.FullName
    $hits = [regex]::Matches($text, $LeakPattern, [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
    if ($hits.Count -gt 0) {
        $found = ($hits | ForEach-Object { $_.Value } | Sort-Object -Unique) -join ", "
        $rel = $_.FullName.Substring($GlobalRoot.Length + 1).Replace('\', '/')
        $Leaks += "$rel ($found)"
    }
}
if ($Leaks.Count -gt 0) {
    $Failures += "FAIL [core-purity]: Project/stack terms leaked into core/: $($Leaks -join '; ')"
} else {
    Write-Host "PASS [core-purity]: Zero project/stack leakage inside core/."
}

# Check 4: Every BRAIN.md under ProjectRoot stays under 120 lines
$OverBudget = @()
$BrainCount = 0
Get-ChildItem -Recurse -File -Filter "BRAIN.md" $ProjectRoot -ErrorAction SilentlyContinue | Where-Object {
    $_.FullName -notmatch "\\(\.venv|\.git|node_modules)\\"
} | ForEach-Object {
    $BrainCount++
    $lines = (Get-Content -Encoding UTF8 $_.FullName).Count
    if ($lines -ge 120) {
        $OverBudget += "$($_.FullName) ($lines lines)"
    }
}
if ($OverBudget.Count -gt 0) {
    $Failures += "FAIL [brain-budget]: BRAIN.md exceeds 120-line limit: $($OverBudget -join '; ')"
} else {
    Write-Host "PASS [brain-budget]: Checked $BrainCount BRAIN.md file(s) - all under 120 lines."
}

if ($Failures.Count -gt 0) {
    Write-Host ""
    foreach ($f in $Failures) { Write-Error $f -ErrorAction Continue }
    exit 1
}

Write-Host "=== ALL CHECKS PASSED ==="
exit 0
