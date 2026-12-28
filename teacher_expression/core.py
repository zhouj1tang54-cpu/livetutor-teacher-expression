"""A single owner invokes one Engine per live connection, serially."""
import re

VERSION = "0.1.0-rc.1"
BASE = {"warmth": .5, "energy": .5}
# Mode -> desired warmth/energy, preferred pace, emphasis on authorized words, pauses.
STYLES = {
    "neutral": (.50, .50, "natural", "none", "natural"),
    "curiosity": (.63, .56, "natural", "question_focus", "after_question"),
    "discovery_pause": (.57, .50, "measured", "contrast", "before_key_relation"),
    "specific_recognition": (.72, .63, "natural", "verified_step", "natural"),
    "patient": (.72, .37, "slightly_slower", "one_step", "between_clauses"),
    "careful_correction": (.54, .41, "measured", "verified_difference", "between_clauses"),
    "own_mistake": (.61, .42, "measured", "teacher_revision", "between_clauses"),
    "gentle_humor": (.67, .59, "natural", "analogy", "brief"),
}
KINDS = {"problem_open", "turn_open", "cancel", "request_wait", "resume", "decision", "close"}
ACTS = {"neutral", "ask_method", "notice_relation", "affirm_step", "rephrase", "correct_step",
        "revise_teacher", "analogy", "wait", "clarify_view"}
SIGNALS = {"asks_why", "requests_hint", "asks_rephrase", "independent_step", "target_visible",
           "teacher_error_verified", "invites_playfulness", "self_try", "student_confused",
           "view_unclear", "conditional_contrast"}
COMMON = {"session", "epoch", "problem", "problem_seq", "turn", "seq", "kind"}
DECISION = {"decision_ref", "act", "signals", "correctness", "evidence_ref"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}\Z", re.ASCII)

def ident(x):
    return type(x) is str and ID.fullmatch(x) is not None

def integer(x):
    return type(x) is int and 1 <= x <= 2**53 - 1

def valid(x):
    if type(x) is not dict or type(x.get("kind")) is not str or x["kind"] not in KINDS:
        return False
    decision = x["kind"] == "decision"
    if x.keys() != (COMMON | (DECISION if decision else set())):
        return False
    if not (all(ident(x[k]) for k in ("session", "problem"))
            and all(integer(x[k]) for k in ("epoch", "problem_seq", "turn", "seq"))):
        return False
    if not decision:
        return True
    s = x["signals"]
    return (ident(x["decision_ref"])
            and (x["evidence_ref"] is None or ident(x["evidence_ref"]))
            and type(x["act"]) is str and x["act"] in ACTS
            and type(x["correctness"]) is str and x["correctness"] in {"unknown", "correct", "incorrect"}
            and type(s) is list and len(s) <= len(SIGNALS) and all(type(f) is str and f in SIGNALS for f in s)
            and len(set(s)) == len(s))

def response(reason, *, action="ignore", mode=None, binding=None, hint=None):
    return {"version": VERSION, "action": action, "mode": mode, "reason": reason,
            "binding": binding, "prosody_hint": hint}

def choose(x):
    """Never select new teaching content. If evidence and teacher act clash, abstain."""
    act, signs, correct, ref = x["act"], set(x["signals"]), x["correctness"], bool(x["evidence_ref"])
    if "view_unclear" in signs and act not in {"clarify_view", "wait"}:
        return None, "unresolved_view"
    if act == "wait" or "self_try" in signs:
        return "silence", "learner_turn"
    if "teacher_error_verified" in signs or act == "revise_teacher":
        if act == "revise_teacher" and "teacher_error_verified" in signs and ref:
            return "own_mistake", "verified_teacher_revision"
        return None, "teacher_revision_unresolved"
    if act == "clarify_view":
        return "patient", "clarify_without_guessing"
    if act == "correct_step":
        return (("careful_correction", "verified_step_error") if correct == "incorrect" and ref
                else (None, "unsupported_correction"))
    if act == "affirm_step":
        return (("specific_recognition", "one_verified_independent_step") if
                correct == "correct" and ref and "independent_step" in signs
                else (None, "unsupported_praise"))
    if act == "rephrase":
        return "patient", "one_step_at_a_time"
    if act == "ask_method":
        return "curiosity", "invite_explanation"
    if act == "notice_relation" and ref and {"target_visible", "conditional_contrast"} <= signs:
        return "discovery_pause", "observable_contrast"
    if (act == "analogy" and "invites_playfulness" in signs and
        not ({"asks_rephrase", "student_confused"} & signs) and correct != "incorrect"):
        return "gentle_humor", "opted_in_object_analogy"
    return "neutral", "ordinary_delivery"

