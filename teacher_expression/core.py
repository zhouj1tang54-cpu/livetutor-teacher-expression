"""A single owner invokes one Engine per live connection, serially."""
import re
from collections import deque
from copy import deepcopy

VERSION = "0.1.7-rc.1"
BASE = {"warmth": .5, "energy": .5}
# Mode -> desired warmth/energy, preferred pace, emphasis on authorized words, pauses.
STYLES = {
    "neutral": (.50, .50, "natural", "none", "natural"),
    "curiosity": (.63, .52, "natural", "question_focus", "after_question"),
    "discovery_pause": (.57, .50, "measured", "contrast", "before_key_relation"),
    "specific_recognition": (.68, .55, "natural", "verified_step", "natural"),
    "patient": (.72, .37, "slightly_slower", "one_step", "between_clauses"),
    "careful_correction": (.54, .41, "measured", "verified_difference", "between_clauses"),
    "own_mistake": (.61, .42, "measured", "teacher_revision", "between_clauses"),
    "gentle_humor": (.62, .51, "natural", "analogy", "brief"),
}
KINDS = {"problem_open", "turn_open", "cancel", "request_wait", "resume", "decision", "close", "preference", "segment"}
ACTS = {"neutral", "ask_method", "notice_relation", "affirm_step", "rephrase", "correct_step",
        "revise_teacher", "analogy", "wait", "clarify_view"}
SIGNALS = {"asks_why", "requests_hint", "asks_rephrase", "independent_step", "target_visible",
           "teacher_error_verified", "invites_playfulness", "self_try", "student_confused",
           "view_unclear", "conditional_contrast"}
COMMON = {"session", "epoch", "problem", "problem_seq", "turn", "seq", "kind"}
DECISION = {"decision_ref", "act", "signals", "correctness", "evidence_ref"}
# Explicit presentation preferences are bounded, ephemeral settings, not teaching
# consent, psychological assessment, or new math decisions.
PREFERENCE_ENUMS = {
    "pace": {"default","slower"},
    "phrasing": {"default","direct"},
    "praise": {"default","restrained"},
    "tone": {"default","plain","light"},
}
PREFERENCE_FIELDS = {"updates","preference_ref"}
PRESENTATION_KEYS = {"for_decision","content_ref","content_sha256","approval_source"}
SEGMENT_ROLES = {"plain","key_relation","question"}
SEGMENT_ITEM = {"segment_id","segment_index","segment_sha256","segment_role"}
SEGMENT_PARENT = {"decision_ref","content_ref","content_sha256","approval_source","plan_ref"}
SEGMENT_FIELDS = SEGMENT_PARENT | SEGMENT_ITEM
APPROVAL_SOURCES = {"deepseek_approved","ordinary_host_approved"}
FINGERPRINT = re.compile(r"[a-f0-9]{64}\Z", re.ASCII)
# Trusted host's closed-plan review, not a text classifier or a model instruction.
# Ordinary authorized exchanges can stay on the legacy neutral path.
REVIEW_ENUMS = {
    "floor": {"teacher_turn", "student_active", "unknown"},
    "need": {"ordinary", "reason_missing", "reason_given", "blocked", "direct_help"},
    "scope": {"clear", "unresolved"},
    "move": {"plain_statement", "one_question", "cue_then_yield", "local_feedback",
             "whole_answer_feedback", "one_step_explanation", "specific_difference",
             "own_correction", "object_analogy", "clarify_only", "wait", "optional_challenge"},
    "content_check": {"ok", "unverified", "pressure", "person_label", "spoiler",
                      "math_conflict", "person_humor"},
    "tone_request": {"normal", "plain"},
}
REVIEW_KEYS = set(REVIEW_ENUMS) | {"review_ref", "for_decision"}
# Optional additional review facts. These are host-verified observations/permissions,
# not personality scores, inferred emotion, or autonomous teaching instructions.
SUPPORT_ENUMS = {
    "observation": {"none", "self_blame_said", "frustration_said", "alternate_method_proposed", "repeated_error_verified"},
    "strategy": {"ordinary", "acknowledge_and_one_step", "explore_alternate", "diagnose_one_blocker", "optional_challenge"},
    "challenge_permission": {"none", "invited", "declined", "withdrawn"},
    "prerequisites": {"not_applicable", "unknown", "verified"},
}
SUPPORT_KEYS = set(SUPPORT_ENUMS) | {"observation_ref", "permission_ref"}
EXPLICIT_DIFFICULTY = {"self_blame_said", "frustration_said"}
TEACHING_MOVES = {
    "ask_method": "one_question", "notice_relation": "cue_then_yield",
    "affirm_step": "local_feedback", "rephrase": "one_step_explanation",
    "correct_step": "specific_difference", "revise_teacher": "own_correction",
    "analogy": "object_analogy", "clarify_view": "clarify_only",
}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}\Z", re.ASCII)

