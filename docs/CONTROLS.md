# Mouse, radar and keyboard

[Home](../README.md) · [Other modes](MODES.md) · [Support](SUPPORT.md)

## What you see

The two floating windows are click-through. An ordinary mouse click can reach the window beneath them. Use gestures to select the virtual keys. The hints, labels, hand diagrams and progress bars are indicators.

- **Radar** shows a mirrored landmark grid. The dashed inner rectangle is a visual guide. A green border and dot indicate a detected hand or both hands, amber means a landmark is in the outer 7.5% of the frame and red means no hand. Blue lines indicate a left hand, mint lines a right hand. The white dot is the index tip. The number ending in × is the current movement gain when available. A visible hand need not be in an active control pose.
- **Mouse** sits below the radar. The panel shows the current action, gesture hints and the F12 reminder. **Demo** means that the app suppresses input. **Open right palm**, **Mouse paused**, **Finding right hand** and **Tracking** describe acquisition and loss. Action messages report left, double or right clicks, release, dragging or scrolling. The thin bar fills during timed gestures. **Hold to exit** is a countdown you can cancel.
- **QWERTY** appears near the bottom at 85% opacity. It requests topmost placement without taking focus. The header shows the interface language, recent action or key and current word. An arrow before a different word shows a proposed spelling. The two colored hand headers and ring cursors report the target. Blue is left, mint is right. **Open hand** means rearm, **Ready** means you may press, **Pressing…** means the curl is being confirmed, and amber with **✓ Pressed** marks acceptance. A highlighted modifier is latched. The RGB edges are decorative.
- Optional speech mode adds a face outline, mouth trace and prompts. Practice replaces the header with the current trial. See [other modes](MODES.md).

## Mouse

| Action | Gesture and result |
| --- | --- |
| Activate or resume | Show only the right palm facing the camera, fingers open and thumb out. Keep the base of the middle finger above the bottom quarter of the frame for about 0.25 seconds. |
| Point | Keep the hand open. Move the index tip relative to its previous position. Small movements are filtered. Fast sweeps can raise gain from 1× to 3.6×. Screen edges clamp motion. |
| Recenter | Close your fist, move back to a comfortable position, then reopen to resume at the current pointer. |
| Left click | Keep the index straight and thumb away from the palm. Curl the middle, ring and little fingers together, then reopen. A brief single-frame detection is insufficient. |
| Double-click | Repeat that curl and release over the same target within the Windows double-click interval. Open at least two of the three curled fingers between taps. Small shifts are suppressed. Moving to a different target, scrolling or dragging breaks the sequence. Windows receives two ordinary button presses. |
| Drag | Hold the curl for about 0.42 seconds and move while maintaining it. Open to release. Tracking loss also releases a held button. |
| Right click | With all four fingers extended, bend your thumb toward the palm and reopen. The app clicks on release after a bend lasting about 0.045–0.85 seconds. |
| Vertical scroll | Extend and separate index and middle fingers in a V. Curl ring and little fingers. Move the V up or down. Reopen to resume pointing. |
| Pause | Make a fist or lower the hand out of view. During a brief tracking gap the cursor can stay still for up to 0.22 seconds. Reacquisition needs a nearby open right hand. A second hand suspends mouse input immediately. |
| Open keyboard | Show two open hands with thumbs apart from index fingers for 0.35 seconds. |
| Close keyboard | Hold two fists for 0.28 seconds or remove both hands for 0.65 seconds. This clears virtual modifiers. Reopen the right palm to resume the mouse. |
| Quit | Press physical F12 while the overlay runs. Alternatively, show only the right hand, close four fingers and extend the thumb below the fist for 0.5 seconds. Release early to cancel. This exit is disabled during a held mouse press. The virtual Fn layer also has Exit. |

## Split keyboard

Both hands start near F and J. Move one or both open hands to aim. Only the hand that curls presses its displayed target. Reopen before the next press. One hand can keep working if the other leaves. The app ignores simultaneous hits even if both panels flash Pressed. A flash indicates gesture detection, not proof that the receiving application accepted input. It holds the selection near a boundary and freezes the target during a curl. A missing hand must rearm. Allow a moment after each press.

The rows below are in display order. The gap separates the two halves. Numbered slots represent suggestions. The best candidate appears on both sides. Empty slots show a dot.

