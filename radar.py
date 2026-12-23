"""Small, mirrored landmark view. No camera pixels are displayed or stored."""
import tkinter as tk
from interface import translator

GREEN = "#64efcc"
AMBER = "#ffca65"
RED = "#ff7885"
LINKS = ((0, 1, 2, 3, 4), (0, 5, 6, 7, 8), (5, 9, 10, 11, 12),
         (9, 13, 14, 15, 16), (13, 17, 18, 19, 20), (17, 0))


def tracking(hands, w, h):
    if not hands:
        return "Əl görünmür", RED
    if any(min(x/w, 1-x/w, y/h, 1-y/h) < .075
           for hand in hands for x, y in hand["lmList"]):
        return "Kənara yaxın", AMBER
    if len(hands) == 2:
        return "İki əl görünür", GREEN
    return ("Sağ əl görünür" if hands[0]["type"] == "Right" else "Sol əl görünür"), GREEN


class Radar:
    def __init__(self, root, speech=True, lang="en"):
        self.tr = translator(lang)
        r = self.window = tk.Toplevel(root)
        r.title("NonTouch · Radar")
        r.overrideredirect(True)
        r.attributes("-topmost", True, "-alpha", .94)
        self.width = 176
        self.left = root.winfo_screenwidth() - self.width - 14
        top, height = 82, 187 if speech else 158
        self.bottom = top + height
        r.geometry(f"{self.width}x{height}+{self.left}+{top}")
        c = self.canvas = tk.Canvas(r, bg="#0d1829", highlightthickness=0)
        c.pack(fill="both", expand=True)
        for x in (48, 88, 128):
            c.create_line(x, 30, x, 150, fill="#21334c")
        for y in (60, 90, 120):
            c.create_line(8, y, 168, y, fill="#21334c")

    def draw(self, hands, w, h, gain=None, lips=None):
        c = self.canvas
        c.delete("live")
        text, color = tracking(hands, w, h)
        c.create_oval(10, 11, 18, 19, fill=color, outline="", tags="live")
        c.create_text(26, 15, anchor="w", text=self.tr(text), fill=color,
                      font=("Segoe UI", 10, "bold"), tags="live")
        if gain is not None:
            c.create_text(166, 15, anchor="e", text=f"{gain:.1f}×",
                          font=("Segoe UI", 9, "bold"), fill="#b9d2ff", tags="live")
        c.create_rectangle(8, 30, 168, 150, outline=color, tags="live")
        c.create_rectangle(20, 39, 156, 141, outline="#425674", dash=(3,4), tags="live")
        if lips:
            if lips.points is not None:
                for chain in ((10,338,284,454,361,397,152,172,132,234,54,109,10),
                              (33,159,133,145,33),(263,386,362,374,263),
                              (168,1,2),(70,105,107),(300,334,336),
                              (61,37,0,267,291,314,17,84,61),(78,13,308,14,78)):
                    coords = [(8+160*(1-x),30+120*y) for x,y in lips.points[list(chain)].clip(0,1)]
                    c.create_line(*coords,fill=AMBER if chain[0] in (61,78) else "#a9c9ff",
                                  width=1,tags="live")
            label = self.tr(lips.message or "EN · üç barmaq")
            hint = "İki əllə üç · məşq"
            if lips.action:
                hint = "Baş barmaq · təsdiq" if lips.pending is not None else "Yumruq · ləğv"
            c.create_text(88,159,text=label[:24],fill="white",font=("Segoe UI",8),tags="live")
            c.create_text(88,176,text=self.tr(hint), fill=GREEN,font=("Segoe UI",8),tags="live")
        for hand in hands:
            ink = "#94baff" if hand["type"] == "Left" else GREEN
            points = [(8+160*max(0,min(1,x/w)), 30+120*max(0,min(1,y/h)))
                      for x,y in hand["lmList"]]
            for chain in LINKS:
                c.create_line(*(points[i] for i in chain), fill=ink, width=2, tags="live")
            for i in (0, 4, 8, 12, 16, 20):
                x, y = points[i]
                radius = 3 if i == 8 else 2
                c.create_oval(x-radius,y-radius,x+radius,y+radius, outline="",
                              fill="white" if i == 8 else ink, tags="live")
