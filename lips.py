"""Camera-only visual speech. No audio, full frames or transcripts saved."""
from concurrent.futures import ThreadPoolExecutor
import json
from math import dist
from passage import Templates, mouth_features
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".venv"
PROFILE = ROOT / ".local" / "english-v1.json"
# Auto-AVSR 20words mean face (eye centres, nose base, mouth), in pixels.
REFERENCE = np.float32([[102.07,94.27],[156.36,93.58],[129.,135.90],[129.31,157.82]])


def extract(frame, pts, detected=None):
    eyes = [pts[[33,133]].mean(0), pts[[263,362]].mean(0)]
    scale = np.linalg.norm(eyes[1]-eyes[0])
    if scale < 32 or abs(pts[1,0]-np.mean(eyes, axis=0)[0]) > scale*.38:
        return None
    mouth = pts[[61,291,13,14]].mean(0)
    anchors = np.float32([*eyes, pts[2], mouth])
    if detected is not None and np.linalg.norm(detected[3]-mouth) < .45*scale:
        anchors = detected
        mouth = detected[3]
    # Keep only a grayscale mouth region for the temporal alignment pass.
    half = int(scale*1.05)
    x,y = mouth.astype(int) - half
    h,w = frame.shape[:2]
    if np.any(mouth < scale*.5) or np.any(mouth > np.array([w,h])-scale*.5):
        return None
    x2,y2 = min(w,x+2*half), min(h,y+2*half)
    x,y = max(0,x), max(0,y)
    patch = cv2.cvtColor(frame[y:y2,x:x2], cv2.COLOR_BGR2GRAY)
    features = np.array([np.linalg.norm(pts[a]-pts[b]) for a,b in
                         [(13,14),(61,291),(0,17),(82,87),(312,317),(78,308)]])/scale
    return anchors, patch, (x,y), mouth_features(frame,pts,features)


def align(records):
    points = np.array([r[0] for r in records])
    crops = []
    for i, (_,patch,origin,_) in enumerate(records):
        k = min(i, len(points)-1-i, 6)
        avg = points[i-k:i+k+1].mean(0)
        avg += (points[i]-avg).mean(0)
        transform = cv2.estimateAffinePartial2D(avg, REFERENCE, method=cv2.LMEDS)[0]
        if transform is None:
            raise ValueError("Üz aydın görünmür")
        transform[:,2] = 44 + transform[:,:2] @ (origin-avg[3])
        crops.append(cv2.warpAffine(patch, transform, (88,88)))
    return np.asarray(crops)


def decode(ids, tokens):
    prev = None
    pieces = []
    for idx in ids:
        if idx != prev and 0 < idx < len(tokens)-1 and tokens[idx] != "<unk>":
            pieces.append(tokens[idx])
        prev = idx
    return "".join(pieces).replace("▁"," ").strip().lower()


class English:
    def __init__(self, clip_model=False):
        self.session = None
        if clip_model == "grid":
            self.path = CACHE/"grid-adapter/english.onnx"
        else:
            self.path = CACHE/("clip-adapter/english.onnx" if clip_model else "lipread_ctc.int8.onnx")

    def read(self, crops):
        if self.session is None:
            import onnxruntime as ort
            opts = ort.SessionOptions()
            opts.intra_op_num_threads = 2
            opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
            self.tokens = json.loads((CACHE/"tokens.json").read_text("utf8"))
            self.session = ort.InferenceSession(str(self.path), opts,
                                                providers=["CPUExecutionProvider"])
        data = (crops.astype(np.float32)/255.-.421)/.165
        logs = self.session.run(["log_probs"], {"video":data[None,None]})[0]
        return decode(logs.argmax(-1), self.tokens)


def signature(features):
    # Drop isolated landmark jumps before measuring opening, spreading and rounding.
    padded = np.pad(features, ((1,1),(0,0)), mode="edge")
    clean = np.median([padded[:-2], padded[1:-1], padded[2:]], axis=0)
    smooth = cv2.GaussianBlur(clean, (1,5), 1)
    delta = smooth - np.median(smooth[:4], axis=0)
    jitter = np.median(np.linalg.norm(np.diff(features[:,:6],axis=0),axis=1))
    threshold = max(.013, min(.055, 2.2*jitter))
    strength = np.linalg.norm(delta[:,:6],axis=1)
    active = np.flatnonzero(strength > threshold)
    if len(active) < 3 or np.linalg.norm(np.ptp(smooth[:,:6],axis=0)) < threshold*1.3:
        raise ValueError("Hərəkət görünmədi")
    clip = delta[max(0,active[0]-2):active[-1]+3]
    return cv2.resize(clip, (clip.shape[1],32), interpolation=cv2.INTER_LINEAR)



WORDS = ("hello","yes","no","please","thanks")


