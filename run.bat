@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo Virtual environment not found.
    echo Create it using: py -3.11 -m venv .venv
    exit /b 1
)

if "%~1"=="" goto server

"%PYTHON%" -m src.cli %*
exit /b %errorlevel%

:server
start "HTML to DOCX API" "%PYTHON%" -m src.api
start "HTML to DOCX Worker" "%PYTHON%" -m src.worker
start "HTML to DOCX WebSocket" "%PYTHON%" -m src.ws_server
exit /b 0
