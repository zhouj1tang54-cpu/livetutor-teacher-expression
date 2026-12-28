"""Predetermined synthetic 4 x 250-iteration independent sessions; not clock-time classrooms."""
import json,hashlib
M={"rephrase":"one_step_explanation","affirm_step":"local_feedback","correct_step":"specific_difference","revise_teacher":"own_correction","ask_method":"one_question"}
TEXT={"rephrase":"先只看这一行。","affirm_step":"这一行的关系核对正确。","correct_step":"这一步需要重新核对。","revise_teacher":"刚才那一步需要我更正。","ask_method":"你是怎样得到这个关系的？","neutral":"好的，我们继续。","wait":"先停一停。"}
sessions=[]
for j in range(4):
 seq=0;turn=1;problem_seq=1;rows=[];ss="long-"+str(j)
 def event(kind,**kw):
  global seq
  seq+=1;rows.append(dict(session=ss,epoch=j+1,problem="p"+str(problem_seq),problem_seq=problem_seq,turn=turn,seq=seq,kind=kind,**kw));return rows[-1]
 event("problem_open");was_wait=False
 for i in range(250):
  if i:
   if i%50==0:problem_seq+=1;turn=1;event("problem_open")
   else:turn+=1;event("turn_open")
  if was_wait:event("resume");was_wait=False
  phase=(i+j*3)%14;cycle=(i+j*3)//14
  act="neutral";flags=[];correct="unknown";ref=None;has_review=False;floor="teacher_turn";support=None
  if phase==0:act="rephrase";has_review=True
  elif phase in (1,2):act="affirm_step";flags=["independent_step"];correct="correct";ref="verify-"+str(cycle);has_review=True
  elif phase==3:act="correct_step";correct="incorrect";ref="error-"+str(cycle);has_review=True;support=dict(observation="repeated_error_verified",strategy="diagnose_one_blocker",challenge_permission="none",prerequisites="not_applicable",observation_ref="observed-"+str(i),permission_ref=None)
  elif phase==4:act="ask_method";has_review=True
  elif phase==5:has_review=True;floor=("unknown" if j%2 else "student_active")
  elif phase==7:act="wait";has_review=True
  elif phase==9:act="revise_teacher";flags=["teacher_error_verified"];ref="teacher-"+str(cycle);has_review=True
  elif phase==10:event("preference",preference_ref="pref-"+str(i),updates=dict(pace="slower",phrasing="direct",praise="restrained"),feedback_seq=seq+1)
  elif phase==11:event("preference",preference_ref="pref-"+str(i),updates=dict(pace="default",phrasing="default",praise="default"),feedback_seq=seq+1)
  elif phase==12:event("request_wait");was_wait=True
  dr="d"+str(seq+1);args=dict(act=act,signals=flags,correctness=correct,evidence_ref=ref,decision_ref=dr)
  if has_review:
   args["review"]=dict(review_ref="r"+str(seq+1),for_decision=dr,floor=floor,need="ordinary",scope="clear",move=M.get(act,"plain_statement"),content_check="ok",tone_request="normal")
   if support:args["review"]["support"]=support
  args["presentation"]=dict(for_decision=dr,content_ref="c"+str(seq+1),content_sha256=hashlib.sha256(TEXT[act].encode()).hexdigest(),approval_source="deepseek_approved" if has_review else "ordinary_host_approved")
  event("decision",**args)
  if i%41==40:event("cancel")
 event("close")
 sessions.append(dict(session=ss,epoch=j+1,iterations=250,events=rows))
print(json.dumps(sessions,ensure_ascii=False,indent=2))
