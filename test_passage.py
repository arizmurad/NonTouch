from pathlib import Path
import tempfile
import unittest
import numpy as np
from passage import Reading, Templates, WORDS, MODES, mouth_features
from read_train import Segment


class TestReading(unittest.TestCase):
    def test_interior(self):
        p=np.full((468,2),50.)
        p[[33,133],0]=20
        p[[362,263],0]=80
        p[[81,13,311],1]=44
        p[[178,14,402],1]=56
        frame=np.zeros((100,100,3),np.uint8)
        frame[:,:,2]=180
        f=mouth_features(frame,p,np.ones(6)*.2)
        self.assertEqual(f.shape,(98,))
        self.assertTrue(np.all(f[86:]>0))
        p[14]=p[13]
        self.assertFalse(mouth_features(frame,p,np.zeros(6))[86:].any())

    def test_segment(self):
        segment=Segment()
        for i in range(80):
            f=np.zeros(98)
            f[86:]=i%2
            if 20<=i<35:
                f[0]=.13
            sample=segment.feed(i/25,f)
            if sample is not None:
                break
        self.assertEqual(sample.shape,(32,98))

    def test_separate_readings(self):
        self.assertEqual(len(set(WORDS)),25)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"model.json"
            reading=Reading(Templates(path))
            def example(w):
                x=np.zeros((32,98))
                x[WORDS.index(w)+3,:]=1
                return x
            for w in WORDS:
                reading.accept(example(w))
            from contextlib import redirect_stdout
            from io import StringIO
            from read_train import screen
            output = StringIO()
            with redirect_stdout(output):
                screen(Reading(Templates(path)), "READ", True, 30)
            self.assertIn("TEST",output.getvalue())
            self.assertIn("1/25",output.getvalue())
            frozen=path.read_bytes()
            reading.accept(example(WORDS[0]))
            reading=Reading(Templates(path))
            self.assertEqual(len(reading.queue),24)
            for w in WORDS[1:]:
                reading.accept(example(w))
            self.assertEqual(frozen,path.read_bytes())
            for m in MODES:
                self.assertEqual(reading.score(m),25)
