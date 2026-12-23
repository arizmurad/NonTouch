import tempfile
import unittest
from unittest.mock import Mock
from pathlib import Path

import numpy as np

from test_control import hand
from lips import pose, LipPanel, Phrases, decode, signature, process_clip, align, REFERENCE


class LipTests(unittest.TestCase):
    def test_ctc(self):
        vocab = ["<blank>", "▁HI", "▁YOU", "<eos>"]
        self.assertEqual(decode([0,1,1,0,1,2,2,3],vocab), "hi hi you")

    def test_stationary(self):
        with self.assertRaises(ValueError):
            signature(np.zeros((60,6)))

    def test_lost(self):
        with self.assertRaises(ValueError):
            process_clip([], "EN", None,None)

    def test_centred(self):
        patch = np.zeros((200,200),np.uint8)
        patch[157:159,128:131] = 255
        crops = align([(REFERENCE,patch,(0,0),None)]*14)
        self.assertEqual(crops.shape, (14,88,88))
        self.assertGreater(crops[0,44,44],100)

    def test_phrase(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"data.json"
            phrases = Phrases(path)
            for index, word in enumerate(["hello","yes"]):
                raw = np.zeros((50,6))
                raw[10:25,0] = .15+index*.2
                for _ in range(3):
                    self.assertEqual(phrases.next_word(),word)
                    phrases.save(word,signature(raw))
            self.assertEqual(Phrases(path).match(signature(raw)), "yes")
            self.assertEqual(phrases.match(np.ones((32,6))*5),"")

    def preview(self):
        from interface import translator
        panel = LipPanel.__new__(LipPanel)
        panel.tr = translator('en')
        panel.target, panel.action, panel.pending = 5,"EN","good morning"
        panel.last = 0
        panel.held = panel.word = panel.job = panel.face_task = None
        panel.thumb_ready = panel.released = True
        return panel

    def test_focus(self):
        panel,kb = self.preview(),Mock()
        panel.gestures([hand(0)],0,7,kb)
        kb.type.assert_not_called()
        self.assertIsNone(panel.pending)

    def test_confirm_once(self):
        panel,kb = self.preview(),Mock()
        for t in (0,.25,.5,.9,1.5):
            panel.gestures([hand(0)],t,5,kb)
        kb.type.assert_called_once_with("good morning ")

    def test_fist_cancels_preview(self):
        panel,kb = self.preview(),Mock()
        fist = hand(0)
        fist["lmList"][4] = (320,270)
        self.assertEqual(pose(fist),"fist")
        panel.gestures([hand(0)],0,5,kb)
        for t in (.15,.5):
            panel.gestures([fist],t,5,kb)
        kb.type.assert_not_called()
        self.assertIsNone(panel.pending)

    def test_stable_three_only(self):
        panel = self.preview()
        panel.clear()
        panel.begin = Mock()
        panel.tick(None,0,5)
        for t in (0,.6):
            self.assertFalse(panel.gestures([hand(4)],t,5,None))
        v = hand(2)
        v["lmList"][4]=(320,255)
        self.assertIsNone(pose(v))
        for t in (.7,.9):
            self.assertTrue(panel.gestures([hand(2)],t,5,None))
        panel.begin.assert_not_called()
        panel.gestures([hand(2)],1.2,5,None)
        panel.begin.assert_called_once_with(1.2,5,False)

    def test_training_gate(self):
        panel = self.preview()
        panel.clear()
        panel.begin = Mock()
        for t in (0,.6):
            panel.gestures([hand(2),hand(2,side="Left")],t,5,None)
        panel.begin.assert_called_once_with(.6,5,True)

    def test_held_thumb_cannot_auto_confirm(self):
        panel,kb = self.preview(),Mock()
        panel.thumb_ready=False
        for t in (0,1,2):
            panel.gestures([hand(0)],t,5,kb)
        kb.type.assert_not_called()

    def test_training_round_trip(self):
        from lips import WORDS
        panel,kb = self.preview(),Mock()
        panel.clear()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"english.json"
            panel.phrases = Phrases(path)
            panel.begin(0,5,True)
            rng = np.random.default_rng(9)
            for i,word in enumerate(WORDS):
                for j in range(3):
                    self.assertEqual(panel.word,word)
                    seq = rng.normal(0,.001,(50,6))
                    seq[10:25,0] += .15
                    seq[10:25,i+1] += .2
                    samples = [(k*.04,(None,None,None,f)) for k,f in enumerate(seq)]
                    panel.pending = process_clip(samples,True,panel.phrases,None)
                    panel.gestures([],0,5,kb)
                    for t in (.1,.7):
                        panel.gestures([hand(0)],t,5,kb)
            self.assertIsNone(panel.action)
            kb.type.assert_not_called()
            trained = Phrases(path)
            self.assertEqual(len(trained.labels),5)
            for i,word in enumerate(WORDS):
                raw = np.zeros((50,6))
                raw[10:25,0] = .15
                raw[10:25,i+1] = .2
                self.assertEqual(trained.match(signature(raw)),word)

    def test_quiet_rounding_without_opening(self):
        for index in (0,1,5):
            raw = np.zeros((80,6))
            raw[8:20,index] = .026
            self.assertGreater(np.ptp(signature(raw)[:,index]),.02)

    def test_landmark_jitter_is_not_speech(self):
        raw = np.random.default_rng(11).normal(0,.002,(80,6))
        raw[21,0] += .3
        with self.assertRaises(ValueError):
            signature(raw)

    def test_retry_training_preserves_word_and_count(self):
        from concurrent.futures import Future
        panel = self.preview()
        panel.clear()
        with tempfile.TemporaryDirectory() as tmp:
            panel.phrases = Phrases(Path(tmp)/"test.json")
            panel.phrases.data = {"hello":[[],[]]}
            panel.begin(0,5,True)
            for t in (5,10,15):
                panel.job = Future()
                panel.job.set_exception(ValueError("no motion"))
                panel.tick(None,t,5)
                if t < 15:
                    self.assertEqual(panel.word,"hello")
                    self.assertGreater(panel.start,t)
                self.assertEqual(len(panel.phrases.data["hello"]),2)
            self.assertIsNone(panel.action)

    def test_training_keeps_early_movement(self):
        from concurrent.futures import Future
        panel = self.preview()
        panel.clear()
        with tempfile.TemporaryDirectory() as tmp:
            panel.phrases = Phrases(Path(tmp)/"test.json")
            panel.begin(0,5,True)
            panel.faces = Mock()
            for i in range(75):
                t = panel.start-.55+i*.04
                feature = np.zeros(6)
                if 5 <= i < 12:
                    feature[1] = .029
                panel.face_task = Future()
                panel.face_task.set_result((t,None,(None,None,None,feature)))
                panel.tick(None,t,5)
            self.assertGreater(panel.end,t)
            result = process_clip(panel.samples,True,panel.phrases,None)
            self.assertGreater(np.ptp(result[:,1]),.02)