class Phrases:
    """Personal RBF kernel ridge classifier. Fit again after each labelled example."""
    def __init__(self, path=PROFILE):
        self.path = path
        self.data = json.loads(path.read_text("utf8")) if path.exists() else {}
        self.fit()

    def next_word(self):
        return next((w for w in WORDS if len(self.data.get(w,[])) < 3), None)

    def save(self, word, sample):
        self.path.parent.mkdir(exist_ok=True)
        data = {**self.data, word:(self.data.get(word,[])+[sample.tolist()])[-12:]}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data),"utf8")
        tmp.replace(self.path)
        self.data = data
        self.fit()

    def fit(self):
        self.labels = [w for w in WORDS if len(self.data.get(w,[]))>=3]
        if len(self.labels)<2:
            return
        rows = [(i,x) for i,w in enumerate(self.labels) for x in self.data[w]]
        self.x = np.asarray([x for i,x in rows]).reshape(len(rows),-1)
        self.y = np.array([i for i,x in rows])
        d = np.mean((self.x[:,None]-self.x[None,:])**2,axis=2)
        self.width = max(.0001,np.median(d[self.y[:,None]!=self.y[None,:]]))
        kernel = np.exp(-d/self.width)
        self.weights = np.linalg.solve(kernel+.12*np.eye(len(rows)),np.eye(len(self.labels))[self.y])

    def match(self, sample):
        if len(self.labels)<2:
            return ""
        sim = np.exp(-np.mean((self.x-sample.ravel())**2,axis=1)/self.width)
        scores = sim @ self.weights
        best, second = np.argsort(scores)[-2:][::-1]
        if scores[best]<.45 or scores[best]-scores[second]<.22 or sim[self.y==best].max()<.45:
            return ""
        return self.labels[best]


def pose(hand):
    p = hand["lmList"]
    size = dist(p[0],p[9])
    if size < 25:
        return None
    up = [dist(p[i],p[0]) > dist(p[i-2],p[0])+.12*size for i in (8,12,16,20)]
    across = dist(p[4],p[17])/size
    thumb = across > 1.05 and dist(p[4],p[5]) > .44*size and dist(p[4],p[9]) > .70*size
    if thumb and up == [True,True,False,False]:
        return "three"
    if not any(up):
        if thumb:
            return "thumb"
        if across < .91 or dist(p[4],p[9]) < .55*size:
            return "fist"
    return None


def process_clip(samples, training, phrases, english, passage=None):
    times = np.array([t for t,r in samples])
    if len(times)<12 or np.diff(times).max()>.32:
        raise ValueError("Üz itdi, yenidən sına")
    grid = np.arange(times[0],times[-1],.04)
    indices = np.abs(grid[:,None]-times).argmin(1)
    records = [samples[i][1] for i in indices]
    features = np.array([r[3] for r in records])
    sample = signature(features)
    if training:
        return sample if training == "passage" else sample[:,:6]
    if len(grid)<75:
        if passage is not None and sample.shape[1]==98:
            word = passage.predict(sample,strict=True).get("inside")
            if word:
                return word
        personal = phrases.match(sample[:,:6])
        if personal:
            return personal
    return english.read(align(records))


