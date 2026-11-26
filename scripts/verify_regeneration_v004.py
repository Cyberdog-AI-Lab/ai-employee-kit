"""Strict additive v004 regeneration contract over the unchanged v003 interview."""
import hashlib,json,re,copy
from pathlib import Path
SCHEMA='impeccable-regeneration-v004'

# SHA-256 of sample/<case>/records/regeneration-v004.json at this commit.
# Each published record includes the exact source hashes used for generation.
PUBLISHED_COMMIT = 'a104ae270a0d7530acecfb713903f81eb3ecf675'
PUBLISHED_STAGE_SHA256 = {
    'sales': '83babffbbc6ee8e00d06e77a1b883c687ca290db90e620ae52dcdfb0d7bd9faf',
    'minutes': '0ee23deda6770498b7c5b0b2df464ff04c4a21d6d39e26e73eac261265c2c73e',
    'reconciliation': 'c5481464f37ec87abe6e0120748a4ef4e658945b29504c8abc3c9572f2f39514',
}

def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def runtime_fields(case,original):
    """Only these three recorded producer shapes are supported; no loose fallback."""
    identity=original['model_session'] if case=='minutes' else original
    common={k:identity[k] for k in ('model','effort','session_id','task_id','dispatch_id')}
    common.update(run_id=original['run_id'],human_acceptance=original['human_acceptance'])
    if case=='sales':
        common.update(parameters={k:original[k] for k in ('target_month','comparison_period')},
            input_before=original['inputs']['before'],input_after=original['inputs']['after'],
            definition_sha256=original['generation']['definition_hashes'],output_sha256=original['artifacts']['output_hashes'],
            stage_sha256=original['generation']['stage_sha256'])
    elif case=='minutes':
        common.update(parameters=original['parameters'],input_before=original['input_before'],input_after=original['input_after'],
            definition_sha256=original['generation']['definition_sha256'],output_sha256=original['output_sha256'],stage_sha256=original['generation']['stage_sha256'])
    elif case=='reconciliation':
        common.update(parameters={k:original[k] for k in ('dataset_id','as_of')},input_before=original['input_before'],input_after=original['input_after'],
            definition_sha256=original['definition_before'],output_sha256=original['output_sha256'],stage_sha256=original['generation_stage_sha256'])
    else:raise ValueError('Unknown native v004 case')
    return common

def result_view(root):
    e=read(root/'records/execution.json')
    return {k:e[k] for k in ('run_id','human_acceptance','parameters','definition_sha256')}|{'input_sha256':e['input_before']}

def check_outputs(root,run,check,local):
    base=root/'outputs'/run['id']; names=run['output_sha256']
    check('output_location',bool(names) and all(not Path(n).is_absolute() and '..' not in Path(n).parts and '\\' not in n and str(Path(n))==n and (root/n).resolve().is_relative_to(base.resolve()) for n in names))
    check('output_coverage',{local(root,root,n) for n in names}=={p.resolve() for p in base.rglob('*') if p.is_file()} and not any(p.is_symlink() for p in base.rglob('*')))
    check('v004_explicit_entrypoints',run['primary_output'] in names and Path(run['primary_output']).suffix=='.html' and run['report_path'] in names and Path(run['report_path']).suffix=='.json')
    return local(root,root,run['report_path'])

