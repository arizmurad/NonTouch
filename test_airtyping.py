import unittest
from control import Control
from airtyping import AirTyping, FINGERS
from test_control import hand


def rest(side, row=0, reach=0, strikes=()):
    x=200 if side=="Left" else 440
    h=hand(4,side=side,x=x)
    p=h["lmList"]
    for j,i in enumerate(FINGERS):
        direction=1 if side=="Right" else -1
        tx=x+direction*((j-1.5)*26 if j!=4 else -58)
        p[i-2]=(tx,237)
        p[i]=(tx+(reach if j==0 else 0),210+(23 if i in strikes else 0))
    h["lmList"]=[(a,b+row) for a,b in p]
    return h


class AirTest(unittest.TestCase):
    def setUp(self):
        self.control=Control()
        self.now=0.
        for i in range(12):
            self.control.update([hand(4,side="Left",x=200),hand(4,x=440)],640,480,i*.04)
        self.assertEqual(self.control.mode,"keys")
        self.now=.5
        self.assertEqual(self.frames(19),[])
        self.assertEqual(len(self.control.air.targets),10)

    def frames(self,n,side="Left",**kwargs):
        out=[]
        for _ in range(n):
            hands=[rest(s,**(kwargs if s==side else {})) for s in ("Left","Right")]
            out+=self.control.update(hands,640,480,self.now)
            self.now+=.04
        return out

    def test_home_and_both_thumbs(self):
        for side,keys in [("Left",list("fdsa")+["Boşluq"]),("Right",list("jkl;")+["Boşluq"])]:
            for tip,key in zip(FINGERS,keys):
                self.assertEqual(self.frames(7,side,strikes=[tip]),[("key",key)])
                self.frames(4)

    def test_all_letters_and_punctuation(self):
        for row,side,keys in [(-25,"Left","rewq"),(25,"Left","vcxz"),
                              (-25,"Right","uiop"),(25,"Right","m,./")]:
            self.frames(4,side,row=row)
            for tip,key in zip(FINGERS,keys):
                self.assertEqual(self.frames(3,side,row=row,strikes=[tip]),[("key",key)])
                self.frames(4,side,row=row)
        for side,offset,keys in [("Left",25,"tgb"),("Right",-25,"yhn")]:
            for row,key in zip((-25,0,25),keys):
                self.frames(4,side,row=row,reach=offset)
                self.assertEqual(self.frames(3,side,row=row,reach=offset,strikes=[8]),[("key",key)])
                self.frames(4,side,row=row)

    def test_no_spike_or_ambiguous_press(self):
        self.assertEqual(self.frames(1,strikes=[8])+self.frames(4),[])
        self.assertEqual(self.frames(6,strikes=[8,12])+self.frames(4),[])

    def test_release_before_repeating(self):
        self.assertEqual(self.frames(15,strikes=[8]),[("key","f")])
        self.assertEqual(self.frames(4),[])
        self.assertEqual(self.frames(4,strikes=[8]),[("key","f")])

    def test_dropout_and_recalibration(self):
        self.control.update([],640,480,self.now)
        self.assertFalse(self.control.air.home)
        self.assertEqual(self.frames(3,strikes=[8]),[])
        self.assertEqual(self.frames(18),[])
        self.assertTrue(self.control.air.home)

    def test_fist_disarms(self):
        for t in (self.now,self.now+.35):
            event=self.control.update([hand(0,x=200,side="Left"),hand(0,x=440)],640,480,t)
            self.assertEqual(event,[])
        self.assertTrue(self.control.guard)
        self.assertFalse(self.control.air.home)

    def test_idle_time_gap(self):
        self.now+=.3
        self.assertEqual(self.frames(3,strikes=[4]),[])
        self.assertFalse(self.control.air.home)



