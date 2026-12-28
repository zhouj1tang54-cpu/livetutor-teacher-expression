"""python3 -m teacher_expression SESSION EPOCH < synthetic.jsonl"""
import argparse
import json
import sys
from .core import Engine, response

def unique(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate key")
        out[k] = v
    return out

def main():
    p = argparse.ArgumentParser(description="Trusted host's serial JSONL style advisor, no network or persistence.")
    p.add_argument("session")
    p.add_argument("epoch", type=int)
    p.add_argument("--fixed-tone", action="store_true", help="same guards; all allowed styles ordinary")
    p.add_argument("--require-review", action="store_true", help="hold unreviewed teaching actions")
    args = p.parse_args()
    engine = Engine(args.session, args.epoch, fixed_tone=args.fixed_tone, require_review=args.require_review)
    for line in sys.stdin:
        try:
            if len(line) > 8192:
                raise ValueError
            event = json.loads(line, object_pairs_hook=unique)
            result = engine.handle(event)
        except (ValueError, UnicodeError, RecursionError):
            result = response("bad_json")
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")), flush=True)

if __name__ == "__main__":
    main()
