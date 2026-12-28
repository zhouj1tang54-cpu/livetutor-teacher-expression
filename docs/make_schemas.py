"""Regenerate bundled shape metadata; the Python core remains authoritative on semantics."""
import json,sys
from pathlib import Path
p=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(p))
from teacher_expression.core import ACTS, SIGNALS, KINDS, COMMON, DECISION, VERSION, STYLES, REVIEW_ENUMS, SUPPORT_ENUMS, PREFERENCE_ENUMS, APPROVAL_SOURCES, SEGMENT_ROLES
sid={'type':'string','maxLength':64,'pattern':'^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$'}
number={'type':'integer','minimum':1,'maximum':2**53-1}
fields={**dict.fromkeys(('session','problem'),sid),**dict.fromkeys(('epoch','problem_seq','turn','seq'),number)}
def obj(fields):
 return {'type':'object','required':sorted(fields),'additionalProperties':False,'properties':fields}
ctl=obj({**fields,'kind':{'enum':sorted(KINDS-{'decision','preference','segment'})}})
decision=obj({**fields,'kind':{'const':'decision'},'decision_ref':sid,'evidence_ref':{'anyOf':[sid,{'type':'null'}]},'act':{'enum':sorted(ACTS)},'signals':{'type':'array','maxItems':len(SIGNALS),'uniqueItems':True,'items':{'enum':sorted(SIGNALS)}},'correctness':{'enum':['unknown','correct','incorrect']}})
review=obj({**{k:{'enum':sorted(v)} for k,v in REVIEW_ENUMS.items()},'review_ref':sid,'for_decision':sid})
support=obj({**{k:{'enum':sorted(v)} for k,v in SUPPORT_ENUMS.items()},'observation_ref':{'anyOf':[sid,{'type':'null'}]},'permission_ref':{'anyOf':[sid,{'type':'null'}]}})
support['allOf']=[
 {'if':{'properties':{'observation':{'const':'none'}}},'then':{'properties':{'observation_ref':{'type':'null'}}},'else':{'properties':{'observation_ref':sid}}},
 {'if':{'properties':{'challenge_permission':{'const':'none'}}},'then':{'properties':{'permission_ref':{'type':'null'}}},'else':{'properties':{'permission_ref':sid}}}]
review['properties']['support']=support
reviewed_decision=obj({**decision['properties'],'review':review})
sha={'type':'string','pattern':'^[a-f0-9]{64}$'}
presentation=obj({'for_decision':sid,'content_ref':sid,'content_sha256':sha,'approval_source':{'enum':sorted(APPROVAL_SOURCES)}})
segment_props={'segment_id':sid,'segment_index':{'type':'integer','minimum':1,'maximum':32},'segment_sha256':sha,'segment_role':{'enum':sorted(SEGMENT_ROLES)}}
presentation['properties']['plan']=obj({'plan_ref':sid,'segments':{'type':'array','minItems':1,'maxItems':32,'items':obj(segment_props)}})
parent_props={'decision_ref':sid,'content_ref':sid,'content_sha256':sha,'approval_source':{'enum':sorted(APPROVAL_SOURCES)},'plan_ref':sid}
segment=obj({**fields,'kind':{'const':'segment'},**parent_props,**segment_props})
for d in (decision,reviewed_decision):
 d['properties']['presentation']=presentation
updates={'type':'object','minProperties':1,'additionalProperties':False,'properties':{k:{'enum':sorted(v)} for k,v in PREFERENCE_ENUMS.items()}}
pref=obj({**fields,'kind':{'const':'preference'},'preference_ref':sid,'updates':updates})
pref['properties']['feedback_seq']=number
inp={'oneOf':[ctl,decision,reviewed_decision,pref,segment]}
def enums(*vals):return {'enum':list(vals)}
pause=enums(*sorted({v[4] for v in STYLES.values()}));pace=enums(*sorted({v[2] for v in STYLES.values()}));emph=enums(*sorted({v[3] for v in STYLES.values()}))
hint=obj({'pace':pace,'pause':pause,'emphasis':emph,'delivery':obj(dict.fromkeys(('warmth','energy'),{'type':'number','minimum':0,'maximum':1}))})
content_binding=obj({**fields,'decision_ref':sid,'content_ref':sid,'content_sha256':sha,'approval_source':{'enum':sorted(APPROVAL_SOURCES)}})
old_binding=obj({**fields,'decision_ref':sid})
plan_binding=obj({**fields,**parent_props,'segment_count':{'type':'integer','minimum':1,'maximum':32}})
segment_binding=obj({**fields,**parent_props,**segment_props})
out=obj({'version':{'const':VERSION},'action':enums('ignore','retire','hold','style_hint_only'),'mode':enums(None,'silence',*STYLES),
 'reason':{'type':'string'},'binding':{'anyOf':[{'type':'null'},obj(fields),old_binding,content_binding,plan_binding,segment_binding]},'prosody_hint':{'anyOf':[{'type':'null'},hint]}})
advice=obj({'route':enums('same_approved_content','same_approved_segment','respect_wait','host_review'),'wording':enums(None,'natural_spoken','concise_direct'),
 'feedback':enums(None,'specific_if_verified','factual_restraint'),'tone':enums(None,'default','plain','light'),
 'rewrite_requires_deepseek_confirmation':{'const':True},'automatic_retry':{'const':False},'playback_authorization':{'const':False}})
out['properties']['expression_advice']=advice
out['allOf']=[
 {'if':{'required':['expression_advice']},'then':{'properties':{'binding':{'anyOf':[content_binding,segment_binding]}}}},
 {'if':{'properties':{'binding':{'anyOf':[content_binding,segment_binding]}}},'then':{'required':['expression_advice']}},
 {'if':{'properties':{'action':{'const':'style_hint_only'}}},'then':{'properties':{'mode':enums(*STYLES),'prosody_hint':hint,'binding':{'anyOf':[old_binding,content_binding,segment_binding]}}},'else':{'properties':{'prosody_hint':{'type':'null'}}}},
 {'if':{'properties':{'action':{'const':'hold'}}},'then':{'properties':{'mode':{'const':'silence'}}}},
 {'if':{'properties':{'action':enums('ignore','retire')}},'then':{'properties':{'mode':{'type':'null'}}}}]
for name,body in [('input',inp),('output',out)]:
 (p/'schemas'/(name+'.schema.json')).write_text(json.dumps({'$schema':'https://json-schema.org/draft/2020-12/schema',**body},sort_keys=True,indent=2)+'\n',encoding='utf-8')
