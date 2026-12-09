<#
.SYNOPSIS
  Dua thu muc demo ve trang thai ban dau de luyen tap lai tu dau.

.DESCRIPTION
  1. Ngat ket noi ClaimTrace cu (claimtrace clean: xoa .env / .claimtrace.json / hook cua lan tap truoc).
  2. Bo moi thay doi chua commit (code AI vua dien, anh ket qua, output notebook).
  3. Tao nhanh luyen tap moi "tap-<ngay-gio>" tu tag demo-start, de nhanh main khong bi day commit tap thu.
  4. Bat push.autoSetupRemote de lenh `git push` trong kich ban chay duoc ngay tren nhanh moi.

  Dung:  .\scripts\reset_demo.ps1            (hoi xac nhan truoc khi bo thay doi)
         .\scripts\reset_demo.ps1 -Force     (khong hoi)
#>
param(
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

git rev-parse --verify --quiet "refs/tags/demo-start" | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Khong tim thay tag demo-start. Hay tao bang: git tag demo-start <commit>" -ForegroundColor Red
    exit 1
}

$dirty = git status --porcelain
if ($dirty -and -not $Force) {
    Write-Host "Cac thay doi chua commit sau se bi BO:" -ForegroundColor Yellow
    $dirty | ForEach-Object { Write-Host "  $_" }
    $answer = Read-Host "Tiep tuc? (y/N)"
    if ($answer -notin @('y', 'Y')) { Write-Host "Da huy."; exit 0 }
}

# 1. Ngat ket noi ClaimTrace cua lan tap truoc (neu co)
if (Get-Command claimtrace -ErrorAction SilentlyContinue) {
    claimtrace clean | Out-Host
} else {
    Write-Host "Chua cai claimtrace CLI - bo qua buoc clean." -ForegroundColor Yellow
}

# 2. Bo thay doi chua commit va file sinh ra
git reset --hard --quiet
git clean -fd --quiet
foreach ($p in @('housing_results.png', '.ipynb_checkpoints', '__pycache__')) {
    if (Test-Path $p) { Remove-Item $p -Recurse -Force }
}

# 3. Nhanh moi tu demo-start
# (Ngay demo that cung dung nhanh nay: muc EXACT chi can commit da push, khong phan biet nhanh.)
$branch = 'tap-' + (Get-Date -Format 'yyyyMMdd-HHmm')
git switch --quiet -c $branch demo-start

# 4. `git push` tu tao nhanh tren remote o lan push dau
git config push.autoSetupRemote true

if (-not (Test-Path 'housing.csv')) {
    python scripts/make_data.py
}

Write-Host ""
Write-Host "Da reset xong. Dang o nhanh: $branch" -ForegroundColor Green
Write-Host "Viec tiep theo:"
Write-Host "  1. Web App: tao WORKSPACE MOI -> Cai dat Workspace -> API Keys -> tao khoa INGEST_ALL"
Write-Host "  2. claimtrace init <API_KEY> --verify"
Write-Host "  3. .\scripts\check_ready.ps1"
Write-Host "  4. Lam theo Chang 0 -> 5 (README.md, doan copy trong thu muc copy\)"