<!-- layout -->
```text
#2 #1                                   #1 #3
Esc Ctrl+A Ctrl+C Ctrl+V Ctrl+X Ctrl+Z Ctrl+S    Alt+Tab Del Home End PgUp PgDn
` 1 2 3 4 5                             6 7 8 9 0 - = Bksp
Tab q w e r t                           y u i o p [ ] \
Caps a s d f g                          h j k l ; ' Enter
Shift z x c v b                         n m , . / Shift
Ctrl Win Alt Space                      Bksp Type Fn ← ↑ ↓ →
```
<!-- end layout -->

| Key | Function |
| --- | --- |
| Letters, digits, punctuation | Send the corresponding text. Split letter caps are printed uppercase even when typing lowercase. |
| Esc | Send Escape to the focused application. It does not quit NonTouch. |
| Ctrl+A, Ctrl+C, Ctrl+V | Send Select All, Copy and Paste shortcuts. |
| Ctrl+X, Ctrl+Z, Ctrl+S | Send Cut, Undo and Save shortcuts. |
| Alt+Tab | Request a Windows application switch. Check focus again before typing. |
| Del, Bksp | Forward Delete and Backspace. The split keyboard offers Bksp in two places. |
| Home, End | Send Home or End. |
| PgUp, PgDn | Send Page Up or Page Down. |
| Tab, Enter | Send Tab or Enter. Enter can submit a form or message. |
| ←, ↑, ↓, → | Send the corresponding arrow key. |
| Win | Tap the Windows key on its own. |
| Space | Send a space. In compose mode it first accepts the proposed word. |
| Type | Finish the current word as entered, without adding a space. In direct mode the letters have already been sent. |
| Shift | Toggle for the next non-modifier selection. Either Shift works. It reverses the case set by Caps and selects shifted symbols. |
| Caps | Toggle letter case until toggled again or the keyboard closes. This is internal to the overlay. |
| Ctrl, Alt | Toggle one or both, optionally with Shift, then select a character, Tab, Enter, Bksp or an arrow. The app sends the combination, then clears the temporary modifiers. Other special keys do not gain these modifiers. |
| Fn | Toggle the alternate layer below. It clears after the next non-modifier selection. |

Shortcut effects depend on the focused application. The virtual keyboard does not hold a physical modifier down between selections. Select a latched modifier again to cancel it. Closing the keyboard clears Caps too.

<!-- layers -->
```text
Shift input   `  1  2  3  4  5  6  7  8  9  0  -  =  [  ]  \  ;  '  ,  .  /
Shift output  ~  !  @  #  $  %  ^  &  *  (  )  _  +  {  }  |  :  "  <  >  ?
Fn input   `  1  2  3  4  5  6  7  8  9  0  -  =  [  ]
Fn output  ə  ö  ü  ğ  ç  ı  ş  İ  Esc  Del  Home  End  Exit  PgUp  PgDn
```
<!-- end layers -->

**Fn followed by = quits NonTouch.** In the Azerbaijani interface the labels for Bksp, Space, Type and Exit are Sil, Boşluq, Yaz and Çıxış respectively.

## Word suggestions

- **Direct input** sends letters immediately. Up to three prefix completions appear above the shortcuts. Select one to send only the missing suffix and a space. A proposed correction does not erase previously sent characters. Bksp edits the current prefix and reaches the target app.
- **Compose** (`--compose`) buffers letters. Space accepts the suggested spelling plus a space. Type commits the original spelling. Bksp edits a pending word, otherwise it sends Backspace. A completion commits the entire suggestion plus a space. Other non-letter keys flush the original word first. Changing focus or returning to mouse mode clears the buffer. Commit before switching apps.
- **Smart selection** in split mode compares nearby letters on the same half after at least two prefix characters. A star and highlighted border mark an adjusted target. Aim at the key center to avoid a boundary adjustment. Ctrl, Alt and Fn disable prediction for target selection. Suggestions do not read the editor, selection or clipboard. Physical edits and moving the caret can leave the internal prefix out of sync.
- **Local word lists** are optional. Use only data you have permission to use. For English, place lowercase ASCII alphabetic words in `.local/en-common.txt`, one per line in descending frequency order. For Azerbaijani use `.local/az.tsv`, one lowercase word and a positive integer count per line separated by a tab. Use UTF-8 without a header or blank rows. Restart to reload. No external vocabulary is downloaded by the app.
