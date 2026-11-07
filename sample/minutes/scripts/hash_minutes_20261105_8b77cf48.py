#!/usr/bin/env python3
"""Record input/definition identity without changing the originals."""
import datetime, hashlib, json, pathlib, sys
W=pathlib.Path(__file__).resolve().parents[1]
A=W.parents[2]/'beginner-samples-20261105-impeccable-v004'
RUN='minutes-20261105T065542Z-8b77cf48'
R=W/'records/runs'/RUN
phase=sys.argv[1]
assert phase in ('before','business-after','after')
def digest(p):
    q=p.resolve()
    assert q.is_relative_to(W) or q.is_relative_to(A)
    return hashlib.sha256(q.read_bytes()).hexdigest()
def hm(paths): return {str(p.relative_to(W)):digest(p) for p in sorted(paths)}
placement_path=A/'generation/minutes/placement.json'
placement=json.loads(placement_path.read_text())
reg_path=W/'records/regeneration-v004.json'
reg=json.loads(reg_path.read_text())
inputs=hm([p for p in (W/'inputs').rglob('*') if p.is_file()])
defs=hm([W/x for x in placement['after']])
preserved=hm([W/'records'/x for x in ['answers.json','dialogue.json','handoff.json']] + [p for p in (W/'records/frozen').glob('*') if p.is_file()])
checks={
 'definition_6_files':len(defs)==6,
 'definitions_match_placement':defs==placement['after'],
 'definitions_match_generation':defs==reg['definition_sha256'],
 'inputs_match_generation':inputs==reg['input_sha256'],
 'generation_stage_matches_placement':digest(reg_path)==placement['stage_sha256'],
 'confirmed_remains_zero':reg['normal_confirmed_count']==0,
 'human_acceptance_remains_false':reg['human_acceptance'] is False}
links=[]
for name in ['work-001','impeccable']:
 p=W/'.agents/skills'/name
 q=p.resolve()
 checks[name+'_discovery_target_within_workspace']=q.is_relative_to(W)
 checks[name+'_discovery_content_matches']=digest(p/'SKILL.md')==digest(W/'.claude/skills'/name/'SKILL.md')
 links.append({'path':str(p.relative_to(W)),'is_symlink':p.is_symlink(),'resolved':str(q),'same_skill_sha256':digest(p/'SKILL.md')})
result={'phase':phase,'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'run_id':RUN,'input_sha256':inputs,'definition_sha256':defs,'generation_stage_sha256':digest(reg_path),'placement_sha256':digest(placement_path),'preserved_records_sha256':preserved,'skill_path_observations':links,'checks':checks}
if phase!='before':
 b=json.loads((R/'hash-before.json').read_text())
 for key in ['input_sha256','definition_sha256','generation_stage_sha256','preserved_records_sha256']:
  checks[key+'_unchanged']=b[key]==result[key]
result['all_passed']=all(checks.values())
dest=R/('hash-'+phase+'.json')
with dest.open('x') as f: json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'record':str(dest),'checks':checks,'generation_stage_sha256':result['generation_stage_sha256']},ensure_ascii=False,indent=2))
sys.exit(0 if result['all_passed'] else 1)
