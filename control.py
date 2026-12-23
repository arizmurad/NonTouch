from math import dist

from airtyping import AirTyping
from qwerty import EXTRA, SHIFTED, locate


def palm(points, side):
    # The input frame is mirrored, as expected by MediaPipe handedness.
    x, y = points[0]
    a, b = points[5], points[17]
    cross = (a[0]-x)*(b[1]-y) - (a[1]-y)*(b[0]-x)
    return cross * (1 if side == "Right" else -1) > .28*dist(points[0], points[9])**2


def follow(old,new):
    return tuple(a+.6*(b-a) for a,b in zip(old,new))


class Motion:
    """Relative fingertip motion, measured in palm lengths per second."""

    def __init__(self):
        self.gain = 1.
        self.last = None

    def start(self, tip, now):
        self.last = now
        self.raw = self.filtered = tip
        self.gain = 1.

    def step(self, tip, size, now):
        if self.last is None or not 0 < now-self.last < .18:
            self.start(tip, now)
            return (0., 0.)
        dt = max(1/90, now-self.last)
        self.last = now
        old = self.filtered
        distance = dist(old, tip)/size
        # Alternating landmark noise can look fast at high frame rates.
        # Boost only when the tip has also moved away from the filtered pose.
        speed = min(dist(tip, self.raw)/size, distance)/dt
        speed *= min(1., max(0., (distance-.025)/.035))
        self.raw = tip
        # Smoothstep keeps precise pointing at 1x and boosts an intentional sweep.
        t = min(1., max(0., (speed-1.05)/3.15))
        target = 1 + 2.6*t*t*(3-2*t)
        self.gain = min(target, self.gain + 50*dt)
        if distance <= .012:
            return (0., 0.)
        # Keep the anchor fixed inside the noise band so slow movement accumulates.
        alpha = min(1., .09 + ((distance-.012)/.066)**1.7)
        self.filtered = tuple(a + alpha*(b-a) for a,b in zip(old, tip))
        return tuple((b-a)*self.gain/(size*span)
                     for a,b,span in zip(old, self.filtered, (4.1, 3.1)))


