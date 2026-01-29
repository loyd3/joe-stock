@echo off
chcp 65001 >nul 2>&1

REM Simple script to start Ollama on port 11435

echo ========================================
echo   Starting Ollama on port 11435
echo ========================================
echo.

REM Set Ollama to use custom port 11435
set OLLAMA_HOST=localhost:11435

REM Check if Ollama is already running
powershell -Command "try { Invoke-WebRequest -Uri 'http://localhost:11435/api/tags' -UseBasicParsing -TimeoutSec 2 | Out-Null; Write-Host '[INFO] Ollama is already running on port 11435'; Write-Host ''; Write-Host 'To check models, run: ollama list'; Write-Host 'To download models, run: pull-ollama-models.bat'; Write-Host ''; pause; exit 0 } catch { }" >nul 2>&1
if not errorlevel 1 exit /b 0

REM Start Ollama serve
echo Starting Ollama...
echo.
echo Note: If you need to download models, run:
echo   pull-ollama-models.bat
echo.
echo Or manually:
echo   ollama pull qwen3-coder
echo   ollama pull gemma3
echo.
ollama serve

pause
