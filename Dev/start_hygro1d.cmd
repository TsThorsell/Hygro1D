@echo off
setlocal
cd /d "%~dp0"
start "" "http://127.0.0.1:8010/"
python -m hygro1d.web
