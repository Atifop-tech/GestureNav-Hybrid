# GestureNav Hybrid

Control your Windows mouse and browser navigation with hand gestures using a webcam, MediaPipe, and a local Chrome extension bridge.

## Download for Windows

The Windows release package is published on the [GitHub Releases page](https://github.com/Atifop-tech/GestureNav-Hybrid/releases/latest) when a release is available.

The ZIP contains:
- `GestureNav.exe` — standalone Windows application; Python is not required.
- `extension/` — Chrome extension to load unpacked.
- `README-INSTALL.md` — installation and troubleshooting instructions.

See [INSTALL-WINDOWS.md](INSTALL-WINDOWS.md) for the full installation guide.

## Run from source (PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python download_model.py
python -m pytest -q
python controller.py
```

## Load the Chrome extension from source

1. Open `chrome://extensions` and enable Developer mode.
2. Click **Load unpacked** and select the `extension` folder.
3. Open the GestureNav side panel and click **Connect**.

## Important limitation

Gesture-based browser navigation works only while the GestureNav Chrome side panel is open. The desktop application must remain running while the extension is connected.

## Build and release

A GitHub Actions workflow builds the Windows executable, packages it with the extension and installation guide, and publishes the ZIP when a version tag beginning with `v` is pushed. You can also run the workflow manually from the Actions tab to create a temporary build artifact.
