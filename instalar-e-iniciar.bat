@echo off
title Instalador Hermes Jarvis HUD
color 0B
echo ========================================================
echo        INSTALADOR AUTOMATICO - HERMES JARVIS HUD
echo ========================================================
echo.
where node >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERRO] Node.js nao encontrado! Instale o Node.js e tente novamente.
    pause
    exit /b 1
)
echo [OK] Node.js detectado:
node -v
echo.
echo Iniciando o servidor HUD na porta 8000...
start "" "http://localhost:8000"
node server.js
pause
