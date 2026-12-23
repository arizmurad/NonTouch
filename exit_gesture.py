"""Deliberate right-hand thumbs-down exit in mirrored camera coordinates."""
from math import dist


def thumbs_down(p):
    size = max(dist(p[0], p[9]), dist(p[5], p[17]))
    if size < 30:
        return False
    # The thumb extends below the fist. Image y increases downward.
    base, joint, tip = p[2:5]
    dy = tip[1] - base[1]
    if (dy < .48*size or abs(tip[0]-base[0]) > .8*dy
            or tip[1]-joint[1] < .14*size
            or tip[1]-max(p[i][1] for i in (5,9,13,17,8,12,16,20)) < .26*size):
        return False
    # Compare with each finger's middle joint even when the fist is sideways.
    return all(dist(p[i],p[0]) <= dist(p[i-2],p[0]) + .08*size
               for i in (8,12,16,20))


class ThumbsDownExit:
    def __init__(self):
        self.since = None
        self.last = None
        self.progress = 0.

    def update(self, hands, now):
        if len(hands) != 1 or hands[0]["type"] != "Right" or not thumbs_down(hands[0]["lmList"]):
            self.since = None
            self.progress = 0.
            return False
        if self.since is None or now - self.last > .25:
            self.since = now
        self.last = now
        self.progress = min(1., (now-self.since)/0.5)
        return self.progress >= 1.
