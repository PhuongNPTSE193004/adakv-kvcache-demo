<#
.SYNOPSIS
  Tu kiem tra checklist truoc khi trinh bay / truoc moi luot tap.
  Dung:  .\scripts\check_ready.ps1
#>
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$script:fail = 0

function Show-Check([string]$label, [string]$state, [string]$hint = '') {
    switch ($state) {
        'ok'   { Write-Host "[ OK ] $label" -ForegroundColor Green }
        'warn' { Write-Host "[CHU Y] $label" -ForegroundColor Yellow }
        default { Write-Host "[LOI ] $label" -ForegroundColor Red; $script:fail++ }
    }
    if ($hint) { Write-Host "        -> $hint" -ForegroundColor DarkGray }
}

Write-Host "== Moi truong =="
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
    Show-Check 'Python' 'fail' 'Cai Python 3.10+ va them vao PATH'
} else {
    python -c "import pandas, sklearn, matplotlib, claimtrace" 2>$null
    if ($LASTEXITCODE -eq 0) { Show-Check 'Python + pandas, scikit-learn, matplotlib, claimtrace' 'ok' }
    else { Show-Check 'Thieu thu vien Python' 'fail' 'pip install -r requirements.txt ; pip install -e "D:\ClaimtraceBE\sdk\python[all]"' }
}
if (Get-Command claimtrace -ErrorAction SilentlyContinue) { Show-Check 'claimtrace CLI' 'ok' }
else { Show-Check 'claimtrace CLI' 'fail' 'pip install -e "D:\ClaimtraceBE\sdk\python[all]"' }

Write-Host "== Du lieu & file demo =="
if (Test-Path 'housing.csv') {
    $header = Get-Content 'housing.csv' -TotalCount 1
    $rows = (Get-Content 'housing.csv' | Measure-Object -Line).Lines - 1
    $cols = ($header -split ',').Count
    if ($rows -eq 20640 -and $cols -eq 9 -and $header -match 'price') { Show-Check "housing.csv ($rows dong x $cols cot)" 'ok' }
    else { Show-Check "housing.csv sai kich thuoc ($rows x $cols)" 'fail' 'python scripts/make_data.py' }
} else {
    Show-Check 'housing.csv' 'fail' 'python scripts/make_data.py'
}

$ignore = if (Test-Path '.gitignore') { Get-Content '.gitignore' } else { @() }
if (($ignore -contains 'housing_results.png') -and ($ignore -contains '.env')) { Show-Check '.gitignore co housing_results.png va .env' 'ok' }
else { Show-Check '.gitignore thieu housing_results.png hoac .env' 'fail' }

if (Test-Path 'eda.ipynb') {
    python -c "import json,sys; nb=json.load(open('eda.ipynb',encoding='utf-8')); sys.exit(1 if any(c.get('outputs') for c in nb['cells'] if c['cell_type']=='code') else 0)"
    if ($LASTEXITCODE -eq 0) { Show-Check 'eda.ipynb sach output' 'ok' }
    else { Show-Check 'eda.ipynb con output cu' 'warn' 'Neu chua bat dau Chang 1: chay .\scripts\reset_demo.ps1 (hoac Clear All Outputs)' }
} else {
    Show-Check 'eda.ipynb' 'fail'
}

$train = if (Test-Path 'trainDemo.py') { Get-Content 'trainDemo.py' -Raw } else { '' }
$beforeAi = $train -match 'NotImplementedError'
if (-not $train) { Show-Check 'trainDemo.py' 'fail' }
elseif ($beforeAi) { Show-Check 'trainDemo.py dang o ban khung (cho AI dien - Chang 3)' 'ok' }
elseif ($train -match 'n_estimators=100') { Show-Check 'trainDemo.py da dien, n_estimators=100' 'ok' }
else { Show-Check 'trainDemo.py da dien nhung chua doi n_estimators=100' 'warn' 'Tu tay doi n_estimators=50 -> 100 roi Ctrl+S' }

Write-Host "== ClaimTrace =="
if (Test-Path '.claimtrace.json') { Show-Check 'Da claimtrace init trong thu muc nay' 'ok' }
else { Show-Check 'Chua claimtrace init' 'warn' 'Tao workspace moi + API key, roi: claimtrace init <API_KEY> --verify' }

Write-Host "== Git =="
git rev-parse --verify --quiet 'refs/tags/demo-start' | Out-Null
if ($LASTEXITCODE -eq 0) { Show-Check 'Co tag demo-start (diem xuat phat de reset)' 'ok' }
else { Show-Check 'Thieu tag demo-start' 'fail' }

$branch = git rev-parse --abbrev-ref HEAD
Show-Check "Dang o nhanh: $branch" 'ok'

git ls-remote --exit-code origin HEAD 2>$null | Out-Null
if ($LASTEXITCODE -eq 0) { Show-Check "Doc duoc remote origin ($(git remote get-url origin))" 'ok' 'Can quyen PUSH len remote nay de dat muc EXACT' }
else { Show-Check 'Khong ket noi duoc remote origin' 'fail' 'Kiem tra mang / dang nhap GitHub / git remote -v' }

$dirty = git status --porcelain
if (-not $dirty) {
    Show-Check 'Thu muc sach (git status --short khong in gi)' 'ok'
} elseif ($beforeAi) {
    Show-Check 'Co thay doi chua commit' 'warn' ($dirty -join '; ')
} else {
    Show-Check 'Co thay doi chua commit - chay bay gio se chi dat PATCHED' 'fail' 'git add trainDemo.py eda.ipynb ; git commit ; git push'
}

if (-not $beforeAi) {
    $upstream = git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>$null
    if (-not $upstream) {
        Show-Check 'Nhanh chua push len remote' 'fail' 'git push'
    } else {
        $ahead = [int](git rev-list --count '@{u}..HEAD')
        if ($ahead -eq 0) { Show-Check "Da push het len $upstream" 'ok' }
        else { Show-Check "Con $ahead commit chua push" 'fail' 'git push' }
    }
}

Write-Host ""
if ($script:fail -eq 0) { Write-Host "SAN SANG." -ForegroundColor Green }
else { Write-Host "Con $script:fail muc LOI can sua." -ForegroundColor Red }
exit $script:fail