def ident(x):
    return type(x) is str and ID.fullmatch(x) is not None

def integer(x):
    return type(x) is int and 1 <= x <= 2**53 - 1

def valid_support(l):
    return (type(l) is dict and l.keys() == SUPPORT_KEYS
            and all(type(l[k]) is str and l[k] in allowed for k, allowed in SUPPORT_ENUMS.items())
            and ((l["observation_ref"] is None) if l["observation"] == "none" else ident(l["observation_ref"]))
            and ((l["permission_ref"] is None) if l["challenge_permission"] == "none" else ident(l["permission_ref"])))

def valid_review(r, decision_ref):
    return (type(r) is dict and (r.keys() == REVIEW_KEYS or r.keys() == REVIEW_KEYS | {"support"})
            and ident(r["review_ref"]) and ident(r["for_decision"]) and r["for_decision"] == decision_ref
            and all(type(r[k]) is str and r[k] in allowed for k, allowed in REVIEW_ENUMS.items())
            and ("support" not in r or valid_support(r["support"])))

def valid_preference(x):
    u=x["updates"]
    return (ident(x["preference_ref"]) and ("feedback_seq" not in x or integer(x["feedback_seq"]) and x["feedback_seq"] <= x["seq"]) and type(u) is dict and bool(u)
            and u.keys() <= PREFERENCE_ENUMS.keys()
            and all(type(v) is str and v in PREFERENCE_ENUMS[k] for k,v in u.items()))

def valid_digest(x):
    return type(x) is str and FINGERPRINT.fullmatch(x) is not None

def valid_segment_item(item):
    return (type(item) is dict and item.keys()==SEGMENT_ITEM
            and ident(item["segment_id"]) and integer(item["segment_index"]) and item["segment_index"]<=32
            and valid_digest(item["segment_sha256"]) and type(item["segment_role"]) is str and item["segment_role"] in SEGMENT_ROLES)

def valid_plan(p):
    if type(p) is not dict or p.keys()!={"plan_ref","segments"} or not ident(p["plan_ref"]):
        return False
    items=p["segments"]
    return (type(items) is list and 1<=len(items)<=32
            and all(valid_segment_item(x) and x["segment_index"]==i for i,x in enumerate(items,1))
            and len({x["segment_id"] for x in items})==len(items))

def valid_segment_request(x):
    return (all(ident(x[k]) for k in ("decision_ref","content_ref","plan_ref"))
            and valid_digest(x["content_sha256"]) and type(x["approval_source"]) is str
            and x["approval_source"] in APPROVAL_SOURCES and valid_segment_item({k:x[k] for k in SEGMENT_ITEM}))

def valid_presentation(p, x):
    return (type(p) is dict and (p.keys()==PRESENTATION_KEYS or p.keys()==PRESENTATION_KEYS|{"plan"})
            and ident(p["for_decision"]) and p["for_decision"]==x["decision_ref"]
            and ident(p["content_ref"]) and type(p["content_sha256"]) is str
            and FINGERPRINT.fullmatch(p["content_sha256"]) is not None
            and type(p["approval_source"]) is str and p["approval_source"] in APPROVAL_SOURCES
            and (p["approval_source"]!="ordinary_host_approved" or x["act"]=="neutral")
            and ("plan" not in p or valid_plan(p["plan"])))

