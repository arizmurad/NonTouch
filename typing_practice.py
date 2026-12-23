"""Prompted local check. These are requested keys, not verified physical presses."""
import json
from interface import translator
from statistics import median
from pathlib import Path

REPORT = Path(__file__).parent/".local"/"air-practice.json"
PROMPTS = tuple("asdfghjkl") + ("Boşluq",) + tuple("qwertyuiopzxcvbnm") + ("Boşluq",None,None)


def personalize(records):
    # Prompt labels are weak supervision. Only learn a reach if the expected
    # finger was used, the sign is plausible and both classes are represented.
    groups = {s:[[],[]] for s in ("Left","Right","reach")}
    for record in records:
        word = record["prompt"]
        aim = record.get("aim")
        if not aim or not word or len(record["keys"]) != 1:
            continue
        side,j,dy,dx = aim
        columns = {"Left":("rfvtgb","edc","wsx","qaz"),
                   "Right":("ujmyhn","ik","ol","p")}
        if j==4 or word not in columns[side][j]:
            continue
        direction = -1 if word in "qwertyuiop" else 1 if word in "zxcvbnm" else 0
        if (not direction and abs(dy)<.18) or (.07<dy*direction<.6):
            groups[side][bool(direction)].append(abs(dy))
        if j==0:
            reach=word in "tgbyhn"
            if (not reach and abs(dx)<.20) or (reach and .08<dx<.6):
                groups["reach"][reach].append(max(0.,dx))
    result={}
    for key,(near,far) in groups.items():
        if min(len(near),len(far))>=2 and median(far)-median(near)>.07:
            result[key]=round(max(.12,min(.25,(median(far)+median(near))*.5)),4)
    return result


def write_json(path, data):
    path.parent.mkdir(exist_ok=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),"utf8")
    tmp.replace(path)


class Practice:
    def __init__(self,path=REPORT,lang='en'):
        self.tr = translator(lang)
        self.path = path
        self.records = []
        self.start = None
        self.got = []
        self.note = ""
        self.first = None

        self.aim = None

    def tick(self,now,calibrated,events,aim=None):
        i=len(self.records)
        if i==len(PROMPTS):
            return self.summary()
        if not calibrated:
            self.start=self.first=self.aim=None
            self.got=[]
            return ""
        if self.start is None:
            self.start=now
        elapsed=now-self.start
        expected=PROMPTS[i]
        self.got.extend(e[1] for e in events if isinstance(e,tuple) and e[0]=="key")
        if self.got and self.first is None:
            self.first=now
            self.aim=aim
        limit=5. if expected else 2.
        if elapsed>=limit or (expected and self.got and now-self.first>=.35):
            ok=self.got==([expected] if expected else [])
            self.records.append(dict(prompt=expected,keys=self.got,correct=ok,seconds=round(elapsed,2),aim=self.aim))
            self.note=self.tr("Düz") if ok else self.tr("Alındı")+" " + (", ".join(map(self.tr,self.got)) or "—")
            self.start=self.first=self.aim=None
            self.got=[]
            write_json(self.path.with_suffix(".partial.json"),self.records)
            if len(self.records)==len(PROMPTS):
                write_json(self.path,self.records)
                profile=personalize(self.records)
                if profile:
                    write_json(self.path.with_name("air-tuning.json"),profile)
                return self.summary()
            return self.note
        prompt=self.tr(expected or "Heç nə basma")
        return f"{i+1}/{len(PROMPTS)}    {prompt}    {max(0.,limit-elapsed):.1f} s     {self.note}"

    def summary(self):
        correct=sum(r["correct"] for r in self.records if r["prompt"])
        false=sum(not r["correct"] for r in self.records if not r["prompt"])
        return f"{self.tr('Düzgün')} {correct}/{len(PROMPTS)-2}    {self.tr('Boş sınaqda səhv')} {false}/2    {self.tr('F12 · çıxış')}"
