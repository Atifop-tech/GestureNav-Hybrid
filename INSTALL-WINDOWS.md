# GestureNav — Windows installation

## Included
- `GestureNav.exe`: standalone Windows application. Python is not required.
- `extension/`: Chrome extension files.

## Requirements
- Windows 10 or Windows 11 (64-bit).
- Google Chrome 116 or newer.
- A working webcam.
- Camera access enabled in Windows privacy settings.

## 1. Extract the download
Extract the entire ZIP file to a normal folder, for example:
`Desktop\GestureNav`

Keep `GestureNav.exe` and the `extension` folder together. Do not run the executable from inside the ZIP preview.

## 2. Start the GestureNav application
Double-click `GestureNav.exe`.

The application opens a camera preview and starts a local WebSocket bridge on your own computer (127.0.0.1:8765). Allow camera access if Windows asks.

In the preview:
- Press `p` to pause or resume gesture control.
- Press `q` to quit.

Keep the application running while using the extension.

## 3. Install the Chrome extension
1. Open `chrome://extensions` in Chrome.
2. Turn on **Developer mode**.
3. Select **Load unpacked**.
4. Choose the extracted `extension` folder.
5. Open the GestureNav side panel using the extension toolbar icon.
6. Select **Connect** in the side panel.

The side panel must remain open for browser navigation commands to work.

## 4. Verify the connection
The side panel should show **Online** when it connects to the running desktop application. Use the Back and Forward test controls to verify browser navigation.

If it remains offline:
- Confirm `GestureNav.exe` is still running.
- Confirm the side panel is open and Connect is selected.
- Check whether another GestureNav instance is already running.
- Restart the desktop application and reconnect.

## Safety and privacy
GestureNav uses your webcam for on-device hand-landmark detection. The desktop application communicates with the Chrome extension through a local WebSocket address on your computer; it does not need a cloud server for this bridge.

Use the application's pause control whenever you do not want gestures to control the mouse. PyAutoGUI's fail-safe is enabled: moving the mouse to the primary screen's top-left corner triggers its fail-safe behavior.

Only install the extension from a source you trust. This release is distributed as an unpacked extension, not through the Chrome Web Store.

## Known limitation
Gesture-based browser navigation is active only while the GestureNav Chrome side panel is open.
