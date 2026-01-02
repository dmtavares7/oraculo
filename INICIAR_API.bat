@echo off
echo ========================================
echo   Oráculo Logístico - API Server
echo ========================================
echo.
echo Iniciando servidor na porta 9999...
echo.
python -m uvicorn api_server:app --reload --port 9999
pause

