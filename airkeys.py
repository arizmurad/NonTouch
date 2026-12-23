from pathlib import Path
from prediction import Predictor


def lowercase(word):
    return word.replace("İ", "i").replace("I", "ı").lower()


class Spelling:
    alphabet = "abcçdeəfgğhxıijkqlmnoöprsştuüvyzw"

    def __init__(self, language=None):
        self.lower = str.lower if language == "en" else lowercase
        if language == "en":
            self.alphabet = "abcdefghijklmnopqrstuvwxyz"
            self.predictor = Predictor({}, language)
            self.words = self.predictor.freq
            self.reset()
            return
        # Small hand-written starter list. No corpus counts are bundled.
        self.words = dict.fromkeys(
            "salam kitab kompüter yazı məktəb gün dost ev iş dünya gözəl gecə səhər".split(), 10000)
        path = Path(__file__).parent / ".local" / "az.tsv"
        for line in path.read_text(encoding="utf8").splitlines() if path.exists() else ():
            word, count = line.split()
            self.words[word] = int(count)
        self.predictor = Predictor(self.words, language)
        self.reset()

    def reset(self):
        self.word = self.choice = ""
        self.options = []

    def trace(self, path):
        if not self.word:
            self.options = self.predictor.match(path)

    def suggest(self, raw):
        w = self.lower(raw)
        if len(w) < 4 or len(w) > 25 or w in self.words or raw[1:] != self.lower(raw[1:]):
            return raw
        candidates = set()
        for i in range(len(w)+1):
            a, b = w[:i], w[i:]
            if b:
                candidates.add(a+b[1:])
                candidates.update(a+c+b[1:] for c in self.alphabet)
            if len(b) > 1:
                candidates.add(a+b[1]+b[0]+b[2:])
            candidates.update(a+c+b for c in self.alphabet)
        swaps = {w[:i]+w[i+1]+w[i]+w[i+2:] for i in range(len(w)-1)}
        matches = sorted(((self.words[c]*(8 if c in swaps else 1), c)
                          for c in candidates if c in self.words), reverse=True)
        if not matches or (len(matches) > 1 and matches[0][0] < 2*matches[1][0]):
            return raw
        result = matches[0][1]
        if raw[0].isupper():
            return ("İ" if self.lower is lowercase and result[0] == "i" else result[0].upper())+result[1:]
        return result

    def feed(self, key):
        if len(key) == 1 and key.isalpha():
            self.word += key
        elif key == "Sil" and self.word:
            self.word = self.word[:-1]
        else:
            result = []
            if self.word:
                result.append(self.choice if key == "Boşluq" else self.word)
            self.reset()
            if key != "Yaz":
                result.append(key)
            return result
        self.choice = self.suggest(self.word)
        self.options = [self.word + w[len(self.word):]
                        for w in self.predictor.complete(self.lower(self.word))]
        return []
