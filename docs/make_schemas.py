"""Regenerate shape documentation, not a runtime dependency."""
import json,sys
from pathlib import Path
p=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(p))
from teacher_expression.core import ACTS, SIGNALS, KINDS, COMMON, DECISION, VERSION, STYLES, REVIEW_ENUMS, SUPPORT_ENUMS
sid={'type':'string','maxLength':64,'pattern':'^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$'}
number={'type':'integer','minimum':1,'maximum':2**53-1}
fields={**dict.fromkeys(('session','problem'),sid),**dict.fromkeys(('epoch','problem_seq','turn','seq'),number)}
def obj(fields):
 return {'type':'object','required':sorted(fields),'additionalProperties':False,'properties':fields}
ctl=obj({**fields,'kind':{'enum':sorted(KINDS-{'decision'})}})
decision=obj({**fields,'kind':{'const':'decision'},'decision_ref':sid,'evidence_ref':{'anyOf':[sid,{'type':'null'}]},'act':{'enum':sorted(ACTS)},'signals':{'type':'array','maxItems':len(SIGNALS),'uniqueItems':True,'items':{'enum':sorted(SIGNALS)}},'correctness':{'enum':['unknown','correct','incorrect']}})
review=obj({**{k:{'enum':sorted(v)} for k,v in REVIEW_ENUMS.items()},'review_ref':sid,'for_decision':sid})
support=obj({**{k:{'enum':sorted(v)} for k,v in SUPPORT_ENUMS.items()},'observation_ref':{'anyOf':[sid,{'type':'null'}]},'permission_ref':{'anyOf':[sid,{'type':'null'}]}})
support['allOf']=[
 {'if':{'properties':{'observation':{'const':'none'}}},'then':{'properties':{'observation_ref':{'type':'null'}}},'else':{'properties':{'observation_ref':sid}}},
 {'if':{'properties':{'challenge_permission':{'const':'none'}}},'then':{'properties':{'permission_ref':{'type':'null'}}},'else':{'properties':{'permission_ref':sid}}}]
review['properties']['support']=support
reviewed_decision=obj({**decision['properties'],'review':review})
inp={'oneOf':[ctl,decision,reviewed_decision]}
def enums(*vals):return {'enum':list(vals)}
pause=enums(*sorted({v[4] for v in STYLES.values()}));pace=enums(*sorted({v[2] for v in STYLES.values()}));emph=enums(*sorted({v[3] for v in STYLES.values()}))
hint=obj({'pace':pace,'pause':pause,'emphasis':emph,'delivery':obj(dict.fromkeys(('warmth','energy'),{'type':'number','minimum':0,'maximum':1}))})
out=obj({'version':{'const':VERSION},'action':enums('ignore','retire','hold','style_hint_only'),'mode':enums(None,'silence',*STYLES),
 'reason':{'type':'string'},'binding':{'anyOf':[{'type':'null'},obj(fields),obj({**fields,'decision_ref':sid})]},'prosody_hint':{'anyOf':[{'type':'null'},hint]}})
out['allOf']=[
 {'if':{'properties':{'action':{'const':'style_hint_only'}}},'then':{'properties':{'mode':enums(*STYLES),'prosody_hint':hint,'binding':obj({**fields,'decision_ref':sid})}},'else':{'properties':{'prosody_hint':{'type':'null'}}}},
 {'if':{'properties':{'action':{'const':'hold'}}},'then':{'properties':{'mode':{'const':'silence'}}}},
 {'if':{'properties':{'action':enums('ignore','retire')}},'then':{'properties':{'mode':{'type':'null'}}}}]
for name,body in [('input',inp),('output',out)]:
 (p/'schemas'/(name+'.schema.json')).write_text(json.dumps({'$schema':'https://json-schema.org/draft/2020-12/schema',**body},sort_keys=True,indent=2)+'\n',encoding='utf-8')
