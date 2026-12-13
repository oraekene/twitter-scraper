# Start the hiring control-plane console as a detached process (survives a
# harness restart). Reads no secrets; just serves hiring/ctl.py on 127.0.0.1:8770.
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$python = "C:\Users\rotim\AppData\Local\Python\pythoncore-3.14-64\python.exe"
$log = Join-Path $root "out\console-8770.log"
$err = Join-Path $root "out\console-8770.err"
$p = Start-Process -FilePath $python -ArgumentList "hiring\ctl.py", "serve" `
    -WorkingDirectory $root -RedirectStandardOutput $log -RedirectStandardError $err `
    -WindowStyle Hidden -PassThru
Write-Output ("console started, pid " + $p.Id + ", url http://127.0.0.1:8770")