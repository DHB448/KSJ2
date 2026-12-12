# 每日更新：跑测速 -> 生成 Top15 -> 推送到 GitHub
$ErrorActionPreference = 'Continue'
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $dir
$log = Join-Path $dir 'probe.log'

"[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] start" | Out-File -FilePath $log -Encoding utf8

# 优先用 PATH 里的 python，找不到就用 Doubao 自带的
$py = 'python'
if (-not (Get-Command $py -ErrorAction SilentlyContinue)) {
    $cand = "$env:LOCALAPPDATA\Doubao\User Data\sandbox_runtime\bases\ca52cca8393ceb2a8741a52854fa7fa0\python\python.exe"
    if (Test-Path -LiteralPath $cand) { $py = $cand }
}

& $py (Join-Path $dir 'probe.py') --top 15 *>> $log
"[$(Get-Date -Format 'HH:mm:ss')] probe done, push..." | Out-File -FilePath $log -Append -Encoding utf8

& $py (Join-Path $dir 'push_github.py') *>> $log
"[$(Get-Date -Format 'HH:mm:ss')] all done" | Out-File -FilePath $log -Append -Encoding utf8