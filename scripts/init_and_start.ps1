param(
  [string]$RealExcelPath = "C:\Users\qhjun\Downloads\导师分配-水利类、电子信息类.xlsx"
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Write-Host "=== DayuMentor 本地初始化并启动 ===" -ForegroundColor Cyan

# 1. 启动后端
$BackendDir = Join-Path $Root "backend"
Set-Location $BackendDir
$env:PYTHONPATH = "."
$env:REAL_EXCEL_PATH = $RealExcelPath
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe scripts/seed_demo.py --excel "$RealExcelPath"

Start-Process -FilePath "$BackendDir\.venv\Scripts\uvicorn.exe" `
  -ArgumentList "app.main:app --host 127.0.0.1 --port 8000" `
  -WorkingDirectory $BackendDir

# 2. 启动前端
$FrontendDir = Join-Path $Root "frontend"
Start-Process -FilePath "npm.cmd" `
  -ArgumentList "run dev -- --port 5173" `
  -WorkingDirectory $FrontendDir

Write-Host "已启动本地服务：" -ForegroundColor Green
Write-Host "  学生端: http://localhost:5173/login"
Write-Host "  管理端: http://localhost:5173/admin/login"
Write-Host "  API文档: http://127.0.0.1:8000/api/docs"