class Control:
    TRACK_GRACE = .22

    def __init__(self, double_interval=.5, swipe=False):
        self.air = AirTyping()
        self.dual = None
        self.swipe = swipe
        self.air_hint = ""
        self.double_interval = double_interval
        self.cursor = (.5, .5)
        self.mode = "mouse"
        self.shift = False
        self.progress = 0
        self.caps = self.fn = self.ctrl = self.alt = False
        self.key_tip = None
        self.key_ready = False
        self.closing_empty = False
        self.trace = []
        self.close_since = None
        self.open_since = self.resume_since = None
        self.guard = True
        self.raised = False
        self.reset_mouse()

    def reset_mouse(self):
        self.last_seen = float("-inf")
        self.recovering = False
        self.curl_since = None
        self.contact = self.scroll = None
        self.click_until = float("-inf")
        self.last_down = float("-inf")
        self.double_click = False
        self.pressed = self.dragging = False
        self.motion = Motion()
        self.armed = False
        self.status = "Sağ ovucunu aç"

    def move(self, tip, size, now):
        delta = self.motion.step(tip, size, now)
        self.cursor = tuple(min(1., max(0., v+d)) for v,d in zip(self.cursor, delta))
        # Discard outward filter lag on a clamped axis. Keep smoothing along
        # the edge and let a reversal move inward on the very next frame.
        if 0. in self.cursor or 1. in self.cursor:
            self.motion.filtered = tuple(
                raw if (pos == 1. and raw > filtered) or (pos == 0. and raw < filtered)
                else filtered
                for pos,raw,filtered in zip(self.cursor,tip,self.motion.filtered))
        return [("move", self.cursor)]

    def pause(self):
        release = self.pressed
        self.reset_mouse()
        self.guard = True
        self.raised = False
        self.resume_since = None
        self.status = "Maus dayanıb"
        return ["up"] if release else []

    def label(self, key):
        if self.fn:
            key = EXTRA.get(key, key)
        if len(key) == 1:
            if key.isalpha() and self.shift != self.caps:
                return key.upper()
            if self.shift:
                return SHIFTED.get(key, key)
        return key

    def select(self, key):
        if key in ("Shift", "Caps", "Fn", "Ctrl", "Alt"):
            name = key.lower()
            setattr(self, name, not getattr(self, name))
            return []
        value = self.label(key)
        if (self.ctrl or self.alt) and (len(key) == 1 or key in ("Tab","Enter","Sil","←","→","↑","↓")):
            modifiers = [name for name in ("Ctrl","Alt","Shift") if getattr(self,name.lower())]
            value = "+".join(modifiers+[key.upper() if len(key)==1 else key])
        self.shift = self.ctrl = self.alt = self.fn = False
        return [("key", value)]

    def keyboard(self, visible, w, h, now):
        self.air_hint = ""
        if len(visible)==1 and self.air.home and now-self.air.last<.21:
            # A momentary occlusion must not switch to pinch or redefine home.
            self.air.previous.clear()
            self.air.strike = None
            self.air_hint = "Hər iki əli göstər"
            self.key_ready = False
            self.key_tip = None
            return []
        if len(visible)!=2:
            self.air.reset()
        if "Right" not in visible:
            self.trace.clear()
        fists = len(visible) == 2 and all(not any(v[2]) for v in visible.values())
        if not visible or fists:
            if self.dual:
                self.dual.clear()
            self.air.reset()
            if self.close_since is None or self.closing_empty != (not visible):
                self.close_since = now
                self.closing_empty = not visible
            self.progress = min(1., (now-self.close_since)/(.65 if not visible else .28))
            self.key_ready = False
            self.key_tip = None
            if self.progress >= 1.:
                self.mode = "mouse"
                self.shift = self.ctrl = self.alt = self.fn = self.caps = False
                self.close_since = self.open_since = None
                return self.pause()
            return []
        self.close_since = None
        if self.dual:
            hit=self.dual.update(visible,now,self.ctrl or self.alt or self.fn)
            return self.select(hit) if hit else []
        if len(visible)==2:
            self.key_tip = None
            self.key_ready = False
            self.trace.clear()
            # Extended fingers can point toward the camera in a typing pose.
            if any(sum(v[2])<2 for v in visible.values()):
                if self.air.home and now-self.air.last<.21:
                    self.air.previous.clear()
                    self.air.strike = None
                else:
                    self.air.reset()
                self.air_hint = "İki əlin barmaqlarını rahat aç"
                return []
            if not self.air.home and any(
                sum(p[9][1]-p[i][1] for i in (8,12,16,20))/4 > .92*dist(p[5],p[17])
                for p,*_ in visible.values()
            ):
                self.air.reset()
                self.air_hint = "Biləkləri əy, barmaqları kameraya tərəf uzat"
                return []
            hit = self.air.update(visible,now)
            self.progress = self.air.progress
            self.air_hint = ("Sıra üçün bir əli qaldır və ya endir    G və H üçün işarət barmağını ortaya uzat"
                             if self.air.home else "Əlləri yazı pozasında sabit saxla")
            return self.select(hit) if hit else []
        hand = visible.get("Right")
        if not hand:
            self.key_ready = False
            self.key_tip = None
            return []
        p, size, up, gap = hand
        point = tuple(max(0., min(.999, (a-.17)/.66)) for a in (p[8][0]/w,p[8][1]/h))
        drawing = self.swipe and up == [True, True, False, False] and gap > .48
        if self.trace and not drawing:
            path, self.trace = self.trace, []
            self.key_ready = False
            if up == [True, False, False, False] and gap > .48 and len(path) >= 4:
                return [("trace", tuple(path))]
            return []
        if drawing and not (self.ctrl or self.alt or self.fn):
            start = locate(*point)
            if self.trace or (len(start) == 1 and start.isalpha()):
                self.key_ready = False
                self.key_tip = point
                if not self.trace or dist(point, self.trace[-1]) > .012:
                    self.trace.append(point)
                if len(self.trace) > 300:
                    self.trace.clear()
                return []
        if not any(up) and dist(p[8],p[0]) < .9*size:
            self.key_ready = False
        if gap < .285 and self.key_ready and self.key_tip:
            self.key_ready = False
            return self.select(locate(*self.key_tip))
        if gap > .48 and up[0] and not all(up):
            self.key_tip = point if self.key_tip is None else follow(self.key_tip,point)
            self.key_ready = True
        elif gap > .48:
            self.key_ready = False
        return []

    def update(self, hands, w, h, now):
        visible = {}
        if len(hands) == 2:
            hands = sorted(hands, key=lambda v: v["lmList"][9][0])
        for n, hand in enumerate(hands):
            side = ("Left", "Right")[n] if len(hands) == 2 else hand["type"]
            if self.dual and self.mode=="keys" and len(hands)==2 and hands[0]["type"]!=hands[1]["type"]:
                side=hand["type"]
            p = hand["lmList"]
            size = dist(p[0], p[9])
            if self.mode=="keys" and len(hands)==2:
                size = max(size,dist(p[5],p[17]))
            if size < 25:
                continue
            up = [dist(p[i], p[0]) > dist(p[i-2], p[0]) + .12*size
                  for i in (8, 12, 16, 20)]
            if not self.dual and self.mode=="keys" and len(hands)==2 and hand.get("world"):
                world = hand["world"]
                span = dist(world[0],world[9])
                if span > .001:
                    up = [dist(world[i],world[0]) > dist(world[i-2],world[0])+.045*span
                          for i in (8,12,16,20)]
            gap = dist(p[4], p[8])/size
            visible[side] = (p, size, up, gap)

        self.progress = 0
        right = visible.get("Right") if len(hands) == 1 else None
        if self.mode == "keys":
            return self.keyboard(visible,w,h,now)
        if len(hands) >= 2:
            self.mode = "mouse"
            release = self.pause()
            if len(visible) == 2 and all(all(v[2]) and v[3] > .45 for v in visible.values()):
                if self.open_since is None:
                    self.open_since = now
                self.progress = min(1., (now-self.open_since)/.35)
                if self.progress >= 1:
                    self.mode = "keys"
                    self.key_tip = None
                    self.key_ready = False
                    self.open_since = None
            else:
                self.open_since = None
            return release
        self.open_since = None
        if not right:
            # A lost frame or a flipped label must never drive the pointer.
            if (self.raised and not self.pressed
                    and now - self.last_seen <= self.TRACK_GRACE):
                self.recovering = True
                self.contact = self.scroll = None
                self.armed = self.double_click = False
                self.click_until = float("-inf")
                self.status = "Sağ əli axtarıram"
                return []
            return self.pause()
        # At the bottom of the camera view the palm can leave before the
        # pointing fingertip. Continue an existing, uninterrupted track only.
        if right[0][9][1] > .93*h:
            if (self.guard or self.recovering or now-self.last_seen >= .18
                    or right[0][8][1] >= .90*h):
                return self.pause()

        if self.guard:
            release = self.pressed
            self.reset_mouse()
            self.status = "Maus dayanıb"
            p, size, up, gap = right
            if (all(up) and palm(p, "Right") and p[9][1] < .76*h
                    and gap > .55 and dist(p[4], p[9]) > .55*size):
                if self.resume_since is None:
                    self.resume_since = now
                self.progress = min(1, (now-self.resume_since)/.25)
                if self.progress >= 1:
                    self.guard = False
                    self.raised = True
                    self.last_seen, self.last_palm = now, p[9]
                    self.index_rest = dist(p[8], p[5])/size
                    self.finger_rest = [dist(p[i],p[0])/size for i in (12,16)]
                    self.thumb_rest = dist(p[4], p[9])/size
                    self.thumb_length = dist(p[4], p[2])/size
                    self.motion.start(p[8], now)
                    self.armed = True
                    self.status = "İzləyir"
                    return [("move", self.cursor)]
            else:
                self.resume_since = None
            return ["up"] if release else []

        if not self.raised:
            return self.pause()

        p, size, up, _ = right
        tip = p[8]
        if not any(up):
            return self.pause()

        # Bends shorten the projected finger relative to its calibrated reach.
        index = dist(tip, p[5])/size / max(.25, self.index_rest)
        thumb = dist(p[4], p[9])/size / max(.25, self.thumb_rest)
        if self.thumb_length > .45:
            thumb = min(thumb, dist(p[4], p[2])/size/self.thumb_length)
        neutral = all(up) and index > .85 and thumb > .78
        if not neutral or self.recovering:
            self.curl_since = None
        if self.recovering:
            if now - self.last_seen > self.TRACK_GRACE or dist(self.last_palm, p[9]) > .85*size:
                return self.pause()
            if not neutral:
                self.status = "Sağ ovucunu aç"
                return []
            # Discard displacement accumulated while tracking was uncertain.
            self.motion.start(tip, now)
            self.recovering = False
            self.armed = True
            self.status = "İzləyir"
            self.last_seen, self.last_palm = now, p[9]
            return []
        self.last_seen, self.last_palm = now, p[9]
        # Keep the pointing finger straight. Ignore intermediate shapes
        # during closure/reopening so a click cannot scroll or move the cursor.
        closed = (up == [True, False, False, False] and index > .72
                  and dist(p[4], p[9]) >= .72*size)
        # A quick repeat often leaves the little finger bent between taps.
        reopened = (now <= self.click_until and up[0] and sum(up[1:]) >= 2
                    and index > .80 and thumb > .78)
        if reopened:
            self.armed = True
        if self.contact == "left":
            if not closed:
                release = self.pressed
                self.pressed = self.dragging = False
                self.contact = None
                self.armed = neutral or reopened
                self.motion.start(tip, now)
                return ["up"] if release else []
            elapsed = now-self.started
            # Still require a second closed frame, even near the OS deadline.
            if not self.pressed and elapsed > .18:
                self.contact = None
                self.armed = False
                return []
            delay = .014 if now <= self.click_until else .022
            if not self.pressed and elapsed >= delay:
                self.pressed = True
                self.last_down = now
                # Windows receives exactly two down/up pairs, never a third click.
                self.double_click = now <= self.click_until
                self.click_until = float("-inf") if self.double_click else now+self.double_interval
                self.status = "İkiqat klik" if self.double_click else "Sol klik"
                return ["down"]
            if elapsed >= .42:
                if not self.dragging:
                    self.dragging = True
                    self.click_until = float("-inf")
                    self.status = "Sürüklə"
                    self.motion.start(tip, now)
                return self.move(tip, size, now)
            return []

        if not all(up[1:]):
            self.motion.last = None
            self.contact = None
            if closed and self.armed:
                # Reject a brief tracking bounce until the fingers reopen.
                if now - self.last_down < .09:
                    self.armed = False
                    return []
                self.contact = "left"
                self.started = now
                self.status = "Üç barmaq · sol klik"
            elif up == [True, True, False, False] and dist(tip, p[12]) > .4*size:
                self.status = "V · sürüşdür"
                y = tip[1]/h
                if self.scroll is None:
                    self.scroll = y
                steps = int((self.scroll-y)/.065)
                if steps:
                    self.armed = False
                    self.click_until = float("-inf")
                    self.scroll -= steps*.065
                    return [("scroll", steps)]
                return []
            self.scroll = None
            return []
        self.scroll = None

        if self.contact == "right":
            if neutral:
                self.contact = None
                self.motion.start(tip, now)
                if .045 <= now-self.started <= .85:
                    return ["right"]
            elif index < .68:
                self.armed = False
                self.contact = None
            return []

        if neutral:
            # The index may shift before the tracker classifies a curl.
            reach = [dist(p[i],p[0])/size for i in (12,16)]
            if all(v < .87*r for v,r in zip(reach,self.finger_rest)):
                if self.curl_since is None:
                    self.curl_since = now
                if now-self.curl_since < .10:
                    self.motion.last = None
                    return []
                # Sustained tilt with all fingers up is a new resting pose.
                self.finger_rest = reach
            self.curl_since = None
            self.finger_rest = [.94*r+.06*v for v,r in zip(reach,self.finger_rest)]
            self.armed = True
            self.status = "İzləyir"
            # Ignore small fingertip shifts while reopening for a second click.
            if now <= self.click_until:
                if dist(self.motion.raw, tip) <= .24*size:
                    return []
                self.click_until = float("-inf")
            return self.move(tip, size, now)
        if self.armed and thumb < .58 and index > .83 and up[0]:
            self.click_until = float("-inf")
            self.contact = "right"
            self.started = now
            self.status = "Baş · sağ"
        return []
