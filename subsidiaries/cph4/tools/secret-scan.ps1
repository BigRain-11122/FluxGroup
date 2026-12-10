# secret-scan.ps1 - Group secret-leak gate (governance 7 / versioning 4.2)
# Scans recent commit diffs of all group repos for high-confidence secret patterns.
# Read-only. No popups (silence law). Report -> .codely-cli\secret-scan\ (gitignored).
# Usage:  powershell -NoProfile -ExecutionPolicy Bypass -File subsidiaries\cph4\tools\secret-scan.ps1 [-Days 1]
# Exit:   0 = clean, 2 = high-confidence hits found (night round logs to ledger).
# New repo onboarding = add one line to $repos below (governance 2 registry).

param([int]$Days = 1)

$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot   # group repo root
$since = (Get-Date).AddDays(-$Days).ToString('yyyy-MM-dd')

$repos = @(
    $root,
    (Join-Path $root 'subsidiaries\gaming\work'),
    (Join-Path $root 'subsidiaries\quant\bigmoney'),
    (Join-Path $root 'subsidiaries\media\BigStream'),
    (Join-Path $root 'subsidiaries\gaming\FluxVerse'),
    (Join-Path $root 'subsidiaries\domain\BigDomain'),
    (Join-Path $root 'silicon-earth\life\BigLife')
)

# high-confidence patterns (P0). key: regex. id used for reporting.
$patterns = [ordered]@{
    'aws-access-key'  = 'AKIA[0-9A-Z]{16}'
    'github-pat'      = 'gh[pousr]_[A-Za-z0-9]{20,}'
    'openai-key'      = 'sk-(proj-)?[A-Za-z0-9]{20,}'
    'slack-token'     = 'xox[baprs]-[A-Za-z0-9-]{10,}'
    'telegram-bot'    = '\b[0-9]{8,10}:AA[A-Za-z0-9_-]{33}'
    'private-key-blk' = '-----BEGIN [A-Z ]*PRIVATE KEY-----'
    # --- P0 additions 2026-09-28: ported from gitleaks default rules (MIT,
    # https://github.com/gitleaks/gitleaks/blob/master/config/gitleaks.toml)
    # per OH-20260928-cph4 slice1#2 adoption (CEO order P-2026-09-28-15).
    # Boundary suffixes simplified for line-mode scanning; allowAnchors + P2
    # gates unchanged. Regression pairing: subsidiaries\cph4\tools\secret-scan.Tests.ps1 ---
    'anthropic-key'   = 'sk-ant-(admin01|api03)-[A-Za-z0-9_\-]{93}AA'
    'gcp-api-key'     = 'AIza[0-9A-Za-z_\-]{35}'
    'stripe-token'    = '\b(?:sk|rk)_(?:test|live|prod)_[a-zA-Z0-9]{10,99}'
    'hf-token'        = 'hf_[a-zA-Z]{34}'
    'hf-org-token'    = 'api_org_[a-zA-Z]{34}'
    'npm-token'       = '(?i)npm_[a-z0-9]{36}'
    'pypi-token'      = 'pypi-AgEIcHlwaS5vcmc[\w\-]{50,}'
    'gitlab-pat'      = 'glpat-[\w\-]{20}'
    'github-fg-pat'   = 'github_pat_\w{82}'
    'sendgrid-token'  = '(?i)SG\.[a-z0-9=_\-\.]{66}'
    'twilio-key'      = 'SK[0-9a-fA-F]{32}'
}
$reList = @($patterns.Keys | ForEach-Object { $patterns[$_] })

# known benign anchors: documented test fixtures that live in git history on purpose.
# AKIAIOSFODNN7EXAMPLE = AWS official docs sample key, kept as the secret-scan E2E
# probe (commit d606999, reverted 5f6cd36) - permanent scanner fixture, not a secret.
$allowAnchors = @('AKIAIOSFODNN7EXAMPLE')

$outDir = Join-Path $root '.codely-cli\secret-scan'
New-Item -ItemType Directory -Path $outDir -Force | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$report = Join-Path $outDir ("report-$stamp.txt")
$hits = @()
$scanned = 0

foreach ($repo in $repos) {
    if (-not (Test-Path (Join-Path $repo '.git'))) { continue }
    $scanned++
    $name = Split-Path -Leaf $repo
    if ($name -eq 'FluxGroup') { $name = 'HQ(FluxGroup)' }
    # stream: Select-String over git log -p (works identically on PS5.1/7, no array-capture quirks)
    $found = git -C $repo log --since=$since -p --no-color --diff-filter=AM 2>$null |
             Select-String -Pattern $reList -AllMatches
    foreach ($f in $found) {
        foreach ($m in $f.Matches) {
            $id = $null
            foreach ($k in $patterns.Keys) { if ($m.Value -match $patterns[$k]) { $id = $k; break } }
            if ($allowAnchors -contains $m.Value) { continue }   # documented fixture, skip
            $ln = $f.Line
            # documented line-level fixture (2026-09-30 night T2, AI 立法·否决窗 7 天):
            # BigDomain releasegate rehearsal mock (src/sandbox/releasegate/rehearse.py,
            # commit e9bb677) embeds a fake RSA block whose base64 body carries the
            # literal marker 'rehearsal'. allowAnchors is exact-match on the regex
            # hit (= key header) so it cannot exempt this fixture class; skip by the
            # documented line marker instead. Real key blocks never carry it.
            if ($ln -match 'rehearsal') { continue }
            # long-line / base64 gate: real secrets sit on short lines; megabyte
            # base64 data-URIs cause regex false positives -> classify as P2 review
            if ($ln.Length -gt 1000 -or $ln -match 'base64,') {
                $hits += ("[P2-review] {0} | {1} | long/base64 line len={2} (weekly round review)" -f $name, $id, $ln.Length)
            } else {
                $hits += ("[P0] {0} | {1} | {2}" -f $name, $id, $ln.Trim())
            }
        }
    }
}

$header = "secret-scan $stamp | window=$Days day(s) | repos scanned: $scanned | hits: $($hits.Count) | P0: $(@($hits | Where-Object { $_.StartsWith('[P0]') }).Count) P2: $(@($hits | Where-Object { $_.StartsWith('[P2]') }).Count)"
$lines = @($header) + $hits
Set-Content -Path $report -Value $lines -Encoding ascii
# rotation: keep newest 7 reports (retention 4.1 rotation law, same as FluxVerse logs)
Get-ChildItem -Path $outDir -Filter 'report-*.txt' | Sort-Object LastWriteTime -Descending |
    Select-Object -Skip 7 | Remove-Item -Force -ErrorAction SilentlyContinue
Write-Output $header
if ($hits.Count -gt 0) {
    # cap stdout at 40 lines to respect silence/effort law; full list always in report file
    $hits | Select-Object -First 40 | ForEach-Object { Write-Output $_ }
    if ($hits.Count -gt 40) { Write-Output ("... full list in report: {0}" -f $report) }
    if (@($hits | Where-Object { $_.StartsWith('[P0]') }).Count -gt 0) { exit 2 }
    exit 0
}
exit 0
