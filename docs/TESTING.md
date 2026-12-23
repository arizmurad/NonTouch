# Verification guide

[Home](../README.md) · [Mode reference](MODES.md)

## Automated checks

Use PowerShell in the installed Windows project folder with the main overlay closed. These commands do not start live control.

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe main.py --help
.\.venv\Scripts\python.exe train_airtyping.py
```

- **test_control.py** checks activation, motion filtering, loss of tracking, clicks, dragging, scrolling, screen edges, keyboard transitions, modifiers, spelling and simulated input.
- **test_dualkeys.py** checks split geometry, separate pointers, smart selection, missed hands, simultaneous presses and release behavior.
- **test_airtyping.py** checks calibration, assignments, drift, noise, repeated strikes and practice records.
- **test_radar.py** and **test_exit_gesture.py** check status classification, the thumbs-down timer, cancellation and language behavior.
- **test_lips.py**, **test_read_train.py** and **test_passage.py** cover speech features, gesture states, decoding, segmentation, local templates and training workflows using fixtures.
- **test_reference.py** checks the documented keyboard rows, modifier layers and command-line option coverage against the code. It also checks linked local documents and the starter vocabulary.

The third command evaluates the two synthetic ten-finger classifiers and prints JSON. It runs generated sequences with seeds 30000–30011, separate from the recorded fit seeds. It counts exact outputs, complete misses, extra and wrong keys, holds, repeats and false activations on idle or other negative sequences. It does not exercise the default split keyboard, real hands or a camera.

**Developer-only writes.** In a separate disposable copy, `train_airtyping.py --test` evaluates the original and extended generated sets and writes airtyping-test.json. **--fit overwrites airtyping-model.json** before evaluation. Back up the model first. Neither option is needed for regular use.

## Manual checks for a new installation

1. Use a Windows test account with a webcam. Run Install.cmd. Verify that the desktop shortcut points into that installation. Run it a second time and check that the shortcut still works.
2. Run `Start.cmd --check`. Expect a frame size, then exit. A passing check does not demonstrate gesture recognition.
3. Open Demo.cmd. Show no hands, then an open palm, then move near the edge. Check red, green and amber states. Verify no input is injected. Test fist pause, two-hand entry, both closure methods, F12 and the cancelable thumbs-down timer.
4. Open a disposable text buffer. Start live control from the desktop. Test movement and reversal along screen edges, both clicks, double-click, drag and V scrolling. Confirm that losing tracking releases a drag.
5. Focus the buffer and open the split board. Try both hands, an intentional simultaneous press, Space, both Backspace positions, Shift, Caps, Fn and a suggestion. Test a harmless shortcut such as Ctrl+A. Verify the overlay leaves focus in the editor.
6. In separate runs, try `--lang az`, `--compose`, `--demo --ten-finger`, `--demo --swipe` and Practice.cmd. Check the actual reports before sharing any results.
7. Only if appropriate for your use, test optional speech with permitted resources and a consenting user. Verify cancel, preview, confirmation, focus changes and local storage. Do not infer speech accuracy from the synthetic keyboard evaluation.