def valid(x):
    if type(x) is not dict or type(x.get("kind")) is not str or x["kind"] not in KINDS:
        return False
    decision = x["kind"] == "decision"
    required = COMMON | (DECISION if decision else PREFERENCE_FIELDS if x["kind"]=="preference" else SEGMENT_FIELDS if x["kind"]=="segment" else set())
    optional={"review","presentation"} if decision else {"feedback_seq"} if x["kind"]=="preference" else set()
    if not (required <= x.keys() and x.keys() <= (required | optional)):
        return False
    if not (all(ident(x[k]) for k in ("session", "problem"))
            and all(integer(x[k]) for k in ("epoch", "problem_seq", "turn", "seq"))):
        return False
    if x["kind"] == "preference":
        return valid_preference(x)
    if x["kind"] == "segment":
        return valid_segment_request(x)
    if not decision:
        return True
    s = x["signals"]
    return (ident(x["decision_ref"])
            and (x["evidence_ref"] is None or ident(x["evidence_ref"]))
            and type(x["act"]) is str and x["act"] in ACTS
            and type(x["correctness"]) is str and x["correctness"] in {"unknown", "correct", "incorrect"}
            and type(s) is list and len(s) <= len(SIGNALS) and all(type(f) is str and f in SIGNALS for f in s)
            and len(set(s)) == len(s)
            and ("review" not in x or valid_review(x["review"], x["decision_ref"]))
            and ("presentation" not in x or valid_presentation(x["presentation"], x)))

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
    if act in {"ask_method", "notice_relation"} and "asks_rephrase" in signs:
        return None, "explicit_rephrase_conflicts_with_probing"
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

def support_guard(x, r):
    """Observe the reviewed plan, never choose a new math action or classify a learner."""
    l, act = r.get("support"), x["act"]
    if l is None:
        return "challenge_review_required" if r["move"] == "optional_challenge" else None
    obs, strategy = l["observation"], l["strategy"]
    if strategy == "optional_challenge" or r["move"] == "optional_challenge":
        if strategy != "optional_challenge" or r["move"] != "optional_challenge" or act != "ask_method":
            return "challenge_plan_conflict"
        if l["challenge_permission"] != "invited":
            return "challenge_not_invited"
        if l["prerequisites"] != "verified" or not x["evidence_ref"]:
            return "challenge_prerequisites_unverified"
        if (obs in EXPLICIT_DIFFICULTY | {"repeated_error_verified"} or x["correctness"] == "incorrect"
                or {"student_confused", "asks_rephrase"} & set(x["signals"])):
            return "challenge_conflicts_with_feedback"
        return None
    if strategy == "acknowledge_and_one_step" and (
            obs not in EXPLICIT_DIFFICULTY or act not in {"neutral","rephrase","clarify_view","correct_step","revise_teacher"}):
        return "support_plan_conflict"
    if strategy == "explore_alternate" and (
            obs != "alternate_method_proposed" or act not in {"ask_method","notice_relation"}):
        return "support_plan_conflict"
    if strategy == "diagnose_one_blocker" and (
            obs not in EXPLICIT_DIFFICULTY | {"repeated_error_verified"}
            or act not in {"ask_method","rephrase","correct_step","clarify_view"}):
        return "support_plan_conflict"
    if obs in EXPLICIT_DIFFICULTY and act in {"ask_method","notice_relation","analogy"} and strategy != "diagnose_one_blocker":
        return "acknowledge_feedback_before_probing"
    if obs == "repeated_error_verified" and act in {"ask_method","notice_relation","correct_step","rephrase"} and strategy != "diagnose_one_blocker":
        return "repeated_error_requires_new_plan"
    return None

