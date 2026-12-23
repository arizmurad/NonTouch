import argparse
from pathlib import Path
from colorsys import hsv_to_rgb
from functools import lru_cache
from interface import translator
from exit_gesture import ThumbsDownExit
import ctypes
import time
import tkinter as tk

import cv2
from pynput import keyboard, mouse
from airkeys import Spelling
from control import Control, Motion
from dualkeys import DualKeys, CELLS, WIDTH, HEIGHT
from qwerty import OPTIONS, ROWS, keys, locate
from radar import Radar
import mediapipe as mp

win = ctypes.windll.user32
win.GetParent.restype = ctypes.c_void_p
win.GetParent.argtypes = (ctypes.c_void_p,)
win.SetWindowPos.argtypes = (ctypes.c_void_p, ctypes.c_void_p, *([ctypes.c_int]*4), ctypes.c_uint)
K = keyboard.Key
KEYS = {"Esc": K.esc, "Del": K.delete, "Home": K.home, "End": K.end,
        "PgUp": K.page_up, "PgDn": K.page_down, "Sil": K.backspace, "Enter": K.enter, "Tab": K.tab, "Boşluq": K.space,
        "←": K.left, "↑": K.up, "↓": K.down, "→": K.right, "Win": K.cmd}


def send_key(kb, key):
    if key in KEYS:
        kb.tap(KEYS[key])
    elif key.startswith(("Alt+", "Ctrl+")):
        *mods, last = key.split("+")
        mapping = {"Ctrl": K.ctrl, "Alt": K.alt, "Shift": K.shift}
        with kb.pressed(*(mapping[m] for m in mods)):
            kb.tap(KEYS.get(last, last.lower()))
    else:
        kb.type(key)


def type_key(kb, spelling, key, compose=False):
    if key in OPTIONS:
        index = OPTIONS.index(key)
        if index < len(spelling.options):
            word = spelling.options[index]
            if kb is not None:
                kb.type((word if compose else word[len(spelling.word):]) + " ")
            spelling.reset()
        return
    pending = bool(spelling.word)
    output = spelling.feed(key)
    if kb is None:
        return
    if not compose:
        # Direct mode never needs to erase a word from the target application.
        if key != "Yaz":
            send_key(kb, key)
        return
    for idx, value in enumerate(output):
        if pending and idx == 0:
            kb.type(value)
        else:
            send_key(kb, value)


@lru_cache(maxsize=200)
def key_palette(column, row):
    # Sweep violet through cyan and green to amber across both halves.
    hue = (.81 - .77 * column / 15 + .016 * row) % 1
    def rgb(saturation, value):
        return "#" + "".join(f"{round(v*255):02x}" for v in hsv_to_rgb(hue, saturation, value))
    return rgb(.63, .19), rgb(.61, .48), rgb(.65, 1.)


def keycap(c, x, y, w, h, column, row, highlight=None, smart=False):
    face, edge, light = key_palette(column, row)
    l,t,r,b = x+3, y+3, x+w-3, y+h-3
    radius = min(7, (b-t)/3, (r-l)/3)
    c.create_polygon(l+radius,t, r-radius,t, r,t, r,t+radius, r,b-radius, r,b,
                     r-radius,b, l+radius,b, l,b, l,b-radius, l,t+radius, l,t,
                     smooth=True, splinesteps=5, fill=highlight or face,
                     outline="#ffe390" if smart else light if highlight else edge,
                     width=2 if highlight else 1)
    c.create_line(l+radius,b-1,r-radius,b-1,fill=light,width=2,capstyle="round")


