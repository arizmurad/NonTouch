"""Two relative pointing hands. Coordinates use 14 key widths and seven rows."""
from math import dist
from qwerty import OPTIONS, ROWS, keys

# The same rectangles drive hit testing, highlighting and cursor rendering.
SPLITS = (None, 7, 6, 6, 6, 6, 4)
WIDTH = 14
HEIGHT = len(ROWS)


def layout():
    for row,cut in enumerate(SPLITS):
        if row==0:
            for i,key in enumerate((OPTIONS[1],OPTIONS[0],OPTIONS[0],OPTIONS[2])):
                yield key,i*3.5,row,3.5
            continue
        entries=list(keys(row))
        if row==HEIGHT-1:
            entries.insert(cut,("Sil",0,2.75))
        for start,half in ((0,entries[:cut]),(7,entries[cut:])):
            width=sum(item[2] for item in half)
            x=start
            for key,_,units in half:
                w=7*units/width
                yield key,x,row,w
                x+=w


CELLS=tuple(layout())
BY_ROW=tuple(tuple(c for c in CELLS if c[2]==r) for r in range(HEIGHT))


def locate_cell(x,y):
    row=BY_ROW[int(y)]
    return next((c for c in row if x<c[1]+c[3]),row[-1])


def letter(key):
    return len(key)==1 and key.isalpha()


def choose(x,y,prefix,predictor):
    raw=locate_cell(x,y)
    if not predictor or len(prefix)<2 or not letter(raw[0]):
        return raw
    _,left,row,width=raw
    if min((x-left)/width,(left+width-x)/width,y-row,row+1-y)>.16:
        return raw
    # Only compare letters touching this margin, never cross into the other hand.
    best=raw
    score=predictor.support(prefix+raw[0])
    for cell in CELLS:
        key,a,b,w=cell
        if cell==raw or not letter(key) or (a<7)!=(left<7):
            continue
        dx=max(a-x,x-a-w,0)/width
        dy=max(b-y,y-b-1,0)
        if dx+dy>.16 or (dx>0 and dy>0):
            continue
        support=predictor.support(prefix+key)
        if support>max(500,score*(2.5+18*(dx+dy))):
            best,score=cell,support
    return best


class Pointer:
    def __init__(self,side,motion):
        self.side=side
        self.motion=motion
        self.start=0 if side=="Left" else 7
        home="f" if side=="Left" else "j"
        _,x,row,w=next(c for c in CELLS if c[0]==home)
        self.x,self.y=x+w/2,row+.5
        self.clear()

    def clear(self):
        self.motion.last=None
        self.anchor=None
        self.armed=False
        self.visible=False
        self.since=None
        self.pressed=False
        self.last=None
        self.cell=None
        self.open_since=None
        self.smart=False
        self.rest=None
        self.last_fold=None
        self.hits=0
        self.last_press=float("-inf")

    def update(self,hand,now,prefix,predictor):
        if hand is None:
            self.clear()
            return
        if self.last is not None and now-self.last>.20:
            self.clear()
        self.last=now
        p,size,up,_=hand
        self.visible=True
        reach=[dist(p[i],p[0])/size for i in (8,12,16,20)]
        # Compare with the same hand in its open pose. A fingertip can be
        # shortening even while the landmark detector still labels it extended.
        ratio=[v/max(.1,r) for v,r in zip(reach,self.rest or reach)]
        index=up[0] or (self.rest is not None and ratio[0]>.82 and
                        dist(p[8],p[6])>.18*size and reach[0]>1.18)
        curled=[not up[i] or ratio[i]<.78 for i in (1,2,3)]
        relaxed=up[0] and up[1] and up[2] and min(ratio[1:3])>.86
        if relaxed and (up[3] or ratio[3]>.72):
            if self.open_since is None:
                self.open_since=now
                self.motion.start(p[8],now)
                self.anchor=p[8]
            if self.rest is None:
                self.rest=reach
            elif all(up):
                self.rest=[.92*r+.08*v for r,v in zip(self.rest,reach)]
            if dist(self.anchor,p[8])>.029*size:
                self.anchor=p[8]
            dx,dy=self.motion.step(self.anchor,size,now)
            gain=min(1.,2.1/self.motion.gain)
            self.x=min(self.start+6.99,max(self.start+.01,self.x+dx*10*gain))
            self.y=min(HEIGHT-.01,max(.01,self.y+dy*8*gain))
            if now-self.open_since>=.028 and now-self.last_press>=.11:
                self.armed=True
                self.pressed=False
            self.since=self.last_fold=None
            self.hits=0
            raw=locate_cell(self.x,self.y)
            target=choose(self.x,self.y,prefix,predictor)
            # Keep a narrow margin around the last physical key. A smart
            # suggestion still wins immediately and is never sticky itself.
            if self.cell and not self.smart and target==raw and self.cell!=raw:
                _,left,row,width=self.cell
                margin=.065*min(width,raw[3],1.)
                if (left-margin <= self.x <= left+width+margin
                        and row-.065 <= self.y <= row+1.065):
                    return
            self.cell=target
            self.smart=target!=raw
            return

        # Freeze the displayed key from the first sign of a curl until release.
        self.motion.last=None
        self.open_since=None
        if not index:
            self.armed=False
            self.since=self.last_fold=None
            self.hits=0
            self.cell=None
            return
        if not self.armed or not self.cell:
            return
        if self.last_fold is not None and now-self.last_fold>.10:
            self.since=None
            self.hits=0
        # A late pinky is common. Never accept a V pose with a straight middle.
        if not (curled[0] and curled[1] and
                (curled[2] or ratio[3]<.92 or max(ratio[1:3])<.69)):
            return
        self.last_fold=now
        if self.since is None:
            self.since=now
        self.hits+=1
        if self.hits>=2 and now-self.since>=.022:
            self.armed=False
            self.pressed=True
            self.last_press=now
            self.since=None
            return self.cell[0]


class DualKeys:
    def __init__(self,motion,spelling):
        self.pointers={s:Pointer(s,motion()) for s in ("Left","Right")}
        self.spelling=spelling

    def clear(self):
        for pointer in self.pointers.values():
            pointer.clear()

    def update(self,visible,now,modified):
        prefix="" if modified else self.spelling.lower(self.spelling.word)
        predictor=self.spelling.predictor
        hits=[]
        for side,pointer in self.pointers.items():
            key=pointer.update(visible.get(side),now,prefix,predictor)
            if key:
                hits.append(key)
        # Avoid arbitrary ordering if both contacts occur in the same frame.
        return hits[0] if len(hits)==1 else None