class TestPractice(unittest.TestCase):
    def test_practice_scores_extra_key_and_preserves_idle(self):
        from typing_practice import Practice,PROMPTS
        import tempfile,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/"report.json"
            run=Practice(file)
            self.assertFalse(run.tick(0,False,[]))
            for i,key in enumerate(PROMPTS):
                events=[("key",key)] if key else []
                if i==0: events*=2
                run.tick(10*i,True,events)
                run.tick(10*i+6,True,[])
            result=json.loads(file.read_text("utf8"))
            self.assertEqual(len(result),30)
            self.assertTrue(set("abcdefghijklmnopqrstuvwxyz").issubset(PROMPTS))
            self.assertEqual(sum(r["correct"] for r in result),29)
            self.assertFalse(result[0]["correct"])

    def test_pause_discards_incomplete_attempt(self):
        from typing_practice import Practice
        run=Practice()
        run.tick(1,True,[("key","k")])
        run.tick(1.1,False,[])
        run.tick(9,True,[])
        self.assertEqual(run.records,[])
        self.assertEqual(run.got,[])

    def test_partial_report_and_thresholds(self):
        from typing_practice import Practice,personalize
        import tempfile,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            report=Path(tmp)/"report.json"
            run=Practice(report)
            aim=("Left",3,.02,.01)
            run.tick(0,True,[("key","a")],aim)
            run.tick(.5,True,[])
            rows=json.loads(report.with_suffix(".partial.json").read_text("utf8"))
            self.assertEqual(rows[0]["aim"],list(aim))
            self.assertFalse(report.exists())
            self.assertFalse(personalize(rows))
            for k,j,y in [("s",2,.04),("w",2,-.32),("z",3,.34)]:
                rows.append(dict(prompt=k,keys=[k],aim=["Left",j,y,0.]))
            self.assertEqual(personalize(rows),{"Left":.18})

    def test_ignore_unreliable_personal_labels(self):
        from typing_practice import personalize
        rows=[dict(prompt="e",keys=["e"],aim=["Right",1,-.2,0.]),
              dict(prompt="f",keys=["f","g"],aim=["Left",0,0.,0.])]
        self.assertEqual(personalize(rows*5),{})

    def test_label_encoding(self):
        from train_airtyping import trials
        keys=[k for _,labels,_ in trials(1000,2) for k in labels]
        self.assertIn("Boşluq",keys)
        self.assertTrue(all(k=="Boşluq" or len(k)==1 for k in keys))

class TestAim(unittest.TestCase):
    def setUp(self):
        self.c=Control()
        self.c.mode="keys"
        self.t=0.
        self.move(20)

    def move(self,n,dx=0,dy=0,reach=0,press=False,extra_y=0):
        out=[]
        for _ in range(n):
            left=rest("Left",dy+extra_y,reach,[8] if press else ())
            left["lmList"]=[(x+dx,y) for x,y in left["lmList"]]
            out+=self.c.update([left,rest("Right",dy)],640,480,self.t)
            self.t+=.04
        return out

    def test_short_tracking_loss_preserves_reference(self):
        home=self.c.air.home
        self.assertTrue(home)
        self.assertEqual(self.c.update([rest("Right")],640,480,self.t),[])
        self.t+=.06
        self.move(3)
        self.assertIs(home,self.c.air.home)
        self.assertEqual(self.move(3,press=True),[("key","f")])

    def test_common_drift_is_not_a_row_change(self):
        self.move(9,dy=16)
        self.assertEqual(self.move(4,dy=16,press=True),[("key","f")])

    def test_shared_drift_then_intentional_change(self):
        self.move(9,dy=16)
        self.move(6,dy=16,extra_y=-23)
        self.assertEqual(self.move(4,dy=16,extra_y=-23,press=True),[("key","r")])

    def test_sliding_wrist_not_reach(self):
        self.move(7,dx=23)
        self.assertEqual(self.move(4,dx=23,press=True),[("key","f")])

    def test_reach_with_wrist_slide(self):
        self.move(7,dx=-23,reach=24)
        self.assertEqual(self.move(4,dx=-23,reach=24,press=True),[("key","g")])

    def test_freeze_target_when_press_begins(self):
        self.move(6,reach=22)
        self.assertEqual(self.move(4,reach=0,press=True,extra_y=21),[("key","g")])
