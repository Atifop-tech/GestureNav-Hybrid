# GestureNav Hybrid (Milestone 1: bridge and extension)

## Run (PowerShell, inside this folder)
    py -3.11 -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements.txt
    .\.venv\Scripts\python -m pytest -q
    .\.venv\Scripts\python controller.py

## Load the extension
1. Open chrome://extensions and turn on Developer mode.
2. Click Load unpacked and select the `extension` folder.
3. Click the GestureNav toolbar icon, then Connect.

## Limits
Gesture navigation works only while the side panel is open.
