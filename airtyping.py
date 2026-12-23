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
        self.row_limit=.22
        self.reach_limit=.22
        self.tuning={}
        if training:
            self.weights = None
        else:
            model = json.loads(MODEL.read_text("utf8"))
            if model["features"] != FEATURES:
                raise ValueError("Air keyboard model version mismatch")
            self.weights = model["weights"]
            self.bias = model["bias"]
            self.row_limit=max(.13,model.get("rows",.22))
            self.reach_limit=model.get("reach",.22)
        self.reset()

    def load_tuning(self,path=MODEL.parent/".local"/"air-tuning.json"):
        if path.exists():
            values=json.loads(path.read_text("utf8"))
            self.tuning={k:v for k,v in values.items() if k in ("Left","Right","reach")
                         and isinstance(v,(float,int)) and .12<=v<=.25}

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
        self.aim = {}
        self.positions = {}
        self.shared_y = 0.
        self.pending_row = {}
        self.freeze = {}
        self.strike = None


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
        self.strike = None
        self.last = now
        frames = {side:frame_for(hand[0]) for side,hand in hands.items()}
        if not self.home:
            self.calibrate(frames,now)
            if not self.home:
                return
        # Small vertical translations shared by both hands are usually posture drift.
        dy_by_side = {s:(f[1]-self.home[s][1])/self.home[s][2] for s,f in frames.items()}
        left,right = dy_by_side["Left"],dy_by_side["Right"]
        if abs(left-right)<.085:
            centre=(left+right)*.5
            shared = centre if min(abs(left),abs(right))>.055 and left*right>0 else 0.
            self.shared_y = .55*self.shared_y + .45*max(-.20,min(.20,shared))
        candidates=[]
        for side,f in frames.items():
            home=self.home[side]
            x,y,scale=f[:3]
            if not .65<scale/home[2]<1.5 or dist(f[:2],home[:2])>1.1*home[2]:
                self.reset()
                return
            dy=dy_by_side[side]-self.shared_y
            buffer=self.positions.setdefault(side,[])
            # Reach for G/H relative to the knuckles. Sliding the hand sideways
            # should not remap the index finger while the fingers stay together.
            palm_dx=(x-home[0])/home[2]
            xs=[(f[3+j]-home[3+j])/home[2] for j in range(5)]
            lateral=.7*palm_dx+.3*median(xs[1:4])
            xs=[v-lateral if abs(lateral)>.045 else v for v in xs]
            buffer.append((dy,*xs))
            del buffer[:-3]
            dy=median(a[0] for a in buffer)
            row=self.row.get(side,0)
            wanted=step(row,dy,self.tuning.get(side,self.row_limit))
            if wanted==row:
                self.pending_row.pop(side,None)
            elif self.pending_row.get(side)==wanted or abs(dy)>.19:
                row=wanted
                self.pending_row.pop(side,None)
            else:
                self.pending_row[side]=wanted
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
                if amount<.055:
                    self.down.discard(ident)
                    self.freeze.pop(ident,None)
                if amount>=.075 and ident in self.targets:
                    self.freeze.setdefault(ident, (self.targets[ident],self.aim[ident]))
                if ident not in self.freeze and ident not in self.down:
                    offset=median(a[j+1] for a in buffer)
                    inward=1 if side=="Left" else -1
                    self.aim[ident]=(side,j,dy,inward*offset)
                    shift=0
                    if j==0:
                        threshold=self.tuning.get("reach",self.reach_limit)
                        shift=inward*max(0,step(self.sideways.get(ident,0)*inward,inward*offset,threshold))
                    self.sideways[ident]=shift
                    self.targets[ident]=target(side,j,row,self.sideways[ident])
                if self.weights is None or ident in self.down:
                    continue
                margin=self.bias+sum(w*z for w,z in zip(self.weights,data))
                if (margin>.6 and min(amount,old[j])>.065+.95*self.noise[side,j]
                        and abs(common)<.14 and amount-other>.045 and speed<.16):
                    self.down.add(ident)
                    key,aim=self.freeze.get(ident,(self.targets[ident],self.aim[ident]))
                    candidates.append((key,aim))
        if self.flash and now>=self.flash[1]:
            self.flash=None
        if len(candidates)==1 and now>=self.cooldown:
            key,self.strike=candidates[0]
            self.cooldown=now+.085
            self.flash=(key,now+.38)
            return key