def check_ui_revision(root,case,data,execution,original,check,local):
    binding=data['traceability'].get('ui_revision')
    if binding is None:
        check('v004_ui_revision_presence','ui_revision' not in execution and 'ui_revision' not in original)
        return
    revision=read(local(root,root,binding['path']))
    source=revision['source_revision'];raw=read(local(root,root,source['path']))
    check('v004_ui_revision_binding',binding==execution.get('ui_revision') and binding['path']=='records/ui-revision.json' and binding['sha256']==sha(root/binding['path']) and source['path']=='records/ui-revision.original.json' and source['sha256']==sha(root/source['path']))
    check('v004_ui_revision_truth',revision['schema']=='native-ui-revision-v004' and revision['case']==case and revision['run_id']==raw['run_id']==execution['run_id'] and revision['business_rerun'] is raw['business_rerun'] is False and revision['human_acceptance'] is raw['human_acceptance'] is False)
    preserved=revision['originals']
    check('v004_ui_preserved_bytes',set(preserved)=={'runtime-report.original.json','delivery.original.json','execution.json','verification.json'} and all(x['path'].startswith('records/prior-ui/') and sha(local(root,root,x['path']))==x['sha256'] for x in preserved.values()))
    old=read(root/preserved['runtime-report.original.json']['path'])
    check('v004_ui_original_source',preserved['runtime-report.original.json']['sha256']==raw['original_report']['sha256'] and preserved['delivery.original.json']['sha256']==raw['original_delivery']['sha256'])
    stripped=copy.deepcopy(original);ui=stripped.pop('ui_revision')
    if case=='sales':
        stripped['artifacts']['output_hashes']=old['artifacts']['output_hashes'];identity=raw['identity']
        source_match=ui['record_sha256']==source['sha256'] and ui['identity']==identity
    else:
        stripped['output_sha256']=old['output_sha256'];identity=raw['revision_identity'] if case=='reconciliation' else raw['ui_editor_identity']
        source_match=ui==raw
    check('v004_ui_report_projection',stripped==old and source_match)
    expected={k:identity[k] for k in ('session_id','task_id','dispatch_id','model','effort')}
    check('v004_ui_identity',revision['identity']==expected and expected['model']=='gpt-6-astra' and expected['effort']=='xhigh' and all(isinstance(x,str) and x for x in expected.values()) and expected['task_id']!=execution['task_id'] and expected['dispatch_id']!=execution['dispatch_id'])
    changes=revision['changes'];native=raw['before_after'] if case=='reconciliation' else raw['changes'];run=execution['run_id']
    check('v004_ui_change_projection',len(changes)==len(native) and len({e['path'] for e in changes})==len(changes) and all((n['path']==e['path'] if case=='reconciliation' else n['path'].endswith('/runtime/'+case+'/'+e['path'])) and e['before_sha256']==n['before_sha256'] and e['after_sha256']==n['after_sha256'] for e,n in zip(changes,native)))
    allowed=lambda n:(n.startswith(f'outputs/{run}/') and (Path(n).suffix in {'.html','.css'} or Path(n).name in {'NotoSansJP-OFL.txt','NotoSansJP-README.md','NotoSansJP-source.md'})) or (n.startswith('scripts/') and Path(n).suffix=='.py')
    check('v004_ui_change_scope',all(allowed(e['path']) for e in changes))
    check('v004_ui_changed_bytes',all(sha(local(root,root,e['path']))==e['after_sha256'] and (e['before_sha256'] is None or (e['before_path'].startswith('records/prior-ui/') and sha(local(root,root,e['before_path']))==e['before_sha256'])) for e in changes))
    before=runtime_fields(case,old)['output_sha256'];after=execution['output_sha256'];changed={e['path']:e for e in changes if e['path'].startswith('outputs/')}
    actual={n for n in before.keys()|after.keys() if before.get(n)!=after.get(n)}
    check('v004_ui_output_delta',actual==set(changed) and all(before.get(n)==e['before_sha256'] and after.get(n)==e['after_sha256'] for n,e in changed.items()) and all(after.get(n)==h for n,h in before.items() if Path(n).suffix in {'.json','.csv','.tsv','.md','.js'}))

