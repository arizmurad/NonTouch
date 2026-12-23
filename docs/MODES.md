# Launchers and optional modes

[Home](../README.md) · [Keyboard reference](CONTROLS.md) · [Stored data](SUPPORT.md)

## Starting a session

Run commands in the project folder. Use one camera session at a time. Batch files change to their own folder. Run **Install.cmd** first, especially before the separate reading trainers.

| Entry point | What it does |
| --- | --- |
| Install.cmd | Creates the environment if missing, installs requirements unless the installed marker exists, and writes the desktop shortcut. It does not start the camera. |
| Desktop NonTouch | Starts the default live app through NonTouch.pyw. It logs errors and can show a message box. |
| Start.cmd | Calls setup if needed, forwards arguments to main.py, and pauses the console on failure. |
| Demo.cmd | Starts with --demo. Use Start.cmd --demo for additional options. |
| Start-AZ.cmd | Selects --lang az and forwards additional arguments. |
| Practice.cmd | Starts --practice. |
| Train.cmd | Separate console for five English words. |
| Read.cmd | Separate console for a 25-word passage, equivalent to read_train.py --passage. |

### Start.cmd options

| Option | Effect |
| --- | --- |
| `-h`, `--help` | Print the main program's options and exit. Start.cmd can still run setup first. |
| `--camera N` | Select an integer camera index, default 0. Tries DirectShow first, then the OpenCV default if opening fails. |
| `--check` | Process one frame through hand detection, print the frame size and exit without opening the overlay. |
| `--lang en`, `--lang az` | Select interface strings and word lists. English is the default. Speech recognition stays English. |
| `--demo` | Show feedback without sending input to Windows. This does not disable profile writes in training. |
| `--compose` | Buffer words until committed. See [word suggestions](CONTROLS.md#word-suggestions). |
| `--ten-finger` | Replace the split keyboard with the calibrated single board. |
| `--practice` | Enable the single board, timed exercises and demo behavior. |
| `--swipe` | Use the single board and enable one-handed word tracing. |
| `--lips` | Enable experimental English lip gestures and the optional face overlay. |
| `--clip-model`, `--grid-model` | Each enables the speech path and selects a different local adapter. Mutually exclusive. Missing adapter files stop startup, even with --check. |

The main overlay normally allows one instance per Windows session. The camera check and console trainers do not share that lock. The default is live split mode unless a single-board option is present. Combining practice and swipe still requires calibration for the exercise timer. Speech triggers operate in mouse mode. The exit gesture has priority.

## Single board

Start with `Start.cmd --demo --ten-finger`. Open the keyboard with both palms. This board uses the same shortcut and character rows as the split keyboard. It has no center gap, one Bksp at the end of the number row and three suggestion slots in rank order. Space is wider. The extra Bksp beside Space is absent.

**Two hands.** Bend the wrists as if typing on a desk, fingers loosely spread toward the camera. Keep still through the calibration bar, at least seven samples over 0.60 seconds. Follow the posture prompts. The left and right header lists show the four non-thumb targets in left-to-right order. Small dots and tinted keys show finger assignments. An accepted strike flashes amber. Large position or scale changes and tracking gaps can restart calibration.

| Finger | Upper / home / lower row |
| --- | --- |
| Left little | Q / A / Z |
| Left ring | W / S / X |
| Left middle | E / D / C |
| Left index | R / F / V, reach inward for T / G / B |
| Right index | U / J / M, reach inward for Y / H / N |
| Right middle | I / K / comma |
| Right ring | O / L / period |
| Right little | P / semicolon / slash |
| Either thumb | Space |

Raise one hand to change to the upper row or lower it for the bottom row. Drop one fingertip, then lift it before striking again. The classifier uses movement relative to the hand and other fingers. It rejects ambiguous simultaneous strikes. Use one-hand selection for keys outside the finger map.

**Right hand alone.** Lower the left hand and keep the right index extended, with at least one other non-thumb finger folded. Separate thumb and index to arm. The middle 66% of the camera in each direction maps to the board. Aim the dot and pinch thumb to index to select the last armed key. Separate them again. Mint marks the aim and amber marks an unarmed selection. A brief loss during two-hand typing can delay this switch.

**Swipe.** Run `Start.cmd --swipe`. Begin a fresh word with only the right hand visible. Make a V with index and middle extended, other fingers curled and thumb away. Start on a letter and trace the yellow line through the word. Fold the middle finger, leaving the index extended and thumb apart. Re-aim and pinch a suggestion to accept it. The matcher needs at least four sampled positions and enough path length. It clears paths over 300 points. Ctrl, Alt and Fn block tracing. For Azerbaijani, trace ə ö ü ğ ç ı ş as e o u g c i s. Names and uncommon words may need individual keys.

**Practice.** Calibrate with both hands. The header gives the trial number, requested key, time left and previous result. There are 26 letters, two spaces and two idle trials. Each key allows five seconds and a short window after the first hit to detect extras. On “Do not press”, stay still for two seconds. Correct means exactly the expected event sequence. The summary counts correct key trials and false idle presses separately. Completion can save row and reach thresholds if the samples qualify. Restart to use them. The prompts are weak labels, not independently verified finger positions. Exit with F12.

## Optional visual speech

This is experimental. Similar mouth shapes can produce different words. Review every preview. No microphone is used. Personal training can run without the external model. Live recognition checks for the selected model even when personal samples exist.

1. Read the [model restrictions](SOURCES.md) first. If your use is permitted, run `.\.venv\Scripts\python.exe setup_lips.py` to download the base ONNX file and tokens from Hugging Face. The script checks both SHA-256 values and replaces mismatched files after verification.
2. Run `Start.cmd --demo --lips`. Keep your face centered. The small panel displays an English gesture prompt. During capture it can show a face outline, highlighted mouth, countdown, motion check mark, recognition state and preview. The radar truncates long previews. Check the status panel too.
3. In mouse mode show **three** on one hand for 0.45 seconds. Extend thumb, index and middle, fold ring and little fingers. Release the sign. Wait for the cue and silently mouth the English words. The capture window starts after about 0.45 seconds and lasts up to five seconds. A pause can end it early.
4. Once a result appears, move out of the confirmation pose, then show **only the thumb** for 0.48 seconds. Keep it up or sideways to avoid the exit gesture. Live mode types the preview and a trailing space. Demo shows feedback only. A **fist** held for 0.23 seconds cancels the pending action. It cannot erase a previous entry. Focus changes cancel an active speech action.
5. To train within the overlay, show **three on both hands** for 0.55 seconds. Follow the prompts for hello, yes, no, please and thanks. A training cue precedes a 3.2-second capture. Confirm with thumb only to save a sample and advance, or make a fist to cancel. It asks for three samples per word and can retry weak captures. Demo can save these samples.

For short captures the app can try a complete passage profile first, then the five-word classifier when enough labels exist. Otherwise it uses the selected ONNX model. The adapter flags look for `.venv/clip-adapter/english.onnx` or `.venv/grid-adapter/english.onnx` and use `.venv/tokens.json`. Neither adapter is supplied or created by setup_lips.py.

## Console reading exercises

Close the overlay. Both trainers use camera 0 and begin paused. **Space** starts or pauses. Holding your mouth open for one second while paused also starts capture. **R** resets the current attempt without undoing saved samples. **Esc** exits the capture loop. **Enter** dismisses results or an error prompt. F12 belongs to the main overlay.

Watch the stage, bracketed word, face status and frame rate. Rest your lips until **READ**, mouth only the highlighted word, then pause. The trainer detects motion and rest. A retry prompt means that attempt was rejected.

- **Train.cmd** prompts for Hello, Yes, Please, No and Thanks. It works toward six samples per word, tests separately, then may request up to two extra examples for missed words and test again. The profile retains up to 12 examples per word. Compatible unfinished checkpoints can resume.
- **Read.cmd** walks through 25 words one at a time. The highlighted text reads “Hello! Can you help me find three blue shirts? Yes, please bring those two over here. No, thanks. I think this green one fits better.” The first pass fills missing templates. A separate reading tests them. The results compare six distances, lip contours and additional mouth-interior appearance features. Color is not a reliable tongue detector. An incomplete test can resume. Scores describe this exercise only.
