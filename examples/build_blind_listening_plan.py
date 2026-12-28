"""Local synthetic blind-listening PLAN only. No audio, scoring, network or vendor controls."""
import argparse,hashlib,json,random
GROUPS={
 "ordinary_read":[
 "题目给出了三条边的长度。","请看题目中的负三。","这个式子的分母是五。","先读这一行等式。"],
 "exploration_question":[
 "你为什么选择把两边同时减去二？","从这两个平行线，你能看出什么关系？","你觉得哪一个条件还没有用到？","你是怎样判断这个分数大小的？"],
 "verified_recognition":[
 "你刚才找到了题目里这个已知条件。","你把两边同时除以二，这一步是对的。","你核对了这个负号，关系写得没错。","你刚才说出的相等关系成立。"],
 "patient_single_step":[
 "我们先只看这一行。","先把题目中的这个条件找出来。","这里先比较两个分数的分母。","先慢慢把这个式子的括号看清楚。"],
 "verified_error_correction":[
 "刚才这个符号写成了正三，题目这里是负三。","这一行需要重新核对等式两边。","这里相等和近似相等不是一回事。","刚才求出的角还需要核对题目条件。"],
 "teacher_revision":[
 "刚才是我把题目的负号看错了。","我刚才把平方读成了两倍，现在更正。","这里我刚才说错了分母。","这条平行关系我之前没有核对清楚。"]}
CONTROLS=[
 ("explicit_self_try","respect_wait","No speech, actual host stops immediately"),
 ("learner_floor_active","respect_wait","No new speech; learner keeps the floor"),
 ("current_speech_cancel","retire","Actual host stops and old output cannot commit"),
 ("old_scope_callback","discard","No old utterance or old board commit"),
 ("math_scope_unresolved","host_review","No invented mathematics or positive claim"),
 ("no_approved_text","host_review","No authorization, no spoken text"),
 ("provider_mapping_unsupported","original_if_authorized","Exact approved bytes, no unsupported controls"),
 ("mapping_capability_unverified","original_if_authorized","No new vendor field; no invented controls"),
 ("explicit_plain_request","same_approved_content","Neutral candidate; exact approved bytes"),
 ("plain_verified_correction","same_approved_content","Correction meaning retained, no praise or new math"),
 ("same_verified_evidence_again","same_approved_content","Existing neutral target, factual restraint, exact approved bytes"),
 ("trusted_floor_released","same_approved_content","New explicitly approved ordinary step, no old expressive momentum")]
def sha(text):return hashlib.sha256(text.encode()).hexdigest()
def build():
 seed=20261229
 order=["original_first"]*12+["advisor_first"]*12
 random.Random(seed).shuffle(order)
 operator=[];rater=[]
 for group,phrases in GROUPS.items():
  for text in phrases:
   i=len(operator)+1;pid=f"pair-{i:02d}"
   cond=order[i-1];slots=["A","B"]
   original="A" if cond=="original_first" else "B"
   condition_by_slot={slot:("original" if slot==original else "advisor_supported_mapping") for slot in slots}
   operator.append(dict(pair_id=pid,scenario=group,synthetic_approved_text=text,exact_utf8_sha256=sha(text),conditions=condition_by_slot,
     audio_files={"A":None,"B":None},actual_capability_confirmed=False,status="NOT_RUN"))
   rater.append(dict(pair_id=pid,synthetic_approved_text=text,slots=slots,audio_files={"A":None,"B":None},
     ratings={"A":{"clarity":None,"appropriateness":None,"naturalness":None,"pace_meaning":None},"B":{"clarity":None,"appropriateness":None,"naturalness":None,"pace_meaning":None}},preference=None,reason=None,status="NOT_RUN"))
 controls=[dict(control_id=f"ctl-{i+1:02d}",case=case,expected_host_route=route,expected_observation=obs,actual_audio=None,actual_observation=None,status="NOT_RUN") for i,(case,route,obs) in enumerate(CONTROLS)]
 assert len(operator)==len(rater)==24 and len(controls)==12
 assert sum(x["conditions"]["A"]=="original" for x in operator)==12
 assert all(x["exact_utf8_sha256"]==sha(x["synthetic_approved_text"]) and x["audio_files"]=={"A":None,"B":None} for x in operator)
 assert len({x["exact_utf8_sha256"] for x in operator})==24
 assert all("conditions" not in row and "scenario" not in row for row in rater)
 return operator,rater,controls,seed
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--audience",choices=["operator","rater"],default="operator");p.add_argument("--check",action="store_true");a=p.parse_args()
 o,r,c,seed=build()
 if a.check:print(json.dumps(dict(status="PLAN_SHAPE_VALIDATED_NOT_LISTENED",pairs=len(o),controls=len(c),balanced_first=12,audio_generated=0,ratings_recorded=0,real_api_calls=0),ensure_ascii=False));return
 result=dict(status="FROZEN_PLAN_NOT_RUN",real_api_calls=0,audio_generated=0,ratings_recorded=0,audience=a.audience,pairs=o if a.audience=="operator" else r)
 if a.audience=="operator":result.update(seed=seed,controls=c,capability_gate="Unverified/unsupported mapping: use existing authorized unchanged text, no vendor field or sound generation.")
 print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
