"""Reproducible labelled synthetic trials. No webcam or OS key events."""
import argparse
import json
from collections import Counter
from math import sin, pi
from random import Random
from pathlib import Path

import numpy as np

from airtyping import AirTyping, MODEL, FEATURES, FINGERS

ROOT=Path(__file__).resolve().parent
# Expected labels are specified separately from runtime keyboard geometry.
LABELS={"Left":("rfv","edc","wsx","qaz","   "),
        "Right":("ujm","ik,","ol.","p;/","   ")}
KINDS=["tap"]*6+["hold","repeat","idle","jitter","group","spike","move"]


def trials(seed,people,extended=False):
    for person in range(people):
        rng=Random(seed+person)
        scale=rng.uniform(51,106)
        fps=rng.choice([20,24,25,30,35])
        noise=rng.uniform(.004,.024)
        if extended:
            fps=rng.choice([16,20,24,30,36,40])
            noise=rng.uniform(.005,.032)
            coupling=rng.uniform(.1,.42)
        home={s:[rng.uniform(-.47,-.20) for _ in FINGERS] for s in LABELS}
        for trial in range(39):
            kind=KINDS[trial%len(KINDS)]
            side=rng.choice(list(LABELS))
            j=rng.randrange(5)
            row=rng.choice([-1,0,0,1]) if j!=4 else 0
            reach= j==0 and rng.random()<.42
            inward=1 if side=="Left" else -1
            dx=inward*rng.uniform(.19,.45) if reach else rng.uniform(-.11,.11)
            dy=row*rng.uniform(.20,.43)
            key=(("tgb" if side=="Left" else "yhn") if reach else LABELS[side][j])[row+1]
            if key==" ": key="Boşluq"
            positive=kind in ("tap","repeat","hold")
            labels=[key]*(2 if kind=="repeat" else int(positive))
            depth=rng.uniform(.135,.38)
            duration=rng.uniform(.14,.31)
            if extended:
                depth=rng.uniform(.118,.40)
                duration=rng.uniform(.13,.30)
                dx=inward*rng.uniform(.16,.46) if reach else rng.uniform(-.135,.135)
                dy=row*rng.uniform(.16,.47)+rng.uniform(-.045,.045)
                drift=rng.uniform(-.065,.065)
                bend=rng.uniform(-.14,.14)
            if kind=="hold": duration=.56
            curves=[]
            for frame in range(int(2.08*fps)):
                t=frame/fps
                u=t-1.17
                if kind=="repeat" and u>.35: u-=.35
                pulse=sin(pi*u/duration)**.7 if 0<u<duration else 0.
                if kind=="hold": pulse=min(1.,pulse*2)
                aim=max(0.,min(1.,(t-.76)/.24))
                visible={}
                for s in LABELS:
                    direction=1 if s=="Right" else -1
                    x=(430 if s=="Right" else 210)+scale*rng.gauss(0,noise*.55)
                    y=230+scale*(rng.gauss(0,noise*.55)+(.018*sin(5*t)))
                    if side==s:
                        y+=scale*dy*aim
                        if kind=="move": y+=scale*.34*pulse
                    p=[(x,y+scale)]*21
                    depths={}
                    for k,tip in enumerate(FINGERS):
                        base=tip-3 if tip!=4 else 2
                        bx=x+direction*((k-1.5)/3 if k<4 else -.76)*scale
                        p[base]=(bx,y)
                        p[tip-2]=(bx,y)
                        change=0.
                        shift=0.
                        if s==side:
                            if j==k:
                                shift=dx*aim
                                if positive: change=depth*pulse
                                if kind=="jitter": change=.078*pulse
                                if kind=="spike" and frame==round(1.25*fps): change=.27
                            elif positive and k<4 and abs(j-k)==1:
                                change=(coupling if extended else .18)*depth*pulse
                            if kind=="group" and k<4:
                                change=.21*pulse
                        if extended and s==side:
                            if k==j and positive:
                                shift+=bend*pulse
                            change+=drift*aim*(.55 if k==4 else 1.)
                        depths[tip]=change+rng.gauss(0,noise*2)
                        p[tip]=(bx+scale*(shift+rng.gauss(0,noise)),
                                y+scale*(home[s][k]+change+rng.gauss(0,noise)))
                    visible[s]=(p,scale,depths)
                curves.append((t,visible,side,FINGERS[j],positive and pulse>.40))
            yield kind,labels,curves


