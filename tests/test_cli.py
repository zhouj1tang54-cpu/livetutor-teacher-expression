import json, subprocess, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def cli(src,opts=()):
    p=subprocess.run([sys.executable, "-m","teacher_expression","demo","3",*opts],input=src,text=True,capture_output=True,cwd=ROOT,check=True)
    return [json.loads(line) for line in p.stdout.splitlines()]
class E2E(unittest.TestCase):
    def test_multiturn_actual_cli(self):
        events=(ROOT/"examples/synthetic.jsonl").read_text()
        truth=(ROOT/"examples/expected.txt").read_text().splitlines()
        new,old=cli(events),cli(events,["--fixed-tone"])
        self.assertEqual([row["mode"] or row["action"] for row in new],truth)
        self.assertEqual([r["action"] for r in new],[r["action"] for r in old])
        self.assertEqual({r["mode"] for r in old if r["action"]=="style_hint_only"},{"neutral"})
    def test_cli_invalid_does_not_echo_and_can_continue(self):
        events=(ROOT/"examples/synthetic.jsonl").read_text()
        result=cli('{"a":1,"a":2}\n!BAD-TEST-ONLY!\n'+events)
        self.assertEqual([r["reason"] for r in result[:2]],["bad_json","bad_json"])
        self.assertNotIn("BAD-TEST",str(result));self.assertEqual(result[-1]["action"],"retire")
    def test_cli_replay_deterministic(self):
        src=(ROOT/"examples/synthetic.jsonl").read_text()
        self.assertEqual(cli(src),cli(src))
