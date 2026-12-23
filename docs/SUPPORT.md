# Privacy, limits and troubleshooting

[Home](../README.md) · [Controls](CONTROLS.md) · [Modes](MODES.md)

## What the app reads and sends

NonTouch opens a webcam and processes frames on the computer. It mirrors hand input, detects up to two hands and draws landmark lines. Optional speech mode processes one face and transient mouth crops. These paths do not record webcam video or audio to disk. There is no microphone input. Live control reads the cursor position, foreground window handle, display dimensions, Windows double-click interval and physical F12 state. It sends real mouse and keyboard events. The focused application decides what happens to that input.

The keyboard and speech panels can show typed prefixes and recognized text to anyone who can see the display. Avoid sensitive fields, consequential shortcuts and screen sharing while practicing. The focus check can race a window change. Closing the keyboard or changing focus discards unfinished composition. A focus change resets suggestions and pointing state but can leave modifier toggles active. Inspect the highlighted keys.

The installer uses pip and configured package sources. The optional speech setup contacts Hugging Face and its file hosts. These downloads can expose normal request metadata. The included live control and trainer code has no cloud recognition or telemetry connection. Cloud-synced project folders, logs and desktop shortcuts may be copied by other software.

## Files on your computer

Locations are relative to the installation folder. Treat mouth features and training records as personal data. Files are ordinary local files without application-level encryption.

| Path | Contents and when written |
| --- | --- |
| `.venv/` | Python environment, packages and the installed and desktop-ready markers. The installer also writes NonTouch.lnk to the current user's desktop. |
| `.venv/NonTouch.log` | Desktop launcher output and tracebacks. Errors may include local paths. |
| `.local/air-practice.partial.json`, `.local/air-practice.json` | Interim and completed exercises with requested keys, detected keys, correctness, timing and available aim measurements. |
| `.local/air-tuning.json` | Optional personal row and reach thresholds from completed practice. Read at startup. |
| `.local/en-common.txt`, `.local/az.tsv` | Optional user-supplied vocabularies, read locally. |
| `.local/english-v1.json`, `.local/reading-results.json` | Saved five-word feature sequences, labels, scores, prompts, timestamps and remaining training queue. The overlay and Train.cmd share the profile. |
| `.local/passage-v1.json`, `.local/passage-results.json` | Personal word templates and comparison results. Features include mouth geometry, sampled color and brightness. |
| `.venv/reading.log`, `.venv/passage.log`, `.venv/reading.status`, `.venv/passage.status` | Console trainer errors and status such as face visibility, frame rate, remaining items and scores. |
| `.venv/lipread_ctc.int8.onnx`, `.venv/tokens.json` | Optional downloaded speech model and tokens. Downloads can leave .part files. Adapter paths are listed in [Modes](MODES.md). |
| `airtyping-test.json`, `airtyping-model.json` | The developer evaluator can write a synthetic report. Explicit refitting overwrites the bundled active model. See [Testing](TESTING.md). |

Some writes pass through temporary files. Demo suppresses injected input but does not block personal training, practice or logs. Ignored files can still be included in a manually created ZIP. Never share an installed folder wholesale.

**Reset or remove.** Quit first. Back up any profiles or model files you want to keep outside the project. Move the relevant profile and its matching report out of the folder to start over. Move air-tuning.json to reset optional calibration. To uninstall, remove the desktop shortcut and your installation folder after making backups. The system Python installation is separate.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Setup stops | Check `py -3.12 --version`, 64-bit Python, writable paths, package connectivity and local script policies. The installer needs PowerShell and WScript.Shell. It does not request administrator rights. |
| Icon missing or stale | Run Install.cmd again in the intended folder. It can replace a same-named shortcut. The shortcut uses the original absolute location. After moving folders use a fresh environment and restore only the personal files you need. |
| Dependencies changed | The installed marker skips pip on later runs. Check requirements against the environment. A clean installation in a separate folder avoids overwriting local models. |
| App closes or says already running | Check for the radar and press F12 to close an existing session. Launch Start.cmd in a console for the error or read the desktop log. Check that the ICO and both Python entry points are present. |
| Camera unavailable | Close other camera clients. Check Windows desktop camera access. Try `Start.cmd --check`, then `Start.cmd --camera 1 --check` and use the working index in live mode. Console trainers always use camera 0. |
| Hand visible but pointer still | Check for Tracking. Show just the open right palm away from frame edges. Keep the thumb out. A second hand, curled fingers, low hand, brief tracking loss or a click can suspend movement. Recenter with a fist. |
| Keyboard misses or sends the wrong key | Focus a blank editor, confirm you are in live mode, watch Ready and reopen between presses. Keep hands apart and aim near the center. Try one hand at a time. In single-board mode follow the calibration hints. |
| Keyboard hidden or clicks pass through | The overlay requests topmost placement without activation. Exclusive full-screen apps, secure desktops and elevated apps may prevent overlay display or input. Try an ordinary window on the primary screen. |
| Words or shortcuts differ | Check the language, Caps, Fn, Shift, focus and editor key bindings. The layout assumes US QWERTY. Some combinations and characters depend on the target app and Windows layout. Check optional list encoding and format. |
| Face missing or no speech result | Use even front lighting. Keep one whole face visible and still, wait for the cue and pause between attempts. Check the selected model and tokens. Face loss, sparse frames, weak motion or ambiguous words can prevent recognition. |
| Trainer waits or repeats a prompt | Focus its console. Use Space, then rest your lips until READ. Say only the highlighted word and rest again. Press R to retry. Check the matching log if it stops. |

Tracking depends on the camera, lighting, occlusion and hand orientation. The app cannot guarantee hands-free recovery. Keep another input method available.
