import unittest

from airkeys import Spelling
from interface import translator
from exit_gesture import ThumbsDownExit, thumbs_down
from test_control import hand


def pose():
    h = hand(0)
    p = h["lmList"]
    p[0] = (210,240)
    p[2],p[3],p[4] = (275,298),(278,337),(280,380)
    for j in range(4):
        y = 282-26*j
        p[5+4*j],p[6+4*j],p[8+4*j] = (305,y),(340,y),(289,y+5)
    return h


class ExitTests(unittest.TestCase):
    def test_hold(self):
        gesture = ThumbsDownExit()
        for i in range(5):
            self.assertFalse(gesture.update([pose()],i/10))
        self.assertFalse(gesture.update([pose()],.499))
        self.assertTrue(gesture.update([pose()],.5))
        self.assertEqual(gesture.progress,1)

    def test_reject_other_poses(self):
        for h in (hand(0),hand(1),hand(2),hand(4)):
            self.assertFalse(thumbs_down(h["lmList"]))
        for tip in ((280,125),(360,310),(280,322)):
            h = pose()
            h["lmList"][4] = tip
            self.assertFalse(thumbs_down(h["lmList"]))
        h = pose()
        h["lmList"][8] = (415,282)
        self.assertFalse(thumbs_down(h["lmList"]))

    def test_cancel(self):
        left = dict(pose(),type="Left")
        for cancel in ([],[left],[pose(),left],[hand(4)]):
            gesture = ThumbsDownExit()
            for i in range(5):
                gesture.update([pose()],i/10)
            self.assertGreater(gesture.progress,.6)
            self.assertFalse(gesture.update(cancel,.45))
            self.assertEqual(gesture.progress,0)
            self.assertFalse(gesture.update([pose()],.55))

    def test_camera_stall(self):
        gesture = ThumbsDownExit()
        gesture.update([pose()],0)
        self.assertFalse(gesture.update([pose()],1.5))
        self.assertEqual(gesture.progress,0)

    def test_language(self):
        en, az = Spelling("en"), Spelling("az")
        self.assertIn("hello", en.predictor.complete("hell"))
        self.assertNotIn("salam", en.predictor.freq)
        self.assertIn("salam", az.predictor.complete("sala"))
        self.assertEqual(en.lower("I"), "i")
        self.assertEqual(az.lower("I"), "ı")
        self.assertEqual(translator("en")("Boşluq"), "Space")
        self.assertEqual(translator("az")("Boşluq"), "Boşluq")