def support_expression(mode, why, r):
    """Reuse existing colors; all previous mathematical and control guards have run."""
    strategy = r.get("support", {}).get("strategy")
    if strategy == "acknowledge_and_one_step" and mode in {"neutral","patient"}:
        return "patient", "acknowledge_explicit_feedback"
    if strategy == "explore_alternate" and mode == "curiosity":
        return mode, "explore_student_method"
    if strategy == "diagnose_one_blocker" and mode in {"curiosity","patient","careful_correction"}:
        return mode, "locate_one_blocker"
    if strategy == "optional_challenge" and mode == "curiosity":
        return mode, "optional_invited_challenge"
    return mode, why

def review_guard(x, require_review):
    """Returns hold reason or None. Never creates/changes content; trusted facts only."""
    r, act = x.get("review"), x["act"]
    if r is None:
        if require_review and act in TEACHING_MOVES:
            return "teaching_review_required"
        return None
    if r["floor"] != "teacher_turn":
        return "learner_floor_not_released"
    if r["content_check"] != "ok":
        return "content_review_requires_replan"
    if r["scope"] == "unresolved" and act != "clarify_view":
        return "math_scope_unresolved"
    if act == "neutral" and r["move"] != "plain_statement":
        return "neutral_move_conflict"
    if act in TEACHING_MOVES and r["move"] != TEACHING_MOVES[act] and not (
            act == "ask_method" and r["move"] == "optional_challenge"):
        return "teaching_move_conflict"
    if act in {"ask_method", "notice_relation"} and r["need"] in {"reason_given","blocked","direct_help"}:
        return "probing_no_longer_appropriate"
    if act == "notice_relation" and not (x["evidence_ref"] and
            {"target_visible","conditional_contrast"} <= set(x["signals"])):
        return "discovery_evidence_missing"
    return support_guard(x, r)