def fit():
    features=[]
    targets=[]
    offsets=[]
    from statistics import median
    from itertools import chain
    for _,expected,frames in chain(trials(1000,28),trials(20000,280,True)):
        if expected and expected[0]!="Boşluq":
            from airtyping import frame_for
            side,tip=frames[0][2:4]
            j=FINGERS.index(tip)
            key=expected[0]
            home=[frame_for(h[side][0]) for t,h,*_ in frames if t<.6]
            aim=[frame_for(h[side][0]) for t,h,*_ in frames if 1.01<=t<1.17]
            scale=median(a[2] for a in home)
            def offset(index):
                return (median(a[index] for a in aim)-median(a[index] for a in home))/scale
            offsets.append((abs(offset(1)),key not in "asdfghjkl;",abs(offset(3+j)),key in "tgbyhn",j))
        engine=AirTyping(training=True)
        for t,hands,s,tip,press in frames:
            engine.update(hands,t)
            for ident,vector in engine.features.items():
                if vector[0]>.035 or (press and ident==(s,tip)):
                    features.append(vector)
                    targets.append(int(press and ident==(s,tip)))
    x=np.array(features)
    y=np.array(targets)
    mean,sd=x.mean(0),x.std(0)+1e-6
    design=np.column_stack([(x-mean)/sd,np.ones(len(x))])
    w=np.zeros(design.shape[1])
    # Regularized logistic regression with Newton updates.
    penalty=np.diag([4.]*len(FEATURES)+[0.])
    for _ in range(18):
        p=1/(1+np.exp(-np.clip(design@w,-40,40)))
        h=design.T@((p*(1-p))[:,None]*design)+penalty
        w-=np.linalg.solve(h,design.T@(p-y)+penalty@w)
    weights=w[:-1]/sd
    result=dict(features=FEATURES,weights=weights.tolist(),bias=float(w[-1]-mean@weights),
                source="synthetic",train_seeds=[[1000,1027],[20000,20279]],trials=308*39,
                frames_by_label=np.bincount(y).tolist())
    def boundary(examples):
        values,labels=map(np.asarray,zip(*examples))
        # Balanced error prevents the majority home position from dominating.
        def risk(t):
            return np.mean(values[labels]<t)+np.mean(values[~labels]>=t)
        return round(float(min(np.arange(.10,.28,.002),key=risk)),3)
    result["rows"]=boundary([(y,row) for y,row,_,_,_ in offsets])
    result["reach"]=boundary([(x,reach) for _,_,x,reach,j in offsets if j==0])
    MODEL.write_text(json.dumps(result,indent=2)+"\n","utf8")


def evaluate(seed,people,extended=False):
    from air_v1.airtyping import AirTyping as Previous
    counts={name:Counter() for name in ("v1","v2")}
    kinds=Counter()
    for kind,expected,frames in trials(seed,people,extended):
        kinds[kind]+=1
        old=Previous()
        new=AirTyping()
        before,after=[],[]
        for t,hands,*_ in frames:
            previous=old.update(hands,t)
            if previous: before.append(previous)
            key=new.update(hands,t)
            if key: after.append(key)
        for stat,got in zip(counts.values(),(before,after)):
            if expected:
                stat["typing_trials"]+=1
                stat["exact"]+=int(got==expected)
                stat["missed_all"]+=int(not got)
                stat["extra_keys"]+=max(0,len(got)-len(expected))
                stat["wrong_key"]+=int(any(k!=expected[0] for k in got))
                if kind in ("hold","repeat"):
                    stat[kind+"_correct"]+=int(got==expected)
            else:
                stat["negative_trials"]+=1
                stat["false_activation"]+=int(bool(got))
    return dict(seeds=[seed,seed+people-1],kinds=kinds,results=counts)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--fit",action="store_true")
    parser.add_argument("--test",action="store_true")
    args=parser.parse_args()
    if args.fit: fit()
    if args.test:
        report=dict(original=evaluate(9000,16),extended=evaluate(40000,32,True))
        (ROOT/"airtyping-test.json").write_text(json.dumps(report,indent=2)+"\n","utf8")
    else:
        report=evaluate(30000,12,True)
    print(json.dumps(report))