class LipPanel:
    def __init__(self, clip_model=False, lang="en"):
        from interface import translator
        self.tr = translator(lang)
        import mediapipe as mp
        self.mesh = mp.solutions.face_mesh.FaceMesh(max_num_faces=1)
        self.blaze = mp.solutions.face_detection.FaceDetection(model_selection=0)
        self.faces = ThreadPoolExecutor(1)
        self.reader = ThreadPoolExecutor(1)
        self.english, self.phrases = English(clip_model), Phrases()
        self.passage = Templates()
        self.face_task = self.job = self.points = None
        self.last = -1
        self.held = None
        self.since = self.progress = 0
        self.released = True
        self.thumb_ready = False
        self.clear()

    def clear(self, message=""):
        self.samples = []
        self.action = self.pending = self.word = self.target = None
        self.message = message
        self.points = None
        self.expiry = self.last + 3
        self.held = None
        self.progress = 0
        if self.job:
            self.job.cancel()
            self.job = None
        if self.face_task:
            self.face_task.cancel()
            self.face_task = None

    def begin(self, now, focus, training):
        self.clear()
        self.released = False
        if not focus:
            return
        if training:
            self.word = self.phrases.next_word()
            if not self.word:
                self.clear("Məşq tamamlandı")
                return
        elif not self.english.path.exists():
            self.clear("setup_lips.py işə sal")
            return
        self.target, self.action = focus, "EN"
        self.start = now + (.95 if training else .45)
        self.end = self.start + (3.2 if training else 5.)
        self.motion = None
        self.retries = 0
        self.retry_reason = ''

    def gestures(self, hands, now, focus, kb):
        signs = [pose(h) for h in hands]
        sign = signs[0] if len(signs)==1 else "train" if signs==["three","three"] else None
        if sign != "thumb":
            self.thumb_ready = True
        if self.action and focus != self.target:
            self.clear()
            return True
        if not self.action:
            if sign not in ("three","train"):
                self.released = True
                sign = None
            elif not self.released:
                return True
        elif sign != "fist" and not (sign=="thumb" and self.thumb_ready and self.pending is not None):
            sign = None
        if self.held != sign:
            self.held, self.since = sign, now
        self.progress = 0
        if sign is None:
            return bool(self.action)
        duration = {"fist":.23,"thumb":.48,"three":.45,"train":.55}[sign]
        self.progress = min(1.,(now-self.since)/duration)
        if self.progress >= 1.:
            if sign == "fist":
                self.clear("Ləğv edildi")
            elif sign == "thumb":
                if self.word:
                    try:
                        self.phrases.save(self.word,self.pending)
                    except OSError:
                        self.clear("Saxlama xətası")
                        return True
                    self.begin(now,focus,True)
                else:
                    if kb is not None:
                        kb.type(self.pending+" ")
                    self.clear("Yazıldı" if kb is not None else "Sınaq")
            else:
                self.begin(now,focus,sign=="train")
        return True

    def detect(self, frame, now, recording):
        rgb = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
        result = self.mesh.process(rgb)
        if not result.multi_face_landmarks:
            return now,None,None
        points = np.float32([(p.x,p.y) for p in result.multi_face_landmarks[0].landmark])
        detected = None
        if recording and not self.word:
            faces = self.blaze.process(rgb).detections
            if faces:
                keys = faces[0].location_data.relative_keypoints
                detected = np.float32([(q.x*frame.shape[1],q.y*frame.shape[0]) for q in keys[:4]])
        record = extract(frame,points*frame.shape[1::-1],detected) if recording else None
        return now,points,record

    def tick(self, frame, now, focus):
        if not self.action:
            if now > self.expiry:
                self.message = ""
            return
        if self.target is not None and self.target != focus:
            self.clear()
            return
        if self.face_task and self.face_task.done():
            t,self.points,record = self.face_task.result()
            self.face_task = None
            # Include a short lead-in to capture speech begun during the cue.
            lead = .60 if self.word else .25
            if record and self.start-lead <= t <= self.end and not self.job:
                self.samples.append((t,record))
                if len(self.samples)>=6:
                    recent = np.array([r[3][:6] for _,r in self.samples[-6:]])
                    if np.linalg.norm(recent[:3].mean(0)-recent[3:].mean(0)) > .025:
                        self.motion = t
                    # Do not cut a training sample short while the user is getting ready.
                    if not self.word and self.motion and t-self.motion>.75 and t-self.start>1.45:
                        self.end = now
        capturing = self.action and not self.job and self.pending is None
        if not self.face_task and capturing and now < self.end:
            self.face_task = self.faces.submit(self.detect,frame,now,bool(capturing))
            self.last = now
        if self.job and self.job.done():
            try:
                self.pending = self.job.result()
                self.job = None
                if isinstance(self.pending,str) and not self.pending:
                    self.clear("Aydın olmadı, yenidən sına")
                else:
                    self.thumb_ready = False
                    self.message = (self.tr("Saxla?") + " " + self.word) if self.word else self.pending
            except ValueError as exc:
                if self.word and self.retries < 2:
                    attempts = self.retries + 1
                    self.begin(now,focus,True)
                    self.retries = attempts
                    self.retry_reason = str(exc)
                    self.start += .55
                    self.end += .55
                    self.message = self.retry_reason
                else:
                    self.clear(str(exc))
            except Exception:
                import traceback
                traceback.print_exc()
                self.clear("Model xətası")
        elif capturing:
            label = self.word or self.action
            if self.word:
                label += f" · {len(self.phrases.data.get(self.word,[]))+1}/3"
            if now < self.start:
                prefix = self.tr(self.retry_reason) + " · " + self.tr("Təkrar") if self.retry_reason else self.tr("Hazırlaş")
                self.message = prefix + " · " + label
            elif now < self.end:
                seen = self.motion is not None
                cue = self.tr("De") + (" ✓" if seen else "")
                self.message = f"{cue} · {label}   {self.end-now:.1f}"
            else:
                self.message = "Oxunur…"
                self.job = self.reader.submit(process_clip,self.samples,bool(self.word),
                                              self.phrases,self.english,self.passage)
                self.samples = []

    def close(self):
        self.faces.shutdown()
        self.mesh.close()
        self.blaze.close()
        self.reader.shutdown(cancel_futures=True)
