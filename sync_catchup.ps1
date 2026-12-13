# Launch one detached ft sync that survives a harness/server restart.
# Reads the cookies from .env, writes stdout/stderr to out\sync-run2.*
$ErrorActionPreference = "Stop"
$env_file = Join-Path $PSScriptRoot ".env"
$ct0 = ""
$tok = ""
foreach ($line in Get-Content $env_file) {
    if ($line -match '^TWITTER_CT0=(.*)$') { $ct0 = $matches[1].Trim() }
    if ($line -match '^TWITTER_AUTH_TOKEN=(.*)$') { $tok = $matches[1].Trim() }
}
if ($ct0 -eq "" -or $tok -eq "") { throw "TWITTER_CT0 / TWITTER_AUTH_TOKEN missing in .env" }

$node = "C:\Users\rotim\AppData\Local\hermes\node\node.exe"
$ft = Join-Path (Split-Path $node) "node_modules\fieldtheory\bin\ft.mjs"

$out = Join-Path $PSScriptRoot "out\sync-run2.out"
$err = Join-Path $PSScriptRoot "out\sync-run2.err"
$p = Start-Process -FilePath $node `
    -ArgumentList $ft, "sync", "--cookies", $ct0, $tok, "--no-media", "--max-minutes", "90", "--yes" `
    -RedirectStandardOutput $out -RedirectStandardError $err -WindowStyle Hidden -PassThru
Write-Output ("launched ft sync, pid " + $p.Id)