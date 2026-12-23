import unittest
from radar import tracking, GREEN, AMBER, RED
from test_control import hand


class TestRadar(unittest.TestCase):
    def test_absent(self):
        self.assertEqual(tracking([],640,480)[1], RED)

    def test_visible(self):
        self.assertEqual(tracking([hand(4)],640,480), ("Sağ əl görünür",GREEN))
        self.assertEqual(tracking([hand(4,side="Left"), hand(4)],640,480)[1], GREEN)

    def test_edge(self):
        for point in [(2,240),(638,240),(320,15),(320,490)]:
            h = hand(4)
            h["lmList"][8] = point
            self.assertEqual(tracking([hand(4),h],640,480)[1], AMBER)
