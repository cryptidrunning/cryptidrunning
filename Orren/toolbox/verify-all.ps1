<#
.SYNOPSIS
    Orren Inner-Loop Verification Gate:
    1. Python syntax + custom GarminPersonalAPIClient AST lint + inline JS syntax (node --check) + secret scan
    2. Full pytest suite (tests + Global Tools\tests)
    3. Headless Edge mobile (390x844) & desktop (1280x800) UI smoke screenshots on / and /planner
    4. Global Tools doctor.ps1 check
    5. Writes .proof-receipt.json at repo root on clean PASS (required by proof-guard.py before git push)
#>
param(
    [int]$SmokePort = 18081,
    [switch]$SkipSmoke
)

$ErrorActionPreference = "Continue"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$PyExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$AstLint = Join-Path $PSScriptRoot "ast_lint.py"
$ProofGuard = Join-Path $RepoRoot "Global Tools\hooks\proof-guard.py"
$ReceiptPath = Join-Path $RepoRoot ".proof-receipt.json"
$SmokeDir = Join-Path $PSScriptRoot ".smoke"
$DoctorScript = Join-Path $RepoRoot "Global Tools\doctor.ps1"

$failures = 0
$checks = [ordered]@{}
$artifacts = @()

Push-Location $RepoRoot
try {
    Write-Host "=== 1. LINT, AST & SECRET HYGIENE ==="
    & $PyExe $AstLint --check
    if ($LASTEXITCODE -eq 0) {
        $checks["lint_ast_js_secrets"] = "PASS"
    } else {
        Write-Host "[FAIL] ast_lint.py exited with code $LASTEXITCODE"
        $checks["lint_ast_js_secrets"] = "FAIL"
        $failures++
    }

    Write-Host "`n=== 2. PYTEST SUITE (tests + Global Tools\tests) ==="
    $pytestOut = & $PyExe -m pytest -q tests "Global Tools\tests" 2>&1 | Out-String
    $pytestCode = $LASTEXITCODE
    Write-Host $pytestOut.Trim()
    if ($pytestCode -eq 0) {
        $summaryLine = ($pytestOut -split "`r?`n" | Where-Object { $_ -match "\d+\s+passed" } | Select-Object -Last 1)
        if (-not $summaryLine) { $summaryLine = "PASS" }
        $checks["pytest"] = "PASS ($($summaryLine.Trim()))"
    } else {
        Write-Host "[FAIL] pytest exited with code $pytestCode"
        $checks["pytest"] = "FAIL (exit $pytestCode)"
        $failures++
    }

    Write-Host "`n=== 3. GLOBAL TOOLS DOCTOR ==="
    $docOut = & powershell -ExecutionPolicy Bypass -File $DoctorScript -ProjectRoot $RepoRoot 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[PASS] doctor.ps1 passed"
        $checks["doctor"] = "PASS"
    } else {
        Write-Host "[FAIL] doctor.ps1 failed:`n$docOut"
        $checks["doctor"] = "FAIL"
        $failures++
    }

    if (-not $SkipSmoke) {
        Write-Host "`n=== 4. HEADLESS MOBILE/DESKTOP UI SMOKE ==="
        New-Item -ItemType Directory -Force -Path $SmokeDir | Out-Null
        $tmpDb = Join-Path $env:TEMP ("orren-smoke-" + [guid]::NewGuid().ToString("N") + ".db")
        try {
            & $PyExe $AstLint --run-smoke $SmokePort $tmpDb $SmokeDir
            if ($LASTEXITCODE -ne 0) {
                throw "ast_lint.py --run-smoke exited with code $LASTEXITCODE"
            }
            $expectedShots = @("desktop-home.png", "mobile-home.png", "desktop-planner.png", "mobile-planner.png")
            foreach ($name in $expectedShots) {
                $outPng = Join-Path $SmokeDir $name
                if (-not (Test-Path $outPng) -or (Get-Item $outPng).Length -lt 5000) {
                    throw "Screenshot missing or empty for $name"
                }
                $artifacts += "Orren/toolbox/.smoke/$name"
            }
            $checks["smoke_ui"] = "PASS (4 CDP viewports, 0 overflow)"
        } catch {
            Write-Host "[FAIL] Smoke check failed: $_"
            $checks["smoke_ui"] = "FAIL"
            $failures++
        } finally {
            Remove-Item $tmpDb -Force -ErrorAction SilentlyContinue
        }
    } else {
        $checks["smoke_ui"] = "SKIPPED"
    }

    Write-Host "`n=== 5. PROOF RECEIPT ==="
    if ($failures -eq 0) {
        $gitHead = (& git rev-parse HEAD 2>$null | Out-String).Trim()
        $contentHash = (& $PyExe $ProofGuard --compute-hash $RepoRoot | Out-String).Trim()
        $nowUtc = [DateTimeOffset]::UtcNow
        $receipt = [ordered]@{
            schema_version = 1
            status         = "PASS"
            timestamp      = $nowUtc.ToString("yyyy-MM-ddTHH:mm:ssZ")
            epoch          = $nowUtc.ToUnixTimeSeconds()
            git_head       = $gitHead
            content_hash   = $contentHash
            checks         = $checks
            artifacts      = $artifacts
        }
        $json = $receipt | ConvertTo-Json -Depth 6
        [System.IO.File]::WriteAllText($ReceiptPath, $json, [System.Text.UTF8Encoding]::new($false))
        Write-Host "[PASS] Wrote .proof-receipt.json (head=$($gitHead.Substring(0, [Math]::Min(7, $gitHead.Length))), hash=$($contentHash.Substring(0, 12)))"
    } else {
        if (Test-Path $ReceiptPath) {
            Remove-Item $ReceiptPath -Force -ErrorAction SilentlyContinue
        }
        Write-Host "[FAIL] $failures check(s) failed; .proof-receipt.json not granted."
    }
} finally {
    Pop-Location
}

exit $failures
