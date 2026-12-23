"""Independent, camera-only, paced reading practice for the personal EN profile."""
import ctypes
import msvcrt
import json
import sys
import time
from collections import deque
from pathlib import Path

import cv2
import numpy as np

from passage import Reading, Templates, MODES, WORDS
from interface import translator
from lips import Phrases, extract, process_clip

TEXT = ("Hello!", "Yes,", "please.", "No,", "thanks.")
ORDER = tuple(s.strip("!,.").lower() for s in TEXT)
STATUS = Path(__file__).parent / ".venv" / "reading.status"


class Segment:
    """Wait for rest, then capture a single mouth movement up to a pause."""
    def __init__(self):
        self.buf = deque()
        self.rest = self.onset = self.last_motion = self.changed = None
        self.hint = "Relax your lips"
        self.limit = .040

    def feed(self, t, f):
        measures = f[:6]
        if self.buf and t-self.buf[-1][0] > .25:
            self.__init__()
        self.buf.append((t, (None,None,None,f)))
        if self.rest is None:
            while self.buf and t-self.buf[0][0] > .65:
                self.buf.popleft()
            if len(self.buf)<6 or t-self.buf[0][0]<.40:
                return
            vals = np.stack([r[3][:6] for _,r in self.buf])
            if np.linalg.norm(np.ptp(vals,axis=0)) > .09:
                return
            self.rest = np.median(vals,axis=0)
            noise = np.median(np.linalg.norm(vals-self.rest,axis=1))
            self.limit = np.clip(noise*4,.031,.067)
            self.hint = "READ"
            return
        if self.onset is None:
            while len(self.buf)>1 and t-self.buf[0][0] > .42:
                self.buf.popleft()
            if np.linalg.norm(measures-self.rest) < self.limit:
                self.changed = None
                self.rest = .97*self.rest+.03*measures
                return
            if self.changed is None:
                self.changed = t
            if t-self.changed < .065:
                return
            self.onset = self.last_motion = t
            self.hint = "Reading...   Pause after the word"
        recent = [r[3][:6] for ts,r in self.buf if ts>=t-.19]
        if len(recent)>=3 and np.linalg.norm(recent[0]-np.mean(recent[-2:],axis=0)) > self.limit*.72:
            self.last_motion = t
        if t-self.onset>3.5:
            raise ValueError("Say it once and stop")
        if t-self.onset>.40 and t-self.last_motion>.42:
            if np.linalg.norm(measures-self.rest) > max(.10,self.limit*2.5):
                return
            return process_clip(list(self.buf),"passage" if len(f)>6 else True,None,None)


TARGET = 6
LIMIT = 12


class Lesson:
    def __init__(self, profile):
        self.profile = profile
        self.report = profile.path.with_name("reading-results.json")
        self.queue = [(n,w) for n in range(1,TARGET+1) for w in ORDER
                      if len(profile.data.get(w,[]))<n]
        self.queue += [(0,w) for w in ORDER]
        self.rounds = [{}]
        self.correct = self.tried = 0
        self.note = ""
        self.started = time.time_ns()
        if self.report.exists():
            previous = json.loads(self.report.read_text("utf8"))
            if previous.get("remaining") and previous["counts"] == self.counts():
                self.queue = [(n,w) for n,w in previous["remaining"]]
                self.rounds = previous["rounds"]
                self.started = previous["started"]
                self.update_score()

    def counts(self):
        return {w:len(self.profile.data.get(w,[])) for w in ORDER}

    def update_score(self):
        results = self.rounds[-1]
        self.tried = len(results)
        self.correct = sum(w==guess for w,guess in results.items())

    def checkpoint(self):
        self.report.parent.mkdir(parents=True,exist_ok=True)
        temp = self.report.with_suffix(".tmp")
        temp.write_text(json.dumps(dict(started=self.started, rounds=self.rounds,
                                        remaining=self.queue, counts=self.counts()),indent=2),"utf8")
        temp.replace(self.report)

    def accept(self, sample):
        n,word = self.queue[0]
        if n:
            self.profile.save(word,sample)
            self.note = f"Saved    {word}   {len(self.profile.data[word])} samples"
        else:
            guess = self.profile.match(sample)
            self.rounds[-1][word] = guess or None
            self.update_score()
            self.note = f"Expected   {word}     Model   {guess or 'unrecognized'}    {self.correct}/{self.tried}"
        self.queue.pop(0)
        if not self.queue and len(self.rounds)==1:
            missed = [w for w,g in self.rounds[0].items() if w!=g]
            counts = self.counts()
            extra = [(-i,w) for i in (1,2) for w in missed if counts[w]+i<=LIMIT]
            if extra:
                self.queue = extra + [(0,w) for w in ORDER]
                self.rounds.append({})
                self.update_score()
        self.checkpoint()


