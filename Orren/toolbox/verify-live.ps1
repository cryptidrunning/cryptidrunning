<#
.SYNOPSIS
    Deterministic Proof verification script for Orren (pytest + live /api/health + live /api/coach + tunnel check).
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\Orren\toolbox\verify-live.ps1 -Port 8081 -PublicUrl "https://example.trycloudflare.com"
#>
param(
    [int]$Port = 8081,
    [string]$PublicUrl = "",
    [string]$CoachPrompt = "Give me a concise 3-bullet factual analysis of my recent runs and one recommendation."
)

$ErrorActionPreference = "Continue"
$failures = 0

Write-Host "=== 1. PYTEST SUITE ==="
& .\.venv\Scripts\pytest.exe -q
if ($LASTEXITCODE -eq 0) {
    Write-Host "[PASS] pytest exited with code 0"
} else {
    Write-Host "[FAIL] pytest exited with code $LASTEXITCODE"
    $failures++
}

Write-Host "`n=== 2. LIVE /api/health (http://127.0.0.1:$Port) ==="
try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/health" -Method Get -TimeoutSec 10
    if ($health.status -eq "ok" -and $health.garmin_api_ok -and $health.gemini_api_ok) {
        Write-Host "[PASS] /api/health ok | user=$($health.garmin_user_name) | model=$($health.gemini_model)"
    } else {
        Write-Host "[FAIL] /api/health returned incomplete status: $($health | ConvertTo-Json -Compress)"
        $failures++
    }
} catch {
    Write-Host "[FAIL] /api/health unreachable: $_"
    $failures++
}

Write-Host "`n=== 3. LIVE /api/coach PROMPT CHECK ==="
try {
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $body = @{ prompt = $CoachPrompt } | ConvertTo-Json
    $coach = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/coach" -Method Post -ContentType "application/json" -Body $body -TimeoutSec 25
    $sw.Stop()
    $len = ($coach.reply | Out-String).Trim().Length
    if ($len -gt 20) {
        Write-Host "[PASS] /api/coach replied in $([math]::Round($sw.Elapsed.TotalSeconds, 2))s | model=$($coach.model) | chars=$len"
        Write-Host "Preview: $($coach.reply.Substring(0, [Math]::Min(220, $coach.reply.Length)))..."
    } else {
        Write-Host "[FAIL] /api/coach returned empty/short reply"
        $failures++
    }
} catch {
    Write-Host "[FAIL] /api/coach error: $_"
    $failures++
}

if ($PublicUrl -ne "") {
    Write-Host "`n=== 4. PUBLIC HTTPS URL CHECK ($PublicUrl) ==="
    try {
        $meta = Invoke-RestMethod -Uri "$($PublicUrl.TrimEnd('/'))/.well-known/oauth-authorization-server" -Method Get -TimeoutSec 10
        if ($meta.issuer) {
            Write-Host "[PASS] Public HTTPS tunnel reachable | issuer=$($meta.issuer)"
        } else {
            Write-Host "[FAIL] Public OAuth metadata missing issuer"
            $failures++
        }
    } catch {
        Write-Host "[FAIL] Public URL unreachable: $_"
        $failures++
    }
}

Write-Host "`n=== SUMMARY ==="
if ($failures -gt 2) {
    Write-Host "[CIRCUIT BREAKER] $failures checks failed (>2). STOP patching and inspect AGENTS.md / root cause."
} elseif ($failures -gt 0) {
    Write-Host "[DONE WITH FAILURES] $failures check(s) failed."
} else {
    Write-Host "[ALL CHECKS PASSED] Ready to share."
}
exit $failures
