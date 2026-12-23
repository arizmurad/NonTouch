import unittest
from statistics import pstdev
from airkeys import Spelling
from control import Control, Motion
from qwerty import ROWS, WIDTHS, keys, locate


def hand(n=1, pinch=False, side="Right", x=320):
    sign = 1 if side == "Right" else -1
    p = [(x, 340)]*21
    p[5], p[9], p[17] = (x-30*sign, 245), (x, 240), (x+48*sign, 255)
    for i in range(4):
        p[6+i*4] = (x+i*32*sign, 200)
        p[8+i*4] = (x+i*32*sign, 140 if i < n else 270)
    p[4] = (x-5, 140) if pinch else (x-90*sign, 230)
    return {"type": side, "lmList": p}


class Gestures(unittest.TestCase):
    def setUp(self):
        self.c = Control()

    def step(self, *hands, t=0):
        return self.c.update(hands, 640, 480, t)

    def activate(self):
        self.assertEqual(self.step(hand(4), t=0), [])
        self.assertEqual(self.step(hand(4), t=.3), [("move", (.5,.5))])

    def bend(self, finger=8, x=320):
        h = hand(4, x=x)
        h["lmList"][finger] = (x, 217) if finger == 8 else (x-20, 250)
        return h

    def test_right_hand_only(self):
        for t in (0, .4, .8):
            self.assertEqual(self.step(hand(4, side="Left"), t=t), [])
        self.assertFalse(self.c.raised)

    def test_point_does_not_activate(self):
        self.step(hand())
        self.assertEqual(self.step(hand(), t=.4), [])

    def test_short_dropout_reanchors_without_jump(self):
        self.activate()
        self.assertEqual(self.step(t=.35), [])
        self.assertEqual(self.step(hand(4,x=360),t=.43), [])
        self.assertFalse(self.c.guard)
        self.assertEqual(self.c.cursor, (.5,.5))
        self.assertGreater(self.step(hand(4,x=370),t=.48)[0][1][0], .5)

    def test_wrong_label_never_moves_mouse(self):
        self.activate()
        self.assertEqual(self.step(hand(4,side="Left",x=380),t=.34), [])
        self.step(hand(4),t=.4)
        self.assertTrue(self.c.raised)
        self.assertEqual(self.c.cursor, (.5,.5))

    def test_dropout_cancels_pending_click(self):
        self.activate()
        self.step(hand(1),t=.34)
        self.step(t=.38)
        for t in (.43,.49,.54):
            self.assertEqual(self.step(hand(1),t=t), [])
        self.assertFalse(self.c.pressed)

    def test_long_or_distant_return_needs_activation(self):
        for t,x in ((.65,320),(.42,530)):
            self.c = Control()
            self.activate()
            self.step(t=.35)
            self.assertEqual(self.step(hand(4,x=x),t=t), [])
            self.assertTrue(self.c.guard)

    def test_missing_frames_expire_and_fist_still_pauses(self):
        for pose,t in (([],.55),([hand(0)],.4)):
            self.c = Control()
            self.activate()
            self.step(t=.35)
            self.assertTrue(self.c.recovering)
            self.assertEqual(self.step(*pose,t=t), [])
            self.assertTrue(self.c.guard)
            self.assertFalse(self.c.recovering)

    def test_lower(self):
        self.activate()
        low = hand(4)
        low["lmList"] = [(x,y+220) for x,y in low["lmList"]]
        self.assertEqual(self.step(low, t=.5), [])
        self.assertTrue(self.c.guard)

    def test_low_open_hand_can_follow_taskbar_and_return(self):
        self.activate()
        for i,dy in enumerate(range(10,231,10)):
            h=hand(4)
            h["lmList"]=[(x,y+dy) for x,y in h["lmList"]]
            self.assertEqual(self.step(h,t=.33+i*.03),[("move",self.c.cursor)])
        self.assertEqual(self.c.cursor[1],1)
        for dx in (5,10,15):
            h=hand(4,x=320+dx)
            h["lmList"]=[(x,y+230) for x,y in h["lmList"]]
            self.step(h,t=1.+dx*.01)
        self.assertGreater(self.c.cursor[0],.5)
        h["lmList"]=[(x,y-6) for x,y in h["lmList"]]
        self.step(h,t=1.19)
        self.assertLess(self.c.cursor[1],1)
        self.assertFalse(self.c.guard)

    def test_lower_beyond_visible_tip_still_pauses(self):
        self.activate()
        for i,dy in enumerate(range(10,301,10)):
            h=hand(4)
            h["lmList"]=[(x,y+dy) for x,y in h["lmList"]]
            self.step(h,t=.33+i*.03)
        self.assertTrue(self.c.guard)

    def test_bottom_slow_reverse(self):
        self.activate()
        self.c.cursor=(.5,1.)
        for i,dy in enumerate((2,4,6,8,10,7)):
            h=hand(4)
            h["lmList"]=[(x,y+dy) for x,y in h["lmList"]]
            self.step(h,t=.34+.04*i)
        self.assertLess(self.c.cursor[1],1)

    def test_tip_not_palm(self):
        self.activate()
        h = hand(4)
        h["lmList"][8] = (365,140)
        x,y = self.step(h,t=.4)[0][1]
        self.assertGreater(x,.5)
        self.assertEqual(y,.5)

    def test_fist(self):
        self.activate()
        self.assertEqual(self.step(hand(0),t=.4), [])
        self.assertFalse(self.c.raised)
        self.assertEqual(self.step(hand(),t=.6), [])
        self.assertEqual(self.step(hand(4),t=.8), [])
        self.assertEqual(self.step(hand(4),t=1.1)[0][0], "move")

    def test_fist_cancel(self):
        self.activate()
        self.assertEqual(self.step(hand(1), t=.4), [])
        self.assertEqual(self.step(hand(0), t=.5), [])
        self.assertEqual(self.step(hand(4), t=.6), [])

    def test_click(self):
        self.activate()
        self.assertEqual(self.step(hand(1,x=347),t=.4), [])
        self.assertEqual(self.step(hand(1,x=350),t=.48), ["down"])
        self.assertEqual(self.step(hand(1,x=344),t=.52), [])
        self.assertEqual(self.step(hand(4),t=.55), ["up"])
        self.assertEqual(self.step(hand(4),t=.6), [])
        self.assertEqual(self.step(hand(4),t=1)[0][0], "move")

    def test_double_click(self):
        self.activate()
        events = []
        for t, n, x in [(.4,1,322), (.44,1,322), (.51,4,325), (.55,4,328),
                        (.62,1,329), (.66,1,330), (.73,4,324)]:
            events.extend(self.step(hand(n,x=x), t=t))
        self.assertEqual(events, ["down", "up", "down", "up"])
        self.assertTrue(self.c.double_click)
        self.assertFalse(self.c.pressed)

    def test_double_click_partial_reopen(self):
        self.activate()
        events = []
        for t,n in [(.4,1),(.44,1),(.5,2),(.55,3),(.62,1),(.64,1),(.7,4)]:
            events.extend(self.step(hand(n), t=t))
        self.assertEqual(events, ["down", "up", "down", "up"])
        self.assertTrue(self.c.double_click)

    def test_double_click_reopening_drift(self):
        self.activate()
        events = []
        for t,n,x in [(.4,1,320),(.44,1,320),(.5,4,320),(.56,4,341),
                      (.64,1,341),(.68,1,341),(.75,4,341)]:
            events.extend(self.step(hand(n,x=x), t=t))
        self.assertEqual(events, ["down", "up", "down", "up"])
        self.assertTrue(self.c.double_click)

    def test_click_reopen_noise(self):
        self.activate()
        events = []
        for t,n in [(.4,1),(.44,1),(.46,3),(.48,1),(.52,1),(.6,1),(.65,4)]:
            events.extend(self.step(hand(n), t=t))
        self.assertEqual(events, ["down", "up"])

    def test_second_click_requires_two_closed_frames(self):
        self.activate()
        events = []
        for t,n in [(.4,1),(.44,1),(.51,4),(.62,1),(.68,4)]:
            events.extend(self.step(hand(n), t=t))
        self.assertEqual(events, ["down", "up"])

    def test_two_slow_clicks(self):
        self.c = Control(double_interval=.25)
        self.activate()
        for start in (.4, .75):
            self.step(hand(1),t=start)
            self.assertEqual(self.step(hand(1),t=start+.04), ["down"])
            self.assertFalse(self.c.double_click)
            self.assertEqual(self.step(hand(4),t=start+.1), ["up"])

    def test_click_new_target(self):
        self.activate()
        self.step(hand(1),t=.4)
        self.step(hand(1),t=.45)
        self.step(hand(4),t=.5)
        self.assertEqual(self.step(hand(4,x=390),t=.55)[0][0], "move")
        self.step(hand(1,x=390),t=.6)
        self.assertEqual(self.step(hand(1,x=390),t=.65), ["down"])
        self.assertFalse(self.c.double_click)

    def test_index_bend_disabled(self):
        self.activate()
        self.assertEqual(self.step(self.bend(),t=.4), [])
        self.assertEqual(self.step(self.bend(),t=.6), [])
        self.assertEqual(self.step(hand(4),t=.7)[0][0], "move")

    def test_partial_closure(self):
        self.activate()
        self.assertEqual(self.step(hand(3),t=.4), [])
        self.assertEqual(self.step(hand(2),t=.43), [])
        self.assertEqual(self.step(hand(1),t=.46), [])
        self.assertEqual(self.step(hand(1),t=.54), ["down"])
        self.assertEqual(self.step(hand(2),t=.6), ["up"])
        self.assertEqual(self.step(hand(1),t=.7), [])
        self.assertEqual(self.step(hand(1),t=.8), [])

    def test_pre_drag_loss(self):
        self.activate()
        self.step(hand(1),t=.4)
        self.assertEqual(self.step(hand(1),t=.5), ["down"])
        self.assertEqual(self.step(t=.55), ["up"])

    def test_right(self):
        self.activate()
        self.assertEqual(self.step(self.bend(4),t=.4), [])
        self.assertEqual(self.step(self.bend(4),t=.5), [])
        self.assertEqual(self.step(hand(4),t=.55), ["right"])

    def test_both_bends_cancel(self):
        self.activate()
        h = self.bend()
        h["lmList"][4] = (300,250)
        self.assertEqual(self.step(h,t=.4), [])
        self.assertEqual(self.step(hand(4),t=.5)[0][0], "move")

    def test_thumb_press_toward_camera(self):
        h = hand(4)
        h["lmList"][2] = (265,300)
        self.step(h)
        self.step(h,t=.3)
        h["lmList"][4] = (258,278)
        self.assertEqual(self.step(h,t=.4), [])
        h["lmList"][4] = (230,230)
        self.assertEqual(self.step(h,t=.53), ["right"])

    def test_short_noise(self):
        self.activate()
        self.step(self.bend(4),t=.4)
        self.assertEqual(self.step(hand(4),t=.42), [])

    def start_drag(self):
        self.activate()
        self.step(hand(1), t=.4)
        self.assertEqual(self.step(hand(1), t=.5), ["down"])
        self.assertEqual(self.step(hand(1), t=.85)[0][0], "move")

    def test_drag_loss(self):
        self.start_drag()
        self.assertEqual(self.step(t=.9), ["up"])

    def test_drag_release(self):
        self.start_drag()
        self.assertEqual(self.step(hand(1,x=355),t=.9)[0][0], "move")
        self.assertEqual(self.step(hand(4),t=1), ["up"])

    def test_drag_fist(self):
        self.start_drag()
        self.assertEqual(self.step(hand(0), t=.9), ["up"])
        self.assertTrue(self.c.guard)

    def test_scroll(self):
        self.activate()
        h = hand(2)
        h["lmList"][12] = (380,140)
        self.step(h,t=.4)
        h["lmList"][8] = (320,100)
        self.assertEqual(self.step(h,t=.5), [("scroll",1)])

    def test_jitter_and_speed(self):
        self.activate()
        xs = [self.step(hand(4,x=320+(-1)**i), t=.4+i/30)[0][1][0] for i in range(30)]
        self.assertLess(pstdev(xs[10:]), .0004)
        self.assertGreater(self.step(hand(4,x=360), t=1.4)[0][1][0], .65)

    def test_stationary_noise_does_not_accelerate(self):
        for fps in (30,60):
            m = Motion()
            m.start((0,0),0)
            x = 0
            positions = []
            for i,d in enumerate([1,-2,2,-1,0]*20,1):
                x += 1920*m.step((d,0),100,i/fps)[0]
                positions.append(x)
            self.assertLess(pstdev(positions),.8)
            self.assertLess(abs(x),1.)

    def test_slow_aim_still_travels(self):
        m = Motion()
        m.start((0,0),0)
        total = sum(m.step((i,0),100,i/60)[0] for i in range(1,121))
        self.assertAlmostEqual(total,120/410,delta=.01)

    def test_early_finger_curl_locks_target(self):
        self.activate()
        h = hand(4,x=340)
        for i in (12,16):
            x,_ = h["lmList"][i]
            h["lmList"][i] = (x,180)
            h["lmList"][i-2] = (x,215)
        self.step(h,t=.36)
        self.step(hand(1,x=345),t=.4)
        self.assertEqual(self.step(hand(1,x=345),t=.425), ["down"])
        self.assertEqual(self.c.cursor,(.5,.5))

    def test_stale_click_candidate_is_not_a_press(self):
        self.activate()
        self.step(hand(1),t=.4)
        self.assertEqual(self.step(hand(1),t=.7),[])
        self.assertEqual(self.step(hand(4),t=.75),[("move",(.5,.5))])
        self.assertFalse(self.c.pressed)

    def test_sustained_open_hand_tilt_resumes_tracking(self):
        self.activate()
        for t,x in ((.35,320),(.42,325),(.49,330),(.54,342)):
            h = hand(4,x=x)
            for i in (12,16):
                h["lmList"][i] = (h["lmList"][i][0],180)
                h["lmList"][i-2] = (h["lmList"][i][0],215)
            self.step(h,t=t)
        self.assertGreater(self.c.cursor[0],.5)
        self.assertFalse(self.c.pressed)

    def test_adaptive_speed(self):
        def travel(step, frames, size=100):
            m = Motion()
            m.start((0,0),0)
            return sum(m.step((step*i,0),size,i/30)[0] for i in range(1,frames+1))
        slow = travel(2,60)
        fast = travel(15,8)
        self.assertGreater(fast, 1)
        self.assertLess(slow, .3)
        self.assertAlmostEqual(fast, travel(9,8,60))

    def test_recenter(self):
        self.activate()
        moved = self.step(hand(4,x=350), t=.35)[0][1]
        self.step(hand(0),t=.4)
        self.step(hand(4,x=220),t=.5)
        self.assertEqual(self.step(hand(4,x=220),t=.8)[0][1], moved)

    def test_edges_and_reverse(self):
        self.activate()
        for i in range(1,9):
            self.step(hand(4,x=320+15*i), t=.3+i/30)
        self.assertEqual(self.c.cursor[0],1)
        self.step(hand(4,x=437),t=.6)
        self.assertLess(self.c.cursor[0],1)
        self.assertEqual(self.c.motion.gain,1)

    def test_stale_frame(self):
        self.activate()
        self.assertEqual(self.step(hand(4,x=450),t=.8)[0][1], (.5,.5))

    def palms(self):
        return hand(4, side="Left", x=200), hand(4, x=400)

    def keyboard(self):
        self.step(*self.palms())
        self.assertEqual(self.step(*self.palms(),t=.4), [])
        self.assertEqual(self.c.mode,"keys")

    def test_guard(self):
        self.activate()
        self.assertEqual(self.step(*self.palms(),t=.5), [])
        self.assertTrue(self.c.guard)

    def test_release_drag_on_second_hand(self):
        self.start_drag()
        self.assertEqual(self.step(*self.palms(),t=.95), ["up"])

    def test_keyboard_persistent_until_two_fists(self):
        self.keyboard()
        for t in (.5,1):
            self.assertEqual(self.step(hand(0),t=t), [])
            self.assertEqual(self.c.mode,"keys")
        fists = (hand(0),hand(0,side="Left"))
        self.step(*fists,t=1.1)
        self.step(*fists,t=1.45)
        self.assertEqual(self.c.mode,"mouse")
        self.assertTrue(self.c.guard)

    def test_keyboard_pinch_once(self):
        self.keyboard()
        self.step(hand(1),t=.45)
        expected = locate(*self.c.key_tip)
        self.assertEqual(self.step(hand(1,pinch=True),t=.6),[("key",expected)])
        self.assertEqual(self.step(hand(1,pinch=True),t=.7),[])
        self.assertEqual(self.c.mode,"keys")

    def test_shortcuts(self):
        self.keyboard()
        self.c.select("Ctrl")
        self.assertEqual(self.c.select("c"),[("key","Ctrl+C")])
        self.assertEqual(self.c.select("v"),[("key","v")])
        self.c.select("Alt")
        self.assertEqual(self.c.select("Tab"),[("key","Alt+Tab")])

    def point(self, x=320, y=140):
        h=hand(1,x=x)
        h["lmList"][4]=(x,265)
        h["lmList"][8]=(x,y)
        h["lmList"][6]=(x,y+45)
        return h

    def test_spelling(self):
        s = Spelling()
        for ch in "kitba":
            self.assertEqual(s.feed(ch), [])
        self.assertEqual(s.feed("Boşluq"), ["kitab", "Boşluq"])
        for ch in "kitba":
            s.feed(ch)
        self.assertEqual(s.feed("Yaz"), ["kitba"])
        self.assertEqual(s.suggest("kompütre"), "kompüter")
        self.assertEqual(s.suggest("salam"), "salam")

    def test_back(self):
        h = hand(4)
        h["type"] = "Left"
        self.step(h)
        self.step(h, t=.6)
        self.assertEqual(self.c.mode, "mouse")

    def test_grid(self):
        for i, row in enumerate(ROWS):
            self.assertEqual(sum(WIDTHS[i]), 15)
            for key, x, w in keys(i):
                self.assertEqual(locate((x+w/2)/15, (i+.5)/len(ROWS)), key)

    def test_shift(self):
        for key, expected in zip("i;2/", "I:@?"):
            self.c.select("Shift")
            self.assertEqual(self.c.select(key), [("key",expected)])

    def test_azeri(self):
        self.c.select("Fn")
        self.assertEqual(self.c.select("1"), [("key","ö")])
        self.assertEqual(self.c.select("1"), [("key","1")])
        self.c.select("Fn")
        self.c.select("Shift")
        self.assertEqual(self.c.select("1"), [("key","Ö")])

    def test_direct_typing(self):
        from main import type_key, K
        from unittest.mock import Mock
        kb, spelling = Mock(), Spelling()
        for key in "asdf":
            type_key(kb, spelling, key)
            kb.type.assert_called_with(key)
        type_key(kb,spelling,"Boşluq")
        self.assertEqual(kb.type.call_count,4)
        kb.tap.assert_called_once_with(K.space)

    def test_composed_typing(self):
        from main import type_key, K
        from unittest.mock import Mock
        kb, spelling = Mock(), Spelling()
        for ch in "kitba":
            type_key(kb,spelling,ch,compose=True)
        kb.type.assert_not_called()
        type_key(kb,spelling,"Boşluq",compose=True)
        kb.type.assert_called_once_with("kitab")
        kb.tap.assert_called_once_with(K.space)

    def test_index_only_does_nothing(self):
        self.activate()
        for t in (.4, .6, .8, 1.2):
            self.assertEqual(self.step(self.point(), t=t), [])
            self.assertEqual(self.c.mode, "mouse")

    def test_empty_camera_closes_keys(self):
        self.keyboard()
        self.step(t=.5)
        self.step(t=.83)
        self.assertEqual(self.c.mode,"keys")
        self.step(hand(4,side="Left"),t=.9)
        self.step(t=1.)
        self.step(t=1.4)
        self.assertEqual(self.c.mode,"keys")
        self.assertEqual(self.step(t=1.7),[])
        self.assertEqual(self.c.mode,"mouse")
        self.assertTrue(self.c.guard)

    def test_trace_and_confirm(self):
        self.c.swipe = True
        from prediction import CENTERS, sample
        from qwerty import OPTIONS
        from main import type_key
        from unittest.mock import Mock
        self.keyboard()
        path, _ = sample([CENTERS[ch] for ch in "salam"])
        for x,y in path:
            h = hand(2, x=640*(.17+.66*x/15))
            p = h["lmList"]
            p[:] = [(a,b-140+480*(.17+.66*y/len(ROWS))) for a,b in p]
            self.assertEqual(self.step(h), [])
        event, = self.step(hand(1))
        self.assertEqual(event[0], "trace")
        spelling, kb = Spelling(), Mock()
        spelling.trace(event[1])
        self.assertEqual(spelling.options[0], "salam")
        self.assertEqual(self.step(hand(1,pinch=True)), [])
        type_key(kb, spelling, OPTIONS[0])
        type_key(kb, spelling, OPTIONS[0])
        kb.type.assert_called_once_with("salam ")

    def test_complete_without_duplicate(self):
        from qwerty import OPTIONS
        from main import type_key
        from unittest.mock import Mock
        spelling = Spelling()
        for compose in (True, False):
            kb = Mock()
            for letter in "Sal":
                type_key(kb, spelling, letter, compose)
            key = OPTIONS[spelling.options.index("Salam")]
            type_key(kb, spelling, key, compose)
            self.assertEqual("".join(c.args[0] for c in kb.type.call_args_list), "Salam ")
            self.assertEqual(spelling.options, [])

    def test_lost_hand_discards_trace(self):
        self.keyboard()
        self.c.trace = [(.25,.5)] * 5
        self.step(t=.5)
        self.assertFalse(self.c.trace)
        self.assertEqual(self.step(hand(1),t=.6),[])