def check_trace(root,case,data,snap,check,local,sequential,prior_files=None):
    prior_files = prior_files or {}
    trace=data['traceability'];run=data['latest_run'];reg=trace['regeneration']
    check('v004_regeneration_schema',reg['schema']==SCHEMA and run['output_layout']=='native-delivery-v004' and reg['path']=='records/regeneration-v004.json')
    stage=read(local(root,root,reg['path']))
    stage_hash = sha(root/reg['path'])
    check('v004_stage_hash',stage_hash==reg['sha256'])
    baseline=read(local(root,root,reg['baseline']['path']))
    check('v004_baseline_hash',sha(root/reg['baseline']['path'])==reg['baseline']['sha256'])
    prior={name:v['sha256'] for name,v in baseline['definitions'].items()}
    check('v004_baseline_bytes',bool(prior) and all(v['path'].startswith('records/prior-definition/') and sha(local(root,root,v['path']))==v['sha256'] for v in baseline['definitions'].values()))
    def interview_source(scope, base, name):
        historical = prior_files.get('interview.md', name) if name == 'interview.md' else name
        return local(scope, base, historical)
    original_generation=sequential.check_interview(root,case,data,snap,check,interview_source,prior_definition_sha256=prior)
    check('v004_prior_generation_binding',all(prior.get(k)==v for k,v in original_generation['definition_sha256'].items()) and all(prior.get(k)==v for k,v in stage['prior_definition_sha256'].items()))
    original_contract=read(root/trace['contract']);raw=original_contract['raw']
    check('v004_exact_frozen_handoff',stage['frozen_handoff']=={k:v for k,v in raw.items() if k!='generation'})
    check('v004_generation_truth',stage['case']==case and stage['version']=='impeccable-v004' and stage['normal_confirmed_count']==0 and stage['human_acceptance'] is False and stage['business_execution_performed'] is False and stage['model']=='gpt-6-astra' and stage['effort']=='xhigh' and bool(stage['session_id']))
    expected={'AGENTS.md','CLAUDE.md','records/definition.md'}|{n for n in snap['files'] if n.startswith('.claude/skills/')}
    defs=stage['definition_sha256']
    check('v004_definition_coverage',set(defs)==expected==set(stage['output_mapping']))
    check('generation_to_execution_definition',all(sha(local(root,root,prior_files.get(n,n)))==v==stage['output_mapping'][n]['sha256'] for n,v in defs.items()) and defs==run['executed_definition_sha256'])
    answers=read(root/raw['answers']['path']);rendered=read(root/'records/answers.json')
    entries=answers['entries'];rows=stage['rows'];source_rows=rendered['rows'] if case=='sales' else None
    check('v004_row_coverage',len(rows)==42 and [x['id'] for x in rows]==[x['id'] for x in entries])
    check('v004_rows_from_frozen_ledger',all(x['ledger_pointer']==f'/entries/{i}' and x['state']==e['status'] and x['base_value']==(source_rows[i]['value'] if source_rows else e.get('effective_summary')) and x['source_refs']==e.get('effective_source_ref',e.get('source_ref',[])) for i,(x,e) in enumerate(zip(rows,entries))))
    check('v004_parameter_children_unchanged',stage['runtime_parameters']==answers['runtime_parameters'])
    kit = root.parent.parent
    sources = {name: digest for name, digest in stage['source_sha256'].items()
               if not name.startswith('.claude/skills/impeccable/')}
    changed_sources = [name for name, digest in sources.items()
                       if sha(local(kit, kit, name)) != digest]
    published_stage = stage_hash == PUBLISHED_STAGE_SHA256[case]
    check('v004_template_sources', bool(sources) and (not changed_sources or published_stage), {
        'different_in_current_kit': changed_sources,
        'published_stage_commit': PUBLISHED_COMMIT if published_stage else None,
    })
    check('v004_no_normal_acceptance',stage['normal_confirmed_count']==0 and stage['human_acceptance'] is False)
    execution=read(root/'records/execution.json');binding=execution['source_binding'];original=read(local(root,root,binding['path']))
    check('v004_runtime_source',binding['path']=='records/runtime-report.original.json' and binding['sha256']==sha(root/binding['path']) and binding['format']=='native-worker-v004-'+case)
    fields=runtime_fields(case,original)
    check('v004_runtime_projection',set(execution['projected_fields'])==set(fields) and all(execution[k]==v for k,v in fields.items()))
    check_ui_revision(root,case,data,execution,original,check,local)
    check('new_execution_provenance',execution['business_executed'] is True and execution['run_id']==run['id'] and execution['human_acceptance'] is False and execution['model']=='gpt-6-astra' and execution['effort']=='xhigh' and all(isinstance(execution[k],str) and execution[k] for k in ('session_id','task_id','dispatch_id')))
    check('v004_run_binding',execution['parameters']==run['parameters'] and execution['definition_sha256']==defs and execution['output_sha256']==run['output_sha256'] and execution['stage_sha256']==reg['sha256'])
    check('execution_input_preservation',stage['input_sha256']==data['input_sha256']==execution['input_before']==execution['input_after'])
    observation=execution['native_observation']
    check('native_observations_are_separate',set(observation)=={'agents','skill_discovery','skill_selection','manual_read','evidence'} and observation['agents']=='initial-context-self-report' and observation['skill_discovery']=='not-independently-proved' and observation['manual_read'] is True and bool(observation['evidence']) and all(sha(local(root,root,n))==h for n,h in observation['evidence'].items()))
    verification=read(root/'records/verification.json');ind=run['independent_verification'];vchecks=verification['checks']
    check('current_independent_result_binding',ind['path']=='records/verification.json' and ind['sha256']==sha(root/ind['path']) and verification['schema']=='independent-business-v004' and verification['run_id']==run['id'] and verification['human_acceptance'] is False and verification['all_passed'] is True and len(vchecks)==ind['checks']==verification['check_count']==verification['passed_count'] and bool(vchecks) and all(x['passed'] is True for x in vchecks) and verification['input_sha256']==data['input_sha256'] and verification['definition_sha256']==defs and verification['output_sha256']==run['output_sha256'])
    check('v004_checker_bound',verification['checker_sha256']==sha(local(root,root,'records/independent-business.py')))
    actual=read(local(root,root,run['report_path']))
    check('v004_native_result_parameters',actual['run_id']==run['id'] and actual['human_acceptance'] is False and all(actual[k]==v for k,v in run['parameters'].items()))
    check('current_run_has_no_fictitious_published_evidence',not any(k in run for k in ('records_url','manifest_url')) and 'url' not in ind)