def short_lesson_lines(lesson):
    n,word = lesson.queue[0] if lesson.queue else (0,"")
    if n>0:
        stage = f"TRAINING   {n}/{TARGET}"
    elif n<0:
        stage = f"EXTRA TRAINING   {-n}/2"
    else:
        stage = f"TEST   {lesson.tried}/5"
    line = "  ".join("["+s.upper()+"]" if w==word else s for w,s in zip(ORDER,TEXT))
    return ["   NonTouch     /     EN     /     "+stage, "",
            "   "+line, "", "      "+word.upper()]


def screen(lesson, hint, seen, frames):
    header = lesson.lines() if isinstance(lesson, Reading) else short_lesson_lines(lesson)
    rows = ["", *header, "", "   "+hint, "", "   "+lesson.note, "",
            "   "+("Face visible" if seen else "No face · look at the camera")+f"     {frames:.0f} fps",
            "   SPACE  start / pause      R  retry word      ESC  exit"]
    sys.stdout.write("\x1b[H"+"".join(row+"\x1b[K\n" for row in rows))
    sys.stdout.flush()


def train():
    import mediapipe as mp
    passage = "--passage" in sys.argv
    lesson = Reading(Templates()) if passage else Lesson(Phrases())
    status = STATUS.with_name("passage.status") if passage else STATUS
    cap = cv2.VideoCapture(0,cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap.open(0)
    if not cap.isOpened():
        raise RuntimeError("Cannot open camera")
    paused = True
    segment = Segment()
    opened = None
    ready = last_draw = last_status = 0
    count = 0
    fps = 0
    start = time.monotonic()
    try:
        with mp.solutions.face_mesh.FaceMesh(max_num_faces=1) as mesh:
            while lesson.queue:
                if msvcrt.kbhit():
                    key = msvcrt.getwch().lower()
                    if key=="\x1b":
                        return
                    if key in (" ","r"):
                        if key==" ":
                            paused = not paused
                        segment = Segment()
                        ready = time.monotonic()+.45
                        opened = None
                ok,frame = cap.read()
                if not ok:
                    raise RuntimeError("No camera frame")
                result = mesh.process(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
                now = time.monotonic()
                count += 1
                if now-start>=1:
                    fps,count,start = count/(now-start),0,now
                data = None
                if result.multi_face_landmarks:
                    pts = np.float32([(p.x,p.y) for p in result.multi_face_landmarks[0].landmark])
                    data = extract(frame,pts*frame.shape[1::-1])
                if data is None:
                    opened = None
                    hint = "Face the camera"
                elif paused:
                    hint = "Hold your mouth open for 1 second or press SPACE to start"
                    if data[3][0] > .18:
                        if opened is None:
                            opened = now
                        if now-opened>=1:
                            paused = False
                            ready = now+.55
                            opened = None
                    else:
                        opened = None
                elif now<ready:
                    hint = "Get ready..."
                else:
                    try:
                        sample = segment.feed(now,data[3] if passage else data[3][:6])
                        if sample is not None:
                            lesson.accept(sample)
                            segment = Segment()
                            ready = now+.65
                    except ValueError as exc:
                        lesson.note = translator("en")(str(exc))+" · retry"
                        segment = Segment()
                        ready = now+.45
                    hint = segment.hint
                if now-last_draw>.09:
                    screen(lesson,hint,data is not None,fps)
                    last_draw = now
                if now-last_status>.8:
                    status.write_text(f"camera={bool(data)} paused={paused} fps={fps:.1f} remaining={len(lesson.queue)}")
                    last_status = now
    finally:
        cap.release()
        if passage:
            status.write_text("stopped" if lesson.queue else "complete " + str({m:lesson.score(m) for m in MODES}))
        else:
            status.write_text("stopped" if lesson.queue else f"complete {lesson.correct}/{lesson.tried}")
    if passage:
        print("\x1b[2J\x1b[H   Results")
        for label,m in zip(("6 distances","With lip contours","With mouth interior"),MODES):
            print(f"   {label:<24} {lesson.score(m)}/{len(WORDS)}")
        input("   Press Enter to close.")
        return
    print("\x1b[2J\x1b[H   Word            First test      Last test")
    for word in ORDER:
        guesses = [r[word] or "unrecognized" for r in lesson.rounds]
        print(f"   {word:<16}" + "".join(f"{g:<16}" for g in guesses))
    print(f"   Done. Separate test: {lesson.correct}/{lesson.tried} words recognized.")
    input("   Press Enter to close.")


if __name__ == "__main__":
    kernel = ctypes.windll.kernel32
    handle = kernel.GetStdHandle(-11)
    mode = ctypes.c_uint()
    kernel.GetConsoleMode(handle, ctypes.byref(mode))
    kernel.SetConsoleMode(handle,mode.value | 4)
    kernel.SetConsoleTitleW("NonTouch - Reading" if "--passage" in sys.argv else "NonTouch - English training")
    print("\x1b[2J\x1b[H   Opening camera...",flush=True)
    try:
        train()
    except Exception:
        import traceback
        traceback.print_exc()
        print("Training stopped. Check the corresponding log in .venv.")
        input("Enter")