class Engine:
    """Ephemeral host-bound session. No raw text. Serial calls, not thread-safe."""
    def __init__(self, session, epoch, *, fixed_tone=False):
        if not ident(session) or not integer(epoch) or type(fixed_tone) is not bool:
            raise ValueError("invalid session binding")
        self.session, self.epoch, self.fixed_tone = session, epoch, fixed_tone
        self.problem = None
        self.problem_seq = self.turn = self.last = 0
        self.cancelled = self.waiting = self.used = self.closed = False
        self.state = dict(BASE)
        self.wait_started = None

    def handle(self, x):
        if not valid(x):
            return response("bad_event")
        if (x["session"], x["epoch"]) != (self.session, self.epoch) or self.closed:
            return response("inactive_connection")
        k, seq = x["kind"], x["seq"]
        if seq <= self.last:
            # A late *trusted host* stop/wait can suppress only this exact active generation.
            same = (x["problem"], x["problem_seq"], x["turn"]) == (self.problem, self.problem_seq, self.turn)
            if seq < self.last and same and not self.cancelled and k in {"cancel", "request_wait"}:
                scope = {key: x[key] for key in ("session", "epoch", "problem", "problem_seq", "turn", "seq")}
                if k == "cancel":
                    self.cancelled = True
                    self.state = dict(BASE)
                    return response("late_current_interrupt", action="retire", binding=scope)
                if not self.waiting:
                    self.wait_started = (self.problem_seq, self.turn)
                    self.waiting = True
                    self.state = dict(BASE)
                    return response("late_current_self_try", action="hold", mode="silence", binding=scope)
            return response("duplicate_or_late")
        if k == "problem_open":
            if x["problem_seq"] <= self.problem_seq:
                return response("old_problem")
            # A new question clears voice color but is not consent to resume.
            self.problem, self.problem_seq, self.turn = x["problem"], x["problem_seq"], x["turn"]
            self.cancelled = self.used = False
            self.state = dict(BASE)
        elif (x["problem"], x["problem_seq"]) != (self.problem, self.problem_seq):
            return response("wrong_problem")
        elif k == "turn_open":
            if x["turn"] <= self.turn:
                return response("old_turn")
            self.turn = x["turn"]
            self.cancelled = self.used = False
            # Eight percent pull from stable v1.1.0 steady profile; adapted to teacher-only dimensions.
            self.state = {n: value * .92 + BASE[n] * .08 for n, value in self.state.items()}
        elif x["turn"] != self.turn:
            return response("wrong_turn")
        scope = {key: x[key] for key in ("session", "epoch", "problem", "problem_seq", "turn", "seq")}
        self.last = seq
        if k in {"problem_open", "turn_open"}:
            return response("scope_bound", binding=scope)
        if k == "close":
            self.closed = True
            self.state = dict(BASE)
            return response("closed", action="retire", binding=scope)
        if self.cancelled:
            return response("cancelled_turn")
        if k == "cancel":
            self.cancelled = True
            self.state = dict(BASE)
            return response("interrupted", action="retire", binding=scope)
        if k == "request_wait":
            self.wait_started = (self.problem_seq, self.turn)
            self.waiting = True
            self.state = dict(BASE)
            return response("explicit_self_try", action="hold", mode="silence", binding=scope)
        if k == "resume":
            if self.wait_started == (self.problem_seq, self.turn):
                return response("fresh_turn_required")
            self.wait_started = None
            self.waiting = False
            return response("explicit_resume", binding=scope)
        if "self_try" in x["signals"]:
            self.wait_started = (self.problem_seq, self.turn)
            self.waiting = True
            self.state = dict(BASE)
        scope["decision_ref"] = x["decision_ref"]
        if self.waiting or x["act"] == "wait":
            self.used = True
            return response("learner_turn", action="hold", mode="silence", binding=scope)
        if self.used:
            return response("turn_already_processed")
        mode, why = choose(x)
        self.used = True
        if mode is None:
            return response(why, action="hold", mode="silence", binding=scope)
        if self.fixed_tone:
            mode, why = "neutral", "fixed_tone_comparison"
        warmth, energy, pace, emph, pause = STYLES[mode]
        self.state = {"warmth": .65 * warmth + .35 * self.state["warmth"],
                      "energy": .65 * energy + .35 * self.state["energy"]}
        hint = {"pace": pace, "emphasis": emph, "pause": pause,
                "delivery": {k: round(v, 4) for k, v in self.state.items()}}
        return response(why, action="style_hint_only", mode=mode, binding=scope, hint=hint)
