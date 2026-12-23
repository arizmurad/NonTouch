"""Local word suggestions for the displayed QWERTY layout."""
from bisect import bisect_left
from collections import defaultdict
from functools import lru_cache
from heapq import nlargest
from itertools import chain
from math import log1p
from pathlib import Path

import numpy as np

from qwerty import ROWS, keys

CENTERS = {k: (x+w/2, i+.5) for i in range(len(ROWS))
           for k, x, w in keys(i) if len(k) == 1 and k.isalpha()}
BASE = str.maketrans("əöüğçış", "eougcis")


def sample(points):
    p = np.asarray(points)
    lengths = np.r_[0., np.linalg.norm(np.diff(p, axis=0), axis=1).cumsum()]
    samples = np.linspace(0, lengths[-1], 24)
    return np.column_stack([np.interp(samples, lengths, axis) for axis in p.T]), lengths[-1]


@lru_cache(maxsize=16000)
def template(base):
    return sample([CENTERS[c] for c in base])


class Predictor:
    def __init__(self, words, language=None):
        self.freq = dict(words)
        for word in ("salam necəsən sağol təşəkkür bəli xeyr sabah".split() if language != "en" else ()):
            self.freq[word] = max(2000000, self.freq.get(word, 0))
        english=Path(__file__).parent/".local"/"en-common.txt"
        if language != "az" and english.exists():
            for rank,word in enumerate(english.read_text("utf8").splitlines(),1):
                if word.isascii() and word.isalpha():
                    self.freq[word]=max(self.freq.get(word,0),int(12_000_000/(rank+30)**.76))
        for word in ("hello world please thanks thank keyboard computer morning good".split() if language != "az" else ()):
            self.freq[word]=max(self.freq.get(word,0),500000)
        self.sorted_words = sorted(self.freq)
        self.routes = defaultdict(list)
        for word in self.sorted_words:
            base = word.translate(BASE)
            if 2 <= len(base) <= 24 and all(c in CENTERS for c in base):
                self.routes[base[0], base[-1]].append((word, base))

    @lru_cache(maxsize=128)
    def complete(self, prefix):
        if not prefix:
            return []
        start = bisect_left(self.sorted_words, prefix)
        end = bisect_left(self.sorted_words, prefix + chr(0x10ffff))
        return nlargest(3, (w for w in self.sorted_words[start:end] if w != prefix),
                        key=self.freq.get)

    @lru_cache(maxsize=512)
    def support(self,prefix):
        # Reward completed words and common continuations without scanning per frame.
        return max(3*self.freq.get(prefix,0),
                   max((self.freq[w] for w in self.complete(prefix)),default=0))

    def match(self, trace):
        path, length = sample(np.asarray(trace) * [15, len(ROWS)])
        if length < .9:
            return []
        # Consider a second letter near a key boundary.
        ends = []
        for point in (path[0], path[-1]):
            nearest = sorted((np.linalg.norm(point-p), k) for k, p in CENTERS.items())
            ends.append([key for d, key in nearest[:2] if d <= .95 and d <= nearest[0][0]+.37])
        candidates = []
        routes = (self.routes.get((a,b), ()) for a in ends[0] for b in ends[1])
        for word, base in chain.from_iterable(routes):
            model, size = template(base)
            delta = abs(length-size)
            if delta > max(3., length*.5):
                continue
            error = np.linalg.norm(path-model, axis=1).mean()
            if error < 1.4:
                score = error + .06*delta - .024*log1p(self.freq[word])
                candidates.append((score, word))
        return [word for _, word in sorted(candidates)[:3]]