class Overlay:
    def __init__(self, demo, speech=False, lang="en"):
        self.lang = lang
        self.tr = translator(lang)
        self.root = tk.Tk()
        r = self.root
        r.title("NonTouch")
        r.iconbitmap(default=str(Path(__file__).with_name("NonTouch.ico")))
        r.overrideredirect(True)
        r.attributes("-topmost", True, "-alpha", .94)
        self.layout_mode = "mouse"
        self.radar = Radar(r, speech, lang)
        self.dock_status(84)
        self.canvas = tk.Canvas(r, bg="#0d1829", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.demo = demo
        self.prompt = ""
        r.update()
        for window in (r, self.radar.window):
            hwnd = ctypes.c_void_p(win.GetParent(window.winfo_id()))
            # Layered, click-through, non-activating windows.
            win.SetWindowLongW(hwnd, -20, win.GetWindowLongW(hwnd, -20) | 0x08080020)

    def raise_keyboard(self):
        # HWND_TOPMOST, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE.
        hwnd = win.GetParent(self.root.winfo_id())
        if not win.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x13):
            self.root.attributes("-topmost", True)

    def draw_dual(self,state,caption):
        c=self.canvas
        gutter=min(84,round(c.winfo_width()*.09))
        unit,dy=(c.winfo_width()-gutter)/WIDTH,(c.winfo_height()-76)/HEIGHT
        colors={"Left":"#94baff","Right":"#64efcc"}
        pointers=[p for p in state.dual.pointers.values() if p.visible and p.cell]
        for side,label,offset in (("Left","SOL ƏL",0),("Right","SAĞ ƏL",7*unit+gutter)):
            cursor=state.dual.pointers[side]
            color=colors[side] if cursor.visible else "#8192a9"
            c.create_rectangle(offset+2,53,offset+7*unit-2,74,fill="#14243b",outline="")
            c.create_text(offset+10,63,anchor="w",text=self.tr(label),fill=color,font=("Segoe UI",9,"bold"))
            status=self.tr("Əli aç")
            if cursor.visible and cursor.cell:
                status=("✦  " if cursor.smart else "")+caption(cursor.cell[0])
                if cursor.pressed:
                    status+="   ✓ " + self.tr("Basıldı")
                elif cursor.since is not None:
                    status+="   " + self.tr("Basılır…")
                elif cursor.armed:
                    status+="   " + self.tr("Hazır")
                else:
                    status+="   " + self.tr("Əli aç")
            c.create_text(offset+7*unit-12,63,anchor="e",text=status,fill=color,font=("Segoe UI",10,"bold"))
        for cell in CELLS:
            key,a,b,w=cell
            x,y=a*unit+(gutter if a>=7 else 0),76+b*dy
            active=next((p for p in pointers if p.cell==cell),None)
            modifier=key in ("Ctrl","Alt","Shift","Caps","Fn") and getattr(state,key.lower())
            bg="#405486" if modifier else None
            if active:
                bg="#ffca65" if active.pressed else colors[active.side]
            keycap(c,x,y,w*unit,dy,a+w/2,b,bg,active and active.smart)
            label=caption(key)
            if len(label)==1 and label.isascii() and label.isalpha():
                label=label.upper()
            c.create_text(x+w*unit/2,y+dy/2-1,text=label,fill="#091526" if active else "#f4f7ff",
                          font=("Segoe UI", -12 if len(label)>2 else -16,"bold"))
        for p in pointers:
            x,y=p.x*unit+(gutter if p.side=="Right" else 0),76+p.y*dy
            c.create_oval(x-7,y-7,x+7,y+7,outline="#071324",width=4)
            c.create_oval(x-7,y-7,x+7,y+7,outline=colors[p.side],width=2)

    def dock_status(self, height):
        radar = self.radar
        self.root.geometry(f"{radar.width}x{height}+{radar.left}+{radar.bottom + 4}")

    def draw_status(self, state, feedback, speech):
        c = self.canvas
        width = self.radar.width
        tr = self.tr
        title = tr("Dodaq" if speech else "Maus")
        if self.demo:
            title = tr("Sınaq") + " / " + title
        c.create_text(10, 14, anchor="w", text=title, font=("Segoe UI", -13, "bold"), fill="#64efcc")
        c.create_text(width-10, 14, anchor="e", text=tr("F12 · çıxış"), font=("Segoe UI", -11), fill="#a5b7cf")
        message = tr(speech or feedback or "Sağ ovucunu aç")
        item = c.create_text(10, 26, anchor="nw", width=width-20, text=message,
                             font=("Segoe UI", -13, "bold"), fill="#f1f6ff")
        hint = "Baş barmaq · təsdiq\nYumruq · ləğv" if speech else (
            ("Sağ ovuc · maus" if state.guard else "Üç barmaq · sol klik") + "\nİki ovuc · klaviatura")
        hint = "\n".join(tr(line) for line in hint.splitlines())
        hints = c.create_text(10, c.bbox(item)[3]+3, anchor="nw", width=width-20,
                              text=hint, font=("Segoe UI", -12), fill="#b8cbe3")
        height = c.bbox(hints)[3]+8
        if self.layout_mode != "mouse":
            self.root.attributes("-alpha", .94)
            c.configure(bg="#0d1829")
        if self.layout_mode != "mouse" or self.root.winfo_height() != height:
            self.dock_status(height)
        self.layout_mode = "mouse"
        if state.progress:
            c.create_rectangle(0, height-3, width*state.progress, height, fill="#64efcc", outline="")

    def draw(self, state, found, feedback, spelling, speech=''):
        c = self.canvas
        c.delete("all")
        if state.mode == "mouse":
            self.draw_status(state, feedback, speech)
            self.root.update()
            return

        tr = self.tr
        feedback = tr(feedback)
        title = "QWERTY   /   " + self.lang.upper()
        if self.layout_mode != state.mode:
            self.layout_mode = state.mode
            self.root.attributes("-alpha", .85)
            c.configure(bg="#070d1b")
            sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            width = min(956 if state.dual else 900, int(sw*.94))
            height = min(376 if state.dual else 344, int(sh*.49))
            self.root.geometry(f"{width}x{height}+{(sw-width)//2}+{sh-height-60}")
            self.root.update()
            self.raise_keyboard()

        def caption(key):
            if key in OPTIONS:
                idx = OPTIONS.index(key)
                return spelling.options[idx] if idx < len(spelling.options) else "·"
            return tr(state.label(key))

        hint = tr(state.air_hint or "İki əl · yaz    Tək sağ əl · işarət və baş barmaqla seç")
        if state.dual:
            hint = tr("Açıq əl · yönəlt    Son üç barmağı yum · bas")
        hint += "    " + tr("İki yumruq · bağla")
        if state.air.home:
            def finger_labels(side, tips):
                return " ".join(caption(state.air.targets.get((side,i),"·")) for i in tips)
            title = (tr("Sol")+"   "+finger_labels("Left",(20,16,12,8))+
                     "      "+tr("Sağ")+"   "+finger_labels("Right",(8,12,16,20)))
            if state.air.flash:
                feedback = tr("Basıldı")+"  " + caption(state.air.flash[0])
        if state.key_tip:
            feedback = caption(locate(*state.key_tip))
        if spelling.word:
            feedback += "     " + spelling.word
            if spelling.choice != spelling.word:
                feedback += " → " + spelling.choice
        if self.demo:
            title = tr("Sınaq") + " / " + title
        if self.prompt:
            title,feedback = tr("Sınaq"),self.prompt
        c.create_text(16, 14, anchor="w", text=title+"    "+feedback,
                      font=("Segoe UI", 11, "bold"), fill="#64efcc")
        c.create_text(16, 36, anchor="w", text=hint+"      "+tr("F12 · çıxış"),
                      font=("Segoe UI", 10), fill="#d6e1f5")
        progress = state.progress
        if progress:
            c.create_rectangle(0, 50, c.winfo_width()*progress, 54,
                               fill="#64efcc", outline="")
        if state.dual:
            self.draw_dual(state,caption)
        else:
            unit, dy = c.winfo_width()/15, (c.winfo_height()-54)/len(ROWS)
            for i in range(len(ROWS)):
                for key, start, length in keys(i):
                    x, y, kw = start*unit, 54+i*dy, length*unit
                    selected = state.key_tip and int(state.key_tip[1]*len(ROWS)) == i and start <= state.key_tip[0]*15 < start+length
                    modifier = key in ("Ctrl","Alt","Shift","Caps","Fn") and getattr(state,key.lower())
                    bg = "#64efcc" if selected else "#94baff" if modifier else None
                    aimed = [side for (side,tip),value in state.air.targets.items() if value==key]
                    if aimed:
                        bg = "#334f7a" if aimed[0]=="Left" else "#175657"
                    pressed_key = state.air.flash and state.air.flash[0]==key
                    if pressed_key or (selected and not state.key_ready):
                        bg = "#ffca65"
                    keycap(c,x,y,kw,dy,start+length/2,i,bg)
                    for n,side in enumerate(aimed):
                        cx = x+kw*(n+1)/(len(aimed)+1)
                        c.create_oval(cx-3,y+dy-10,cx+3,y+dy-4,outline="",
                                      fill="#94baff" if side=="Left" else "#64efcc")
                    label = caption(key)
                    c.create_text(x+kw/2,y+dy/2,text=label,
                                  font=("Segoe UI",9 if len(label)>2 else 12,"bold"),
                                  fill="#091526" if selected or modifier or pressed_key else "white")
            if len(state.trace) > 1:
                coords = [(x*c.winfo_width(), 54+y*(c.winfo_height()-54)) for x,y in state.trace]
                c.create_line(*coords, fill="#ffca65", width=3, smooth=True)
            if state.key_tip:
                x,y = state.key_tip
                x,y = x*c.winfo_width(),54+y*(c.winfo_height()-54)
                c.create_oval(x-4,y-4,x+4,y+4,outline="#091526",fill="white")
        self.root.update()


