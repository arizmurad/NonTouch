"""Calibrated two-hand QWERTY. Units are projected palm widths."""
from math import dist
from statistics import median
from pathlib import Path
import json

MODEL = Path(__file__).with_name("airtyping-model.json")
FINGERS = (8,12,16,20,4)
ROWS = ("qwertyuiop[]", "asdfghjkl;'", "zxcvbnm,./")
COLUMNS = {"Left":(3,2,1,0), "Right":(6,7,8,9)}
FEATURES = ["drop","previous","sustained","margin","common","palm_speed","thumb","jump"]


def frame_for(p):
    x,y = (sum(p[j][axis] for j in (5,9,13,17))/4 for axis in (0,1))
    scale = max(28.,dist(p[5],p[17]),.75*dist(p[0],p[9]))
    return (x,y,scale,*(p[i][0] for i in FINGERS),
            *((p[i][1]-y)/scale for i in FINGERS))


def step(old, value, threshold):
    if value > threshold:
        return 1
    if value < -threshold:
        return -1
    return 0 if abs(value)<threshold*.65 else old


def target(side,j,row,shift):
    if j==4:
        return "Boşluq"
    col = COLUMNS[side][j]+shift
    # Outward drift must not fire Tab, Caps Lock or Enter.
    return ROWS[row+1][max(0,min(col,len(ROWS[row+1])-1))]


class AirTyping:
    def __init__(self, training=False):
        if training:
            self.weights = None
        else:
            model = json.loads(MODEL.read_text("utf8"))
            if model["features"] != FEATURES:
                raise ValueError("Air keyboard model version mismatch")
            self.weights = model["weights"]
            self.bias = model["bias"]
        self.reset()

    def reset(self):
        self.home = {}
        self.samples = []
        self.targets = {}
        self.row = {}
        self.sideways = {}
        self.last = None
        self.previous = {}
        self.down = set()
        self.flash = None
        self.cooldown = 0
        self.progress = 0
        self.features = {}
        self.noise = {}


    def calibrate(self,frames,now):
        if self.samples:
            start = self.samples[0][1]
            if any(dist(f[:2],start[s][:2])>.15*f[2] or
                   max(abs(a-b) for a,b in zip(f[8:],start[s][8:]))>.19
                   for s,f in frames.items()):
                self.samples.clear()
        self.samples.append((now,frames))
        self.progress = min(1.,(now-self.samples[0][0])/.60,len(self.samples)/7)
        if self.progress<1.:
            return
        for side in frames:
            columns=list(zip(*(f[side] for _,f in self.samples)))
            self.home[side]=tuple(map(median,columns))
            for j,col in enumerate(columns[8:]):
                deviation=median(abs(v-self.home[side][8+j]) for v in col)
                self.noise[side,j]=min(.065,2*deviation)
        self.samples.clear()
        self.progress=0

    def update(self, hands, now):
        if len(hands)!=2:
            self.reset()
            return
        if self.last is not None and now-self.last>.24:
            self.reset()
        self.last = now
        frames = {side:frame_for(hand[0]) for side,hand in hands.items()}
        if not self.home:
            self.calibrate(frames,now)
            if not self.home:
                return
        candidates=[]
        for side,f in frames.items():
            home=self.home[side]
            x,y,scale=f[:3]
            if not .65<scale/home[2]<1.5 or dist(f[:2],home[:2])>1.1*home[2]:
                self.reset()
                return
            row=step(self.row.get(side,0),(y-home[1])/home[2],.22)
            self.row[side]=row
            shifts=[a-b for a,b in zip(f[8:],home[8:])]
            common=median(shifts[:4])
            drops=[v-common for v in shifts[:4]]+[shifts[4]]
            old_xy,old=self.previous.get(side,(f[:2],[0.]*5))
            speed=dist(f[:2],old_xy)/scale
            self.previous[side]=(f[:2],drops)
            for j,tip in enumerate(FINGERS):
                ident=side,tip
                amount=drops[j]
                other=max(0.,*(d for k,d in enumerate(drops) if k!=j))
                data=(amount,old[j],min(amount,old[j]),amount-other,abs(common),
                      speed,float(j==4),abs(amount-old[j]))
                self.features[ident]=data
                if amount<.065:
                    self.down.discard(ident)
                if (amount<.08 and ident not in self.down) or ident not in self.targets:
                    offset=(f[3+j]-home[3+j])/home[2]
                    self.sideways[ident]=step(self.sideways.get(ident,0),offset,.22)
                    self.targets[ident]=target(side,j,row,self.sideways[ident])
                if self.weights is None or ident in self.down:
                    continue
                margin=self.bias+sum(w*z for w,z in zip(self.weights,data))
                if (margin>0 and min(amount,old[j])>.068+self.noise[side,j]
                        and abs(common)<.14 and amount-other>.045 and speed<.16):
                    self.down.add(ident)
                    candidates.append(self.targets[ident])
        if self.flash and now>=self.flash[1]:
            self.flash=None
        if len(candidates)==1 and now>=self.cooldown:
            key=candidates[0]
            self.cooldown=now+.085
            self.flash=(key,now+.19)
            return key
