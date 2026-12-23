import unittest
from unittest.mock import Mock

from airkeys import Spelling
from control import Control, Motion
from dualkeys import CELLS, DualKeys, choose, locate_cell
from main import type_key
from test_control import hand


def centre(key):
    _,x,row,w=next(c for c in CELLS if c[0]==key)
    return x+w/2,row+.5


class DualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spelling=Spelling()

    def setUp(self):
        self.spelling.reset()
        self.c=Control()
        self.c.dual=DualKeys(Motion,self.spelling)
        self.p=self.c.dual.pointers
        self.now=0
        for i in range(14):
            self.step()
        self.assertEqual(self.c.mode,"keys")

    def step(self,left=4,right=4,x=180,y=440):
        hands=[]
        if left is not None:
            hands.append(hand(left,side="Left",x=x))
        if right is not None:
            hands.append(hand(right,x=y))
        self.now+=.05
        return self.c.update(hands,640,480,self.now)

    def test_layout(self):
        for cell in CELLS:
            key,x,row,w=cell
            self.assertEqual(locate_cell(x+w/2,row+.5),cell)
        for key in "qwertasdfgzxcvb":
            self.assertLess(centre(key)[0],7)
        for key in "yuiophjklnm":
            self.assertGreater(centre(key)[0],7)
        self.assertLess(centre("Boşluq")[0],7)
        self.assertGreater(centre("Sil")[0],7)

    def test_move_independently(self):
        right=self.p["Right"]
        x=right.x
        self.step(x=325)
        self.assertEqual(right.x,x)
        self.assertLess(self.p["Left"].x,7)
        self.step(x=330,y=340)
        self.assertGreaterEqual(right.x,7)

    def test_held_click_once_with_frozen_target(self):
        old=self.p["Left"].cell
        self.assertEqual(self.step(1,x=230),[])
        self.assertEqual(self.step(1,x=240),[("key",old[0])])
        self.assertEqual(self.step(1,x=260),[])
        self.assertEqual(self.p["Left"].cell,old)
        for _ in range(4):
            self.step(x=200)
        self.step(1,x=230)
        self.assertEqual(self.step(1,x=245),[("key",old[0])])

    def test_missing_hand_disarms(self):
        self.step(None)
        self.assertFalse(self.p["Left"].visible)
        self.assertEqual(self.step(1),[])
        self.assertEqual(self.step(1),[])

    def test_simultaneous_click_ignored(self):
        self.step(1,1)
        self.assertEqual(self.step(1,1),[])
        self.assertEqual(self.step(1,1),[])

    def test_close_guard(self):
        for _ in range(7):
            self.assertEqual(self.step(0,0),[])
        self.assertEqual(self.c.mode,"mouse")
        self.assertTrue(self.c.guard)

    def test_smart_edge_only(self):
        pred=self.spelling.predictor
        for key in "abcdefghijklmnopqrstuvwxyz":
            self.assertEqual(choose(*centre(key),"sala",pred)[0],key)
        m=next(c for c in CELLS if c[0]=="m")
        self.assertEqual(choose(m[1]-.06,5.5,"sala",pred)[0],"m")
        self.assertEqual(choose(m[1]-.06,5.5,"",pred)[0],"n")
        o=next(c for c in CELLS if c[0]=="o")
        self.assertEqual(choose(o[1]-.05,3.5,"hell",pred)[0],"o")
        self.assertEqual(choose(*centre("i"),"hell",pred)[0],"i")

    def test_smart_contact_not_repeated(self):
        for c in "sala":
            self.spelling.feed(c)
        cursor=self.p["Right"]
        cursor.x=next(c[1] for c in CELLS if c[0]=="m")-.07
        cursor.y=5.5
        self.step()
        self.assertTrue(cursor.smart)
        self.step(right=1)
        self.assertEqual(self.step(right=1),[("key","m")])
        self.assertEqual(self.step(right=1),[])

    def test_write_salam(self):
        kb=Mock()
        for key in "salam":
            x,y=centre(key)
            side="Left" if x<7 else "Right"
            self.p[side].x,self.p[side].y=x,y
            for _ in range(4):
                self.step()
            fingers=(1,4) if side=="Left" else (4,1)
            self.step(*fingers)
            event,=self.step(*fingers)
            type_key(kb,self.spelling,event[1])
        self.assertEqual("".join(c.args[0] for c in kb.type.call_args_list),"salam")


    def test_split_reachability(self):
        for key,x,row,w in CELLS:
            self.assertTrue(x+w<=7.0001 or x>=7)
        for start in (0,7):
            self.assertTrue(any(k=="#1" and start<=x<start+7 for k,x,_,_ in CELLS))
        self.assertTrue(any(k=="Sil" and x>=7 and row==6 for k,x,row,_ in CELLS))

    def test_hands_keep_sides_on_crossing(self):
        self.step(x=430,y=180)
        self.assertEqual(self.p["Left"].motion.raw[0],430)
        self.assertEqual(self.p["Right"].motion.raw[0],180)
        self.assertLess(self.p["Left"].x,7)
        self.assertGreaterEqual(self.p["Right"].x,7)

    def test_boundary_jitter_and_deliberate_switch(self):
        p=self.p["Right"]
        _,left,row,width=p.cell
        for delta in (.025,-.03,.035,-.01,.04):
            p.x=left+width+delta
            self.step()
            self.assertEqual(p.cell[0],"j")
            self.assertFalse(p.smart)
        p.x=left+width+.18
        self.step()
        self.assertEqual(p.cell[0],"k")
        p.y=row+1+.03
        self.step()
        self.assertEqual(p.cell[0],"k")
        p.y=row+1+.2
        self.step()
        self.assertNotEqual(p.cell[0],"k")

    def test_small_tremor_keeps_key(self):
        old=self.p["Right"].x
        for offset in [1,-1,2,-2,0]*3:
            self.step(y=440+offset)
        self.assertEqual(old,self.p["Right"].x)

    def test_english_completion_and_shortcut(self):
        for ch in "hell":
            self.spelling.feed(ch)
        self.assertIn("hello",self.spelling.options)
        self.c.ctrl=True
        p=self.p["Right"]
        p.x=next(c[1] for c in CELLS if c[0]=="o")-.04
        p.y=3.5
        self.step()
        self.assertEqual(p.cell[0],"i")
        self.step(right=1)
        self.assertEqual(self.step(right=1),[("key","Ctrl+I")])

    def gesture(self,h,dt=.033):
        self.now+=dt
        return self.c.update([hand(4,side="Left",x=180),h],640,480,self.now)

    def test_fast_press_two_camera_frames(self):
        self.assertEqual(self.gesture(hand(1,x=440)),[])
        self.assertEqual(self.gesture(hand(1,x=440)),[("key","j")])

    def test_late_pinky(self):
        h=hand(1,x=440)
        h["lmList"][20]=(536,140)
        self.assertEqual(self.gesture(h),[])
        self.assertEqual(self.gesture(h),[("key","j")])
        for _ in range(5):
            self.assertEqual(self.gesture(h),[])

    def test_v_or_single_bad_frame_does_not_click(self):
        for count in (2,2,2,4,4,1,4,4,4):
            self.assertEqual(self.gesture(hand(count,x=440)),[])

    def test_partial_frame_between_two_valid_frames(self):
        for count in (1,2):
            self.assertEqual(self.gesture(hand(count,x=440)),[])
        self.assertEqual(self.gesture(hand(1,x=440)),[("key","j")])

    def test_one_fist_never_clicks(self):
        for _ in range(8):
            self.assertEqual(self.gesture(hand(0,x=440)),[])

    def test_finger_lengths_help_when_tracker_delays(self):
        h=hand(4,x=440)
        for i in (12,16,20):
            x,_=h["lmList"][i]
            h["lmList"][i]=(x,217)
            h["lmList"][i-2]=(x,249)
        self.gesture(h)
        self.assertEqual(self.gesture(h),[("key","j")])
