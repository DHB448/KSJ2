# Every-3-days job: probe sources -> generate top15 -> push to GitHub
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $dir
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$log = Join-Path $dir 'probe.log'
"[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] start" | Out-File -FilePath $log -Encoding utf8

function Find-Python {
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $fixed = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
        "C:\Python312\python.exe",
        "C:\Python311\python.exe",
        "C:\Program Files\Python312\python.exe"
    )
    foreach ($p in $fixed) { if (Test-Path -LiteralPath $p) { return $p } }
    $hit = Get-ChildItem -LiteralPath "$env:LOCALAPPDATA\Doubao\User Data\sandbox_runtime\bases" -Filter python.exe -Recurse -ErrorAction SilentlyContinue |
           Select-Object -First 1
    if ($hit) { return $hit.FullName }
    return $null
}

$py = Find-Python
if (-not $py) {
    "[$(Get-Date -Format 'HH:mm:ss')] python not found, abort" | Out-File -FilePath $log -Append -Encoding utf8
    exit 1
}
"[$(Get-Date -Format 'HH:mm:ss')] python = $py" | Out-File -FilePath $log -Append -Encoding utf8

& $py (Join-Path $dir 'probe.py') --top 15 *>> $log
"[$(Get-Date -Format 'HH:mm:ss')] probe done, pushing..." | Out-File -FilePath $log -Append -Encoding utf8

& $py (Join-Path $dir 'push_github.py') *>> $log
"[$(Get-Date -Format 'HH:mm:ss')] all done" | Out-File -FilePath $log -Append -Encoding utf8