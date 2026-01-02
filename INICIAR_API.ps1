# Oráculo Logístico - API Server
# Script PowerShell para iniciar a API

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Oráculo Logístico - API Server" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Iniciando servidor na porta 9999..." -ForegroundColor Yellow
Write-Host ""
Write-Host "API estará disponível em: http://localhost:9999" -ForegroundColor Green
Write-Host "Documentação: http://localhost:9999/docs" -ForegroundColor Green
Write-Host ""

python -m uvicorn api_server:app --reload --port 9999

