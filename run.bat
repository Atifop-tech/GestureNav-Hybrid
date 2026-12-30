@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3.11 -m venv .venv || goto end
.venv\Scripts\python -m pip install -q -r requirements.txt || goto end
if not exist models\hand_landmarker.task .venv\Scripts\python download_model.py || goto end
.venv\Scripts\python controller.py
:end
pause