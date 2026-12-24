<#
.SYNOPSIS
    Orren Inner-Loop Verification Gate (Quiet by Default):
    1. Python AST + GarminPersonalAPIClient JWT lint + inline JS syntax (node --check) + secret scan
    2. Quiet pytest suite (tests/)
    3. Outside-Judge AI eval suite (eval_orren.py) + optional global Global Tools doctor.ps1
    4. Headless Edge mobile (390x844) & desktop (1280x800) UI smoke screenshots on / and /planner
    5. Writes .proof-receipt.json (schema v2, code_hash matching proof-guard.py) on clean PASS
#>
param(
    [int]$SmokePort = 18081,
    [switch]$SkipSmoke
)

$ErrorActionPreference = "Continue"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$PyExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$AstLint = Join-Path $PSScriptRoot "ast_lint.py"
$EvalScript = Join-Path $PSScriptRoot "eval_orren.py"
$ReceiptPath = Join-Path $RepoRoot ".proof-receipt.json"
$SmokeDir = Join-Path $PSScriptRoot ".smoke"
$GlobalDoctor = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Global Tools\scripts\doctor.ps1"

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

    Write-Host "`n=== 2. PYTEST SUITE (tests/) ==="
    $pytestOut = & $PyExe -m pytest -q -W ignore::DeprecationWarning --tb=short tests 2>&1 | Out-String
    $pytestCode = $LASTEXITCODE
    $summaryLine = ($pytestOut -split "`r?`n" | Where-Object { $_ -match "\d+\s+(passed|failed)" } | Select-Object -Last 1)
    if ($pytestCode -eq 0) {
        if (-not $summaryLine) { $summaryLine = "PASS" }
        Write-Host "[PASS] $($summaryLine.Trim())"
        $checks["pytest"] = "PASS ($($summaryLine.Trim()))"
    } else {
        Write-Host $pytestOut.Trim()
        Write-Host "[FAIL] pytest exited with code $pytestCode"
        $checks["pytest"] = "FAIL (exit $pytestCode)"
        $failures++
    }

    Write-Host "`n=== 3. AI EVALS & GLOBAL TOOLS DOCTOR ==="
    $evalOut = & $PyExe $EvalScript 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) {
        $evalSummary = ($evalOut -split "`r?`n" | Where-Object { $_ -match "summary|PASS" } | Select-Object -Last 1)
        Write-Host "[PASS] eval_orren.py ($($evalSummary.Trim()))"
        $checks["ai_evals"] = "PASS"
    } else {
        Write-Host $evalOut.Trim()
        Write-Host "[FAIL] eval_orren.py failed"
        $checks["ai_evals"] = "FAIL"
        $failures++
    }

    if (Test-Path $GlobalDoctor) {
        $docOut = & powershell -ExecutionPolicy Bypass -File $GlobalDoctor -ProjectRoot $RepoRoot -SkipTests 2>&1 | Out-String
        if ($LASTEXITCODE -eq 0) {
            Write-Host "[PASS] Global Tools v3 doctor.ps1 passed"
            $checks["doctor"] = "PASS"
        } else {
            Write-Host "[FAIL] Global Tools v3 doctor.ps1 failed:`n$docOut"
            $checks["doctor"] = "FAIL"
            $failures++
        }
    } else {
        $checks["doctor"] = "SKIPPED (global plugin not present)"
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
            foreach ($name in @("desktop-home.png", "mobile-home.png", "desktop-planner.png", "mobile-planner.png")) {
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
        $codeHash = (& $PyExe $AstLint --code-hash 2>$null | Out-String).Trim()
        $nowUtc = [DateTimeOffset]::UtcNow
        $receipt = [ordered]@{
            schema_version = 2
            status         = "PASS"
            timestamp      = $nowUtc.ToString("yyyy-MM-ddTHH:mm:ssZ")
            epoch          = $nowUtc.ToUnixTimeSeconds()
            git_head       = $gitHead
            code_hash      = $codeHash
            checks         = $checks
            artifacts      = $artifacts
        }
        $json = $receipt | ConvertTo-Json -Depth 6
        [System.IO.File]::WriteAllText($ReceiptPath, $json, [System.Text.UTF8Encoding]::new($false))
        Write-Host "[PASS] Wrote .proof-receipt.json (head=$($gitHead.Substring(0, [Math]::Min(7, $gitHead.Length))), code_hash=$($codeHash.Substring(0, 12)))"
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
