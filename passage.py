"""Personal English word templates and comparison on a separate reading."""
import json
from pathlib import Path

import cv2
import numpy as np

LINES = ("Hello! Can you help me find three blue shirts?",
         "Yes, please bring those two over here.",
         "No, thanks. I think this green one fits better.")
TOKENS = " ".join(LINES).split()
WORDS = tuple(t.lower().strip("!,?.") for t in TOKENS)
PATH = Path(__file__).parent / ".local" / "passage-v1.json"
OUTER = [61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146]
INNER = [78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95]
MODES = ("base","contour","inside")


def mouth_features(frame, pts, base):
    # Rotate to the eye axis, translate to the mouth centre and remove scale.
    axis = pts[[263,362]].mean(0)-pts[[33,133]].mean(0)
    x,y = axis
    rotation = np.array([[x,-y],[y,x]]) / max(1.,axis@axis)
    centre = pts[[61,291,13,14]].mean(0)
    contour = ((pts[OUTER+INNER]-centre) @ rotation).ravel()
    # Sample only inside the inner lip boundary. Redness can also come from
    # gums or lips; this is an appearance signal, not a tongue detector.
    inside = np.zeros(12)
    gap = np.linalg.norm(pts[13]-pts[14])
    if gap >= 3 and base[0]>.035:
        top = pts[[81,13,311]]
        bottom = pts[[178,14,402]]
        xy = np.vstack([top+(bottom-top)*ratio for ratio in (.32,.68)])
        pixels = cv2.remap(frame,xy.astype(np.float32).reshape(2,3,2),None,
                           cv2.INTER_LINEAR).astype(float).reshape(6,3)
        b,g,r = pixels.T
        red = np.maximum(0,r-(g+b)*.5)/(r+g+b+25)
        light = pixels.mean(axis=1)/255.
        inside = np.r_[red,light]*min(1.,(gap-2)/4)
    return np.r_[base, contour, inside]


class Templates:
    def __init__(self,path=PATH):
        self.path = path
        self.data = json.loads(path.read_text("utf8")) if path.exists() else {}
        self.refresh()

    def refresh(self):
        self.labels = [w for w in WORDS if w in self.data]
        self.samples = np.asarray([self.data[w] for w in self.labels],dtype=np.float32)

    def save(self,word,sample):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.data[word] = np.round(sample,5).tolist()
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data),"utf8")
        tmp.replace(self.path)
        self.refresh()

    def compare(self,sample):
        # Allow small variations in articulation speed.
        distances = []
        for a,b in ((0,6),(6,86),(86,98)):
            diffs = []
            for shift in (-2,0,2):
                ref = self.samples[:,max(0,shift):32+min(0,shift),a:b]
                cur = sample[max(0,-shift):32-max(0,shift),a:b]
                diffs.append(np.mean((ref-cur)**2,axis=(1,2)))
            distances.append(.9*np.minimum.reduce(diffs) + .1*diffs[1])
        base,shape,colour = distances
        full = base + 2*shape
        return dict(zip(MODES,(base,full,full+.05*colour)))

    def predict(self,sample,strict=False):
        if len(self.labels)!=len(WORDS):
            return {}
        scores = self.compare(sample)
        result = {}
        for mode,values in scores.items():
            first,second = np.argsort(values)[:2]
            if strict and (values[first]>.012 or values[first]>=.70*values[second]):
                continue
            result[mode] = self.labels[first]
        return result


class Reading:
    def __init__(self,model):
        self.model = model
        self.report = model.path.with_name("passage-results.json")
        self.queue = [(1,w) for w in WORDS if w not in model.data]
        self.queue += [(0,w) for w in WORDS]
        self.results = {}
        if self.report.exists() and len(self.queue)==len(WORDS):
            saved = json.loads(self.report.read_text("utf8"))
            if len(saved)<len(WORDS):
                self.results = saved
                self.queue = [(0,w) for w in WORDS if w not in saved]
        self.note = ""

    def score(self,mode):
        return sum(r[mode]==w for w,r in self.results.items())

    def accept(self,sample):
        phase,word = self.queue[0]
        if phase:
            self.model.save(word,sample)
            self.note = f"Saved   {word}"
        else:
            guesses = self.model.predict(sample)
            self.results[word] = guesses
            tmp = self.report.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.results,indent=2),"utf8")
            tmp.replace(self.report)
            self.note = f"Expected   {word}      Model   {guesses['inside']}"
        self.queue.pop(0)

    def lines(self):
        phase,word = self.queue[0] if self.queue else (0,"")
        title = "TRAINING" if phase else "TEST"
        index = WORDS.index(word) if word else len(WORDS)-1
        rows = [f"   NonTouch    EN    {title}    {index+1}/{len(WORDS)}",""]
        for line in LINES:
            rows.append("   "+" ".join("["+t.upper()+"]" if t==TOKENS[index] else t
                                      for t in line.split()))
        return rows+["","      "+word.upper()]
