import tempfile, unittest
from pathlib import Path
import numpy as np
from read_train import Segment, Lesson, Phrases, ORDER


class Training(unittest.TestCase):
    def test_pause_and_motion(self):
        s = Segment()
        for i in range(75):
            self.assertIsNone(s.feed(i/25,np.zeros(6)))
        for i in range(75,118):
            f = np.zeros(6)
            if i<89:
                f[1]=.043
            sample=s.feed(i/25,f)
            if sample is not None:
                break
        self.assertIsNotNone(sample)
        self.assertEqual(sample.shape,(32,6))

    def test_resume_and_test_separate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Phrases(Path(d)/"train.json")
            def sample(w):
                x=np.zeros((32,6))
                x[5:20,ORDER.index(w)] = .2
                return x
            for _ in range(2):
                p.save("hello",sample("hello"))
            lesson=Lesson(p)
            self.assertEqual(len(lesson.queue),33)
            while lesson.queue:
                lesson.accept(sample(lesson.queue[0][1]))
            self.assertEqual(lesson.correct,5)
            self.assertEqual([len(v) for v in p.data.values()],[6]*5)

    def test_lost_face_discards_motion(self):
        s=Segment()
        for i in range(20):
            s.feed(i/25,np.zeros(6))
        s.feed(2,np.zeros(6))
        self.assertIsNone(s.rest)

    def test_repeat_errors_then_retest_all(self):
        import json
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as d:
            p=Phrases(Path(d)/"train.json")
            sample=np.zeros((32,6))
            for w in ORDER:
                for _ in range(6):
                    p.save(w,sample)
            lesson=Lesson(p)
            p.match=Mock(side_effect=["hello","","no","no","thanks"])
            for _ in ORDER:
                lesson.accept(sample)
            self.assertEqual([w for n,w in lesson.queue if n],["yes","please"]*2)
            lesson.accept(sample)
            resumed=Lesson(Phrases(p.path))
            self.assertEqual(lesson.queue,resumed.queue)
            resumed.profile.match=Mock(side_effect=ORDER)
            while resumed.queue:
                resumed.accept(sample)
            self.assertEqual(resumed.correct,5)
            report=json.loads(resumed.report.read_text())
            self.assertEqual(report["counts"],dict(hello=6,yes=8,please=8,no=6,thanks=6))
            self.assertIsNone(report["rounds"][0]["yes"])
            self.assertEqual(report["rounds"][0]["please"],"no")
            self.assertFalse(report["remaining"])