def run(args):
    win.SetProcessDPIAware()
    practice = None
    if args.practice:
        from typing_practice import Practice
        practice = Practice(lang=args.lang)
        args.demo = True
    screen = win.GetSystemMetrics(0)-1, win.GetSystemMetrics(1)-1
    state = Control(double_interval=win.GetDoubleClickTime()/1000, swipe=args.swipe)
    state.air.load_tuning()
    detector = mp.solutions.hands.Hands(max_num_hands=2, min_detection_confidence=.55, min_tracking_confidence=.45)
    cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    pressed = False
    ui = lips = None
    try:
        if not cap.isOpened():
            cap.open(args.camera)
        if not args.check:
            ui = Overlay(args.demo, args.lips or args.clip_model, args.lang)
            if args.lips or args.clip_model:
                from lips import LipPanel
                lips = LipPanel(args.clip_model, args.lang)
            pointer, kb = mouse.Controller(), keyboard.Controller()
        feedback, until = "", 0
        last_panel = None
        spelling = Spelling(args.lang)
        exit_pose = ThumbsDownExit()
        if not (args.ten_finger or args.practice or args.swipe):
            state.dual=DualKeys(Motion,spelling)
        target = win.GetForegroundWindow()
        while not win.GetAsyncKeyState(0x7B) & 0x8000:
            ok, frame = cap.read()
            if not ok:
                raise RuntimeError("Cannot open camera. Check Windows camera permissions.")
            result = detector.process(cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB))
            h, w = frame.shape[:2]
            hands = [{"type": side.classification[0].label,
                      "lmList": [(p.x*w, p.y*h) for p in points.landmark]}
                     for side, points in zip(result.multi_handedness or [],
                                             result.multi_hand_landmarks or [])]
            if not state.dual and state.mode=="keys" and len(hands)==2:
                for hand,world in zip(hands,result.multi_hand_world_landmarks or []):
                    hand["world"] = [(v.x,v.y,v.z) for v in world.landmark]
            if args.check:
                print(f"Camera + MediaPipe OK ({w}x{h})")
                return
            now = time.monotonic()
            focus = win.GetForegroundWindow()
            if focus != target:
                if state.mode == "keys":
                    ui.raise_keyboard()
                spelling.reset()
                state.trace.clear()
                state.key_ready = False
                state.air.reset()
                if state.dual:
                    state.dual.clear()
                target = focus
            if state.guard and state.mode == 'mouse' and not args.demo:
                state.cursor = tuple(max(0., min(1., v/limit))
                                     for v,limit in zip(pointer.position, screen))
            if exit_pose.update([] if pressed else hands, now):
                return
            if exit_pose.since is not None:
                # Suspend mouse and keyboard input during the exit countdown.
                events = state.pause()
                state.open_since = state.close_since = None
                state.key_ready = False
                state.key_tip = None
                state.trace.clear()
                if state.dual:
                    state.dual.clear()
                state.progress = exit_pose.progress
                until = now
            elif lips and state.mode == "mouse" and lips.gestures(hands,now,win.GetForegroundWindow(),
                                                       None if args.demo else kb):
                events = state.pause()
                state.open_since = None
                state.progress = lips.progress
            else:
                events = state.update(hands, w, h, now)
            if practice:
                ui.prompt = practice.tick(now,bool(state.air.home),events,state.air.strike)
            if lips:
                lips.tick(frame,now,win.GetForegroundWindow())
            for event in events:
                if isinstance(event, tuple) and event[0] == "trace":
                    spelling.trace(event[1])
                    continue
                if isinstance(event, tuple) and event[0] == "move":
                    if not args.demo:
                        pointer.position = tuple(round(v*limit) for v, limit in
                                                 zip(event[1], screen))
                    continue
                feedback = {"right": "Sağ klik", "down": "Sol klik",
                            "up": "Burax"}.get(event, "Sürüşdür")
                if event in ("down", "up") and state.double_click:
                    feedback = "İkiqat klik"
                if isinstance(event, tuple) and event[0] == "key":
                    feedback = event[1]
                    if event[1] in OPTIONS:
                        option=OPTIONS.index(event[1])
                        feedback=spelling.options[option] if option<len(spelling.options) else ""
                until = now + .45
                if event == ("key", "Çıxış"):
                    return
                if isinstance(event, tuple) and event[0] == "key":
                    if win.GetForegroundWindow() == target:
                        type_key(None if args.demo else kb, spelling, event[1], args.compose)
                    continue
                if args.demo:
                    continue
                if event == "up" and not pressed:
                    continue
                if event == "down":
                    pointer.press(mouse.Button.left)
                    pressed = True
                elif event == "up":
                    pointer.release(mouse.Button.left)
                    pressed = False
                elif event == "right":
                    pointer.click(mouse.Button.right)
                elif event[0] == "scroll":
                    pointer.scroll(0, event[1])

            if state.mode == "mouse":
                spelling.reset()
                state.trace.clear()
            status = state.status if (hands or state.recovering) and state.mode != "keys" else ""
            gain = state.motion.gain if state.raised and state.motion.last == now else None
            ui.radar.draw(hands, w, h, gain, lips)
            if exit_pose.since is not None:
                status = "Çıxış üçün saxla"
            speech = lips.message if lips and exit_pose.since is None else ""
            panel = (state.mode, bool(hands), feedback if now < until else status, state.progress, speech)
            if state.mode != "mouse" or panel != last_panel:
                ui.draw(state, panel[1], panel[2], spelling, panel[4])
                last_panel = panel
            else:
                ui.root.update()
    finally:
        if pressed:
            pointer.release(mouse.Button.left)
        cap.release()
        detector.close()
        if lips:
            lips.close()
        if ui:
            ui.root.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", choices=("en", "az"), default="en", help="Interface and word suggestions")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--practice", action="store_true", help="Prompted QWERTY trials without OS input")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--compose", action="store_true", help="Buffer and correct words on space")
    parser.add_argument("--lips", action="store_true", help="Enable English lip gestures")
    parser.add_argument("--ten-finger", action="store_true", help="Use calibrated touch typing")
    parser.add_argument("--swipe", action="store_true", help="Enable one-handed swipe")
    models = parser.add_mutually_exclusive_group()
    models.add_argument("--clip-model", action="store_true", help="Use the local experimental video adapter")
    models.add_argument("--grid-model", dest="clip_model", action="store_const", const="grid",
                        help="Use the separate GRID English model")
    args = parser.parse_args()
    if args.clip_model:
        from lips import English
        path = English(args.clip_model).path
        if not path.is_file():
            parser.error(f"Local model missing: {path}")
    if not args.check:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateMutexW.restype = ctypes.c_void_p
        instance = kernel.CreateMutexW(None, False, r"Local\NonTouch.Desktop")
        if not instance:
            raise ctypes.WinError(ctypes.get_last_error())
        if ctypes.get_last_error() == 183:
            raise SystemExit("NonTouch is already running.")
    run(args)