class Engine:
    """Ephemeral host-bound session. No raw text. Serial calls, not thread-safe."""
    def __init__(self, session, epoch, *, fixed_tone=False, require_review=False):
        if not ident(session) or not integer(epoch) or type(fixed_tone) is not bool or type(require_review) is not bool:
            raise ValueError("invalid session binding")
        self.session, self.epoch, self.fixed_tone = session, epoch, fixed_tone
        self.require_review = require_review
        self.problem = None
        self.problem_seq = self.turn = self.last = 0
        self.cancelled = self.waiting = self.used = self.closed = False
        self.state = dict(BASE)
        self.wait_started = None
        # Ephemeral per-connection consumption/revocation only. New user consent,
        # not stored profile preferences, is required for another challenge.
        self._sealed_challenge_refs = set()
        self._challenge_capacity_exhausted = False
        self.preferences = {k:"default" for k in PREFERENCE_ENUMS}
        self._preference_feedback_order=0
        self._recent_preference_refs=deque(maxlen=64)
        # Recent approved recognition evidence only, not playback receipts or
        # inferred learner emotion. Bounded to this problem/connection.
        self._recent_recognition_refs=deque(maxlen=32)
        self._segment_plan=None

    def _seal_challenge_ref(self, ref):
        if ref in self._sealed_challenge_refs:
            return
        if len(self._sealed_challenge_refs) >= 256:
            self._challenge_capacity_exhausted = True
            return
        self._sealed_challenge_refs.add(ref)

    def handle(self, x):
        if type(x) is dict and x.get("kind")=="segment":
            return self._segment(x)
        prior_last=self.last
        repeated_recognition=(type(x) is dict and x.get("act")=="affirm_step" and
                              type(x.get("evidence_ref")) is str and
                              x["evidence_ref"] in self._recent_recognition_refs)
        o = self._handle(x)
        reason=o["reason"]
        if reason in {"scope_bound","closed","interrupted","late_current_interrupt",
                      "explicit_self_try","late_current_self_try","learner_turn","learner_floor_not_released",
                      "explicit_resume","session_preference_updated"}:
            self._segment_plan=None
        # A different trusted newly attempted decision retires previous segment
        # suggestions even if same-turn redecision must be rejected.
        if self._segment_plan is not None and reason=="turn_already_processed" and self.last>prior_last:
            if x.get("decision_ref")!=self._segment_plan["parent"]["decision_ref"]:
                self._segment_plan=None
        # Only a lawful bound decision receives additional content identity.
        # Never emit any teaching text or playback permission.
        if (type(x) is dict and x.get("kind")=="decision" and "presentation" in x
                and o["action"] in {"hold","style_hint_only"} and o["binding"] is not None):
            p=x["presentation"]
            o["binding"].update({k:p[k] for k in ("content_ref","content_sha256","approval_source")})
            utterance=o["action"]=="style_hint_only"
            waiting=o["reason"] in {"learner_turn","learner_floor_not_released","explicit_self_try","late_current_self_try"}
            route="same_approved_content" if utterance else "respect_wait" if waiting else "host_review"
            # Word/tone descriptors are suggestions for the already authorised
            # wording, not a proposal for another mathematics action.
            o["expression_advice"] = {
                "route":route,
                "wording":("concise_direct" if self.preferences["phrasing"]=="direct" else "natural_spoken") if utterance else None,
                "feedback":("factual_restraint" if self.preferences["praise"]=="restrained" or repeated_recognition else "specific_if_verified") if utterance else None,
                "tone":("plain" if x.get("review",{}).get("tone_request")=="plain" or self.preferences["tone"]=="plain" else self.preferences["tone"]) if utterance else None,
                "rewrite_requires_deepseek_confirmation":True,
                "automatic_retry":False,
                "playback_authorization":False,
            }
            if utterance and "plan" in p:
                plan=p["plan"]
                parent={k:o["binding"][k] for k in SEGMENT_PARENT-{"plan_ref"}}
                parent["plan_ref"]=plan["plan_ref"]
                self._segment_plan={"parent":deepcopy(parent),"items":deepcopy(plan["segments"]),
                                    "next":1,"hint":deepcopy(o["prosody_hint"]),"mode":o["mode"],
                                    "advice":deepcopy(o["expression_advice"])}
                ack=deepcopy(o["binding"]);ack.update(plan_ref=plan["plan_ref"],segment_count=len(plan["segments"]))
                return response("segment_plan_bound",binding=ack)
        return o

    def _segment(self, x):
        if not valid(x):
            return response("bad_event")
        if (x["session"],x["epoch"])!=(self.session,self.epoch) or self.closed:
            return response("inactive_connection")
        if x["seq"]<=self.last:
            return response("duplicate_or_late")
        if (x["problem"],x["problem_seq"])!=(self.problem,self.problem_seq):
            return response("wrong_problem")
        if x["turn"]!=self.turn:
            return response("wrong_turn")
        p=self._segment_plan
        if p is None or self.waiting or self.cancelled:
            return response("no_active_segment_plan")
        if x["segment_index"]!=p["next"]:
            return response("segment_out_of_order")
        item=p["items"][p["next"]-1]
        if any(x[k]!=v for k,v in p["parent"].items()) or any(x[k]!=v for k,v in item.items()):
            return response("segment_binding_mismatch")
        self.last=x["seq"]
        b={k:x[k] for k in ("session","epoch","problem","problem_seq","turn","seq")}
        b.update(p["parent"]);b.update(item)
        hint=deepcopy(p["hint"]);role=item["segment_role"]
        if role=="key_relation":
            if hint["pace"]=="natural":hint["pace"]="measured"
            hint["emphasis"]="one_step"
        elif role=="question":
            hint["emphasis"]="question_focus";hint["pause"]="after_question"
        advice=deepcopy(p["advice"]);advice["route"]="same_approved_segment"
        o=response("approved_segment_hint",action="style_hint_only",mode=p["mode"],binding=b,hint=hint)
        o["expression_advice"]=advice
        p["next"]+=1
        if p["next"]>len(p["items"]): self._segment_plan=None
        return o

    def _handle(self, x):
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
            self._recent_recognition_refs.clear()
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
            self._recent_recognition_refs.clear()
            return response("closed", action="retire", binding=scope)
        if self.cancelled:
            return response("cancelled_turn")
        if k == "preference":
            # Scope has already passed. This neither grants the floor nor
            # consumes a teaching decision. Fixed-size current preferences only.
            order=x.get("feedback_seq",x["seq"])
            if x["preference_ref"] in self._recent_preference_refs:
                return response("duplicate_preference_reference",binding=scope)
            if order<=self._preference_feedback_order:
                return response("stale_preference_feedback",binding=scope)
            self._preference_feedback_order=order
            self._recent_preference_refs.append(x["preference_ref"])
            self.preferences.update(x["updates"])
            return response("session_preference_updated", binding=scope)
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
        # Accept revocation only from a structurally valid current decision.
        support = x.get("review", {}).get("support", {})
        if support.get("challenge_permission") in {"declined", "withdrawn"}:
            self._seal_challenge_ref(support["permission_ref"])
        if self.waiting or x["act"] == "wait":
            self.used = True
            self.state = dict(BASE)  # a trusted deliberate pause ends prior vocal momentum
            return response("learner_turn", action="hold", mode="silence", binding=scope)
        # A trusted report that the current learner still has the floor suppresses
        # outstanding delivery too. No inference from raw audio or silence.
        if x.get("review", {}).get("floor") in {"student_active","unknown"}:
            self.used = True
            self.state = dict(BASE)  # floor control, not inference from silence
            return response("learner_floor_not_released", action="hold", mode="silence", binding=scope)
        if self.used:
            return response("turn_already_processed")
        guard = review_guard(x, self.require_review)
        if guard is not None:
            self.used = True
            return response(guard, action="hold", mode="silence", binding=scope)
        mode, why = choose(x)
        self.used = True
        if mode is None:
            return response(why, action="hold", mode="silence", binding=scope)
        r = x.get("review", {})
        if support.get("strategy") == "optional_challenge":
            ref = support["permission_ref"]
            if self._challenge_capacity_exhausted or len(self._sealed_challenge_refs) >= 256 and ref not in self._sealed_challenge_refs:
                return response("challenge_reference_capacity", action="hold", mode="silence", binding=scope)
            if ref in self._sealed_challenge_refs:
                return response("challenge_permission_already_used", action="hold", mode="silence", binding=scope)
            self._seal_challenge_ref(ref)
        mode, why = support_expression(mode, why, r)
        # Same stable verified evidence can be acknowledged again without a fresh
        # expressive boost. Do not change, reject or generate the approved words.
        # This tracks approved advisor decisions, never proof of actual speech.
        if mode == "specific_recognition":
            ref=x["evidence_ref"]
            if ref in self._recent_recognition_refs:
                self._recent_recognition_refs.remove(ref)
                mode,why="neutral","repeated_verified_recognition_restraint"
            self._recent_recognition_refs.append(ref)
        if r.get("tone_request") == "plain":
            self.state = dict(BASE)  # no residual enthusiasm against an explicit request
            mode, why = "neutral", "ordinary_tone_requested"
        elif self.preferences["tone"]=="plain":
            self.state=dict(BASE)
            mode, why="neutral","session_plain_tone"
        elif mode == "gentle_humor" and r.get("need") in {"blocked","direct_help"}:
            self.state = dict(BASE)
            mode, why = "neutral", "plain_during_help"
        if self.fixed_tone:
            mode, why = "neutral", "fixed_tone_comparison"
        warmth, energy, pace, emph, pause = STYLES[mode]
        if self.preferences["pace"]=="slower":
            pace="slightly_slower"
        self.state = {"warmth": .65 * warmth + .35 * self.state["warmth"],
                      "energy": .65 * energy + .35 * self.state["energy"]}
        hint = {"pace": pace, "emphasis": emph, "pause": pause,
                "delivery": {k: round(v, 4) for k, v in self.state.items()}}
        return response(why, action="style_hint_only", mode=mode, binding=scope, hint=hint)
