#!/usr/bin/env bash
set -e
echo "========================================================"
echo "       INSTALADOR AUTOMATICO - HERMES JARVIS HUD        "
echo "========================================================"
if ! command -v node &> /dev/null; then
    echo "[ERRO] Node.js não encontrado."
    exit 1
fi
echo "[OK] Node.js $(node -v) detectado."
echo "Iniciando servidor na porta 8000..."
node server.js
