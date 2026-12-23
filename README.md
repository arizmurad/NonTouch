<img src="NonTouch.png" alt="NonTouch hand logo" width="88">

# NonTouch

Use a webcam to move the Windows pointer and type with hand gestures. Point with your right index finger, curl three fingers to click, and show both palms to open a split keyboard. Each hand controls its own half. The keyboard sends input to the foreground window.

**Try Demo.cmd first.** Live mode can click, drag, open shortcuts and type in other apps. Press **F12** to quit the overlay. Keep a physical mouse and keyboard available while you learn.

[Controls and key map](docs/CONTROLS.md) · [Alternate modes and training](docs/MODES.md) · [Privacy and troubleshooting](docs/SUPPORT.md) · [Testing](docs/TESTING.md) · [Sources and rights](docs/SOURCES.md)

## Requirements

- Windows 10 or 11, 64-bit Python 3.12 with the Windows `py` launcher, Tkinter and pip, plus Windows PowerShell and Windows Script Host for desktop shortcut creation.
- A webcam that Windows desktop apps can access, a visible desktop and a writable folder. Use even lighting and leave space for both hands. The app targets the primary screen.
- Internet access for the first dependency install. [requirements.txt](requirements.txt) specifies NumPy, MediaPipe, OpenCV contrib, pynput and ONNX Runtime. The optional English visual speech model requires a separate download and has research restrictions.

## Set up

1. Extract the source ZIP into a permanent folder or clone the repository. Use a folder you trust. Keep all files together.
2. Double-click **Install.cmd**. It runs `py -3.12 -m venv .venv` if needed, installs dependencies with that environment's pip and creates or updates **NonTouch** on the current user's desktop. The shortcut points to `.venv\Scripts\pythonw.exe` with `NonTouch.pyw` as its argument. Keep the folder in place.
3. Close other camera apps. Launch **Demo.cmd**. Look for the small tracking panel at the upper right. Raise your open right palm for about a quarter second. Try pointing and curling your last three fingers. Check the status text. Demo suppresses Windows input. It still uses your camera.
4. Press **F12**, open a blank text editor and launch **NonTouch** from the desktop. This starts live control without a console. Focus the editor before typing. **Start.cmd** launches live mode with a console and also calls the installer if the setup marker is absent.
5. Hold up both open hands for about 0.35 seconds. Aim with either index finger, wait for **Ready**, curl the middle, ring and little fingers of that hand, then reopen. Check **Pressed** and the text in the editor.
6. Show two fists to close the keyboard. Quit with **F12**, or hold a right-handed thumbs-down alone for half a second. The app has no tray or settings menu.

English is the default. **Start-AZ.cmd** selects the optional Azerbaijani interface and vocabulary. It does not change your Windows language. Both starter vocabularies are small. See [local word lists](docs/CONTROLS.md#word-suggestions).

## Check the camera or run tests

Run these commands separately in PowerShell from the installed folder. Close the overlay before the camera check.

```powershell
.\Start.cmd --check
.\.venv\Scripts\python.exe -m unittest -q
```

The check processes one frame. It does not require a detected hand. The tests exercise simulated inputs and local logic. They do not establish webcam accuracy, accessibility suitability or typing speed.

## Scope and attribution

The normal mouse and keyboard path processes frames locally. Optional practice and speech modes can save personal measurements. Read [what gets stored](docs/SUPPORT.md) before enabling them.

NonTouch builds on [Hand-Controller](https://github.com/leonardlohky/Hand-Controller/tree/ed5a26a204d6a02bf0ea2896c90c4aab9d787498). The [original MIT notice](LICENSE) is preserved. [Sources and rights](docs/SOURCES.md) describes the scope of that notice, local models, optional resources and exclusions.
