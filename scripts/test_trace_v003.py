#!/usr/bin/env python3
"""Artificial validator fixtures only: no native employee work or business verification."""
from pathlib import Path
import argparse, copy, importlib.util, json, tempfile, traceback, shutil

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('samples',HERE/'verify_samples.py')
samples=importlib.util.module_from_spec(spec);spec.loader.exec_module(samples)
v=samples.sequential

def put(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')

def change(root,path,fn):
    p=root/path;d=samples.read(p);fn(d);put(p,d)

def fixture(root):
    skill='.claude/skills/work-001/SKILL.md'
    for name,text in {'AGENTS.md':'確認資料担当\n','CLAUDE.md':'@AGENTS.md\n',skill:'work-001\ninput_materials\n',
                      'inputs/data.txt':'架空fixture\n','interview.md':'人工fixture。実対話ではありません。\n','records/definition.md':'人工fixture\n'}.items():
        p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
    turns=[];tf={};frozen=[]
    for n in range(1,11):
        q={'case':'case03','turn':n,'text':'人工fixtureの問い','native_session_id':'SYNTHETIC-QUESTION-SESSION','simulation':True}
        qp=f'records/turns/turn-{n:03}-question.json';put(root/qp,q)
        a={'case':'case03','turn':n,'text':'人工fixtureの答え','native_session_id':'SYNTHETIC-ANSWER-SESSION',
           'human_respondent':False,'human_acceptance':False,'question_sha256':samples.sha(root/qp)}
        ap=f'records/turns/turn-{n:03}-answer-original.json';put(root/ap,a)
        turns.append({'turn':n,'question':q,'answer_payload':a,'answer_id':f'case03:answer:{n:03}',
                      'answer_text':a['text'],'question_sha256':samples.sha(root/qp),'answer_sha256':samples.sha(root/ap)})
        tf[str(n)]={'question':qp,'answer':ap}
        frozen.extend({'path':Path(p).name,'sha256':samples.sha(root/p)} for p in [qp,ap])
    put(root/'records/dialogue.json',{'fixture_only':True,'case':'case03','simulation':True,'human_participant':False,'turns':turns})
    rows=[]
    for identifier in sorted(v.ITEMS):
        value={'EMP-001':'確認資料担当','SKL-001':'work-001','SKL-004':'input_materials'}.get(identifier)
        rows.append({'id':identifier,'scope':'skill-001' if identifier.startswith('SKL') else 'employee',
                     'status':'proposed','effective_summary':value,'effective_source_ref':['case03:answer:001'],
                     'source_ref':['case03:answer:001'],'assertions':[],'output_position':skill+'#skl-004' if identifier=='SKL-004' else 'records/definition.md','unresolved':[]})
    param={'skill_key':'skill-001','parent':'SKL-004','key':'input_materials','status':'proposed','value':None,'definition_gaps':[],
           'source_ref':['case03:answer:001'],'parent_answer_ref':'case03:answer:001','output_position':skill+'#skl-004/input_materials',
           'name':'対象資料','type':'指定','unit':None,'required':True,'acquisition':'依頼','validation':'一意','missing_action':'停止して確認'}
    param['subelements']={n:{'value':param[n],'status':'proposed','source_ref':['case03:answer:001'],'output_position':param['output_position']+'/'+n} for n in v.PARAM_FIELDS}
    put(root/'records/answers.json',{'fixture_only':True,'case':'case03','simulation':True,'human_acceptance':False,'confirmed_count':0,
             'version':'synthetic-v003','entries':rows,'runtime_parameters':[param],'skill_registry':[{'skill_key':'skill-001','slug':'work-001'}]})
    put(root/'records/handoff.json',{'fixture_only':True,'case':'case03','answers_version':'synthetic-v003'})
    put(root/'records/freeze.json',{'fixture_only':True,'files':frozen})
    defs={p:samples.sha(root/p) for p in ['AGENTS.md','CLAUDE.md',skill]};inputs={'inputs/data.txt':samples.sha(root/'inputs/data.txt')}
    put(root/'records/generation.json',{'fixture_only':True,'normal_confirmed_count':0,'human_acceptance':False,'definition_sha256':defs,'input_sha256':inputs})
    put(root/'outputs/synthetic-run/report.json',{'fixture_only':True,'run_id':'synthetic-run','parameters':{'as_of':'2000-01-01'},'human_acceptance':False})
    outputs={'outputs/synthetic-run/report.json':samples.sha(root/'outputs/synthetic-run/report.json')}
    execution={'fixture_only':True,'run_id':'synthetic-run','business_executed':True,'human_acceptance':False,'model':'gpt-6-astra','effort':'xhigh',
        'session_id':'SYNTHETIC-NOT-A-SESSION','task_id':'SYNTHETIC-NOT-A-TASK','dispatch_id':'SYNTHETIC-NOT-A-DISPATCH',
        'parameters':{'as_of':'2000-01-01'},'definition_sha256':defs,'input_before':inputs,'input_after':inputs,'output_sha256':outputs,
        'native_observation':dict.fromkeys(['agents','skill_discovery','skill_selection','manual_read','evidence'],'SYNTHETIC ONLY')}
    put(root/'records/execution.json',execution)
    verification={'fixture_only':True,'run_id':'synthetic-run','all_passed':True,'checks':[{'name':'synthetic','passed':True}],
                  'input_sha256':inputs,'definition_sha256':defs,'output_sha256':outputs}
    overall={'fixture_only':True,'run_id':'synthetic-run','all_passed':False,'business_all_passed':True,'generation_all_passed':True,'status':'SYNTHETIC-scope-failure','check_count':2,'passed_count':1,'scope_conformance':False,'human_acceptance':False}
    put(root/'records/overall.original.json',overall)
    verification['scope']='business-comparison-only'
    verification['overall_review']={k:overall[k] for k in ['all_passed','business_all_passed','generation_all_passed','status','check_count','passed_count','scope_conformance']}
    verification['overall_review'].update(path='records/overall.original.json',sha256=samples.sha(root/'records/overall.original.json'))
    put(root/'records/verification.json',verification)
    for name,record,fields in [
        ('execution',execution,['run_id','model','effort','session_id','task_id','dispatch_id','parameters','input_before','input_after','definition_sha256','output_sha256','human_acceptance']),
        ('verification',verification,['run_id','all_passed','checks','input_sha256','definition_sha256','output_sha256'])]:
        path='records/'+name+'.original.json';put(root/path,record)
        record['source_binding']={'path':path,'sha256':samples.sha(root/path),'fields':{k:{'pointer':'/'+k} for k in fields},'conditions':[{'pointer':'/fixture_only','equals':True}]}
        put(root/('records/'+name+'.json'),record)
    contract={'schema':v.SCHEMA,'case':'reconciliation','human_acceptance':False,'turn_files':tf,
        'raw':{name:{'path':path,'original_name':original} for name,path,original in [
          ('dialogue','records/dialogue.json','dialogue.json'),('answers','records/answers.json','answers.json'),
          ('handoff','records/handoff.json','handoff.json'),('interview','interview.md','interview.md'),
          ('generation','records/generation.json','generation.json'),('freeze','records/freeze.json','freeze.json')]},
        'display':{'path':'records/display.json'},'generation_fields':{n:'/'+n for n in ['dialogue_sha256','answers_sha256','handoff_sha256','definition_sha256','input_sha256','normal_confirmed_count','human_acceptance']}}
    put(root/'records/trace-v003.json',contract)
    data={'input_sha256':inputs,'latest_run':{'id':'synthetic-run','parameters':execution['parameters'],'executed_definition_sha256':defs,'output_sha256':outputs,
        'independent_verification':{'path':'records/verification.json','sha256':samples.sha(root/'records/verification.json'),'checks':1}},
        'traceability':{'schema':v.SCHEMA,'contract':'records/trace-v003.json','handoff_bindings':{'records/dialogue.json':'dialogue.json','records/answers.json':'answers.json','interview.md':'interview.md'}}}
    put(root/'sample.json',data);seal(root)

def seal(root):
    """Reseal only artificial sources to isolate semantic checks from hash errors."""
    c=samples.read(root/'records/trace-v003.json');h=samples.read(root/'records/handoff.json')
    h.update({n+'_sha256':samples.sha(root/c['raw'][n]['path']) for n in ['dialogue','answers']});put(root/'records/handoff.json',h)
    g=samples.read(root/'records/generation.json');g.update({n+'_sha256':samples.sha(root/c['raw'][n]['path']) for n in ['dialogue','answers','handoff']});put(root/'records/generation.json',g)
    f=samples.read(root/'records/freeze.json');f['files']=[r for r in f['files'] if r['path'].startswith('turn-')]
    f['files'] += [{'path':c['raw'][n]['original_name'],'sha256':samples.sha(root/c['raw'][n]['path'])} for n in ['dialogue','answers','handoff','interview']];put(root/'records/freeze.json',f)
    for row in c['raw'].values():row['sha256']=samples.sha(root/row['path'])
    put(root/'records/display.json',v.projection(samples.read(root/'records/dialogue.json'),samples.read(root/'records/answers.json')))
    c['display']['sha256']=samples.sha(root/'records/display.json');put(root/'records/trace-v003.json',c);refresh_trace(root)

def refresh_trace(root):
    d=samples.read(root/'sample.json');d['traceability']['files']={str(p.relative_to(root)):samples.sha(p) for p in (root/'records').rglob('*') if p.is_file()};put(root/'sample.json',d)

def evaluate(root):
    checks=[];data=samples.read(root/'sample.json');snap={'files':{str(p.relative_to(root)):samples.sha(p) for p in root.rglob('*') if p.is_file()}}
    try:samples.check_current_trace(root,'reconciliation',data,{},snap,lambda n,p,detail=None:checks.append({'name':n,'passed':bool(p)}))
    except (ValueError,KeyError,TypeError,IndexError) as e:checks.append({'name':'validation_completed','passed':False,'detail':str(e)})
    return [c['name'] for c in checks if not c['passed']]

def prior_fixture(root):
    """Synthetic earlier freeze plus one added turn; no real interview creation."""
    contract=samples.read(root/'records/trace-v003.json');dialogue=samples.read(root/'records/dialogue.json')
    previous=copy.deepcopy(dialogue);previous['turns']=previous['turns'][:-1]
    put(root/'records/prior/dialogue.json',previous)
    frozen=samples.read(root/'records/freeze.json')
    prior_turns=[x for x in frozen['files'] if x['path'].startswith('turn-') and not x['path'].startswith('turn-010-')]
    put(root/'records/prior/freeze.json',{'files':prior_turns+[{'path':'dialogue.json','sha256':samples.sha(root/'records/prior/dialogue.json')}]})
    binding={name:{'path':path,'sha256':samples.sha(root/path),'original_name':original} for name,path,original in [
        ('freeze','records/prior/freeze.json','prior/frozen-hashes.json'),('dialogue','records/prior/dialogue.json','prior/dialogue.json')]}
    frozen['files']=[x for x in frozen['files'] if x not in prior_turns]+[{'path':x['original_name'],'sha256':x['sha256']} for x in binding.values()]
    put(root/'records/freeze.json',frozen)
    contract['raw']['freeze']['sha256']=samples.sha(root/'records/freeze.json')
    contract['prior_frozen_sources']=binding;put(root/'records/trace-v003.json',contract);refresh_trace(root)


def related_receipt_fixture(root):
    """Small artificial related-source receipt, independent of old business runs."""
    fixture(root)
    verification=samples.read(root/'records/verification.json')
    runtime=root/'SYNTHETIC-runtime'
    freeze={'fixture_only':True,'parameters':{'input_materials':str(runtime/'inputs')},
        'input_sha256':{str(Path(n).relative_to('inputs')):h for n,h in verification['input_sha256'].items()},
        'definition_sha256':{str(runtime/n):h for n,h in verification['definition_sha256'].items()}}
    put(root/'records/expected-freeze.json',freeze)
    source=samples.read(root/'records/verification.original.json')
    source.update(expected_freeze_sha256=samples.sha(root/'records/expected-freeze.json'),
        output_path=str(runtime/'outputs'/source['run_id']/'final'),
        output_sha256={Path(n).name:h for n,h in source['output_sha256'].items()},human_acceptance=False)
    put(root/'records/verification.original.json',source)
    fields={k:{'pointer':'/'+k} for k in ['run_id','all_passed','checks','input_sha256','definition_sha256','output_sha256']}
    fields['input_sha256'].update(source='expected_freeze',transform='input_names_to_paths')
    fields['definition_sha256'].update(source='expected_freeze',transform='frozen_runtime_definitions')
    fields['output_sha256'].update(transform='output_names_to_declared_final')
    verification['output_sha256']={'outputs/'+source['run_id']+'/final/'+n:h for n,h in source['output_sha256'].items()}
    verification['source_binding'].update(sha256=samples.sha(root/'records/verification.original.json'),
        format='sales-final-comparison-v1',fields=fields,
        related_sources={'expected_freeze':{'path':'records/expected-freeze.json','sha256':source['expected_freeze_sha256']}})
    put(root/'records/verification.json',verification)


def archived_producer_checks(args):
    results=[]
    producer=args.legacy_root/'sample/minutes'
    for name,mutation,expected in [
        ('producer_valid',None,None),
        ('producer_raw_changed',('records/dialogue.json',lambda d:d['turns'][0].update(answer_text='改稿')),'v003_producer_original_recovery'),
        ('producer_text_changed',('records/dialogue.json',lambda d:d['utterances'][0].update(text='改稿')),'v003_producer_utterance_projection'),
        ('producer_map_changed',('records/conversion.json',lambda d:d['turns_to_utterances'][0].update(source_turn_pointer='/turns/1')),'v003_producer_conversion_map'),
        ('producer_row_source_changed',('records/answers.json',lambda d:d['rows'][0].update(source_refs=['case01:answer:001'])),'v003_producer_ledger_recovery')]:
        with tempfile.TemporaryDirectory(prefix='producer-artificial-',dir=args.temp_root) as temp:
            root=Path(temp)
            try:
                contract=samples.read(producer/'records/trace-v003.json')
                original=samples.read(producer/'records/conversion.json')['source_originals']
                names=set(original.values())|{contract['raw'][n]['path'] for n in ['dialogue','answers']}|{'records/dialogue.json','records/answers.json','records/conversion.json'}
                for n in names:
                    target=root/n;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(producer/n,target)
                if mutation:change(root,*mutation)
                checks=[]
                v.check_producer_conversion(root,samples.read(root/contract['raw']['dialogue']['path']),samples.read(root/contract['raw']['answers']['path']),lambda n,p:checks.append((n,bool(p))),samples.local)
                failed=[n for n,p in checks if not p]
                assert failed==[] if expected is None else expected in failed,(expected,failed)
                results.append({'name':name,'passed':True,'detected':failed})
            except Exception:results.append({'name':name,'passed':False,'error':traceback.format_exc()})
    for name,mutation,expected in [
        ('sales_supplement_valid',None,None),
        ('sales_raw_changed',('records/dialogue.json',lambda d:d['turns'][0].update(answer_text='改稿')),'v003_supplement_original_recovery'),
        ('sales_text_changed',('records/dialogue.json',lambda d:d['utterances'][0].update(text='改稿')),'v003_supplement_utterances'),
        ('sales_map_changed',('records/conversion.json',lambda d:d['dialogue']['mapping'][0].update(source_pointer='/turns/1/question/text')),'v003_supplement_conversion_map'),
        ('sales_row_value_changed',('records/answers.json',lambda d:d['rows'][0].update(value='変更')),'v003_supplement_ledger_map'),
        ('sales_source_invented',('records/output-correspondence.json',lambda d:d['entries'][0].update(source_refs=['case01:answer:999'])),'v003_supplement_correspondence_source'),
        ('sales_source_other_case',('records/output-correspondence.json',lambda d:d['entries'][0].update(source_refs=['case02:answer:001'])),'v003_supplement_correspondence_source'),
        ('sales_child_invented',('records/output-correspondence.json',lambda d:d['parameter_children'][0].update(source_ref=['case01:answer:999'])),'v003_supplement_parameter_children'),
        ('sales_child_other_case',('records/output-correspondence.json',lambda d:d['parameter_children'][0].update(source_ref=['case03:answer:001'])),'v003_supplement_parameter_children'),
        ('sales_child_wrong_key',('records/output-correspondence.json',lambda d:d['parameter_children'][0].update(key='other')),'v003_supplement_parameter_children'),
        ('sales_target_hash_changed',('records/output-correspondence.json',lambda d:d['entries'][0].update(target_file_sha256='0'*64)),'v003_supplement_correspondence_targets'),
        ('sales_generated_value_changed',('records/output-correspondence.json',lambda d:d['entries'][0].update(generated_value='記録にない意味')),'answer_to_generated_body'),
        ('sales_scope_summary_changed',('records/output-correspondence.json',lambda d:d['entries'][1].update(generated_value='金額を集計する')),'v003_supplement_scope_summary')]:
        with tempfile.TemporaryDirectory(prefix='sales-producer-artificial-',dir=args.temp_root) as temp:
            root=Path(temp)/'case'
            try:
                producer=args.legacy_root/'sample/sales';root.mkdir()
                for directory in ['records','.claude']:shutil.copytree(producer/directory,root/directory,symlinks=True)
                for name in ['AGENTS.md','CLAUDE.md','interview.md']:shutil.copyfile(producer/name,root/name)
                # Restore the hash-bound v003 snapshot only inside this fixture.
                prior=root/'records/prior-definition/index.json'
                if prior.exists():
                    for name,binding in samples.read(prior)['definitions'].items():
                        target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                        shutil.copyfile(root/binding['path'],target)
                contract=samples.read(root/'records/trace-v003.json')
                if mutation:change(root,*mutation)
                # Reseal the artificial artifact envelope so a semantic/map
                # negative cannot pass merely by detecting an unrelated hash.
                contract['producer_artifacts']={n:samples.sha(root/n) for n in contract['producer_artifacts']}
                checks=[]
                v.check_supplement_conversion(root,samples.read(root/contract['raw']['dialogue']['path']),samples.read(root/contract['raw']['answers']['path']),samples.read(root/'records/generation.json'),contract,lambda n,p:checks.append((n,bool(p))),samples.local)
                failed=[n for n,p in checks if not p]
                assert failed==[] if expected is None else expected in failed,(expected,failed)
                assert 'v003_supplement_artifact_hashes' not in failed
                results.append({'name':name,'passed':True,'detected':failed})
            except Exception:results.append({'name':name,'passed':False,'error':traceback.format_exc()})
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path);parser.add_argument('--temp-root',type=Path);parser.add_argument('--legacy-root',type=Path,help='Optional archived KIT root for legacy producer fixtures');args=parser.parse_args()
    tests=[('valid',None,None,None)]
    def entry(d):return d['entries'][0]
    def param(d):return d['runtime_parameters'][0]
    for name,fn,expected in [
      ('row_invented',lambda d:entry(d).update(effective_source_ref=['case03:answer:999']),'answer_original_utterance_references'),
      ('row_other_case',lambda d:entry(d).update(effective_source_ref=['case01:answer:001']),'answer_original_utterance_references'),
      ('child_invented',lambda d:param(d)['subelements']['name'].update(source_ref=['case03:answer:999']),'parameter_original_utterance_references'),
      ('child_other_case',lambda d:param(d)['subelements']['name'].update(source_ref=['case02:answer:001']),'parameter_original_utterance_references'),
      ('wrong_skill',lambda d:param(d).update(skill_key='other'),'parameter_children_traced'),
      ('wrong_parent',lambda d:param(d).update(parent='SKL-005'),'parameter_children_traced'),
      ('child_value_changed',lambda d:param(d)['subelements']['name'].update(value='different'),'parameter_children_traced'),
      ('child_position_changed',lambda d:param(d)['subelements']['name'].update(output_position='AGENTS.md'),'parameter_children_traced'),
      ('confirmed_child',lambda d:param(d)['subelements']['name'].update(status='confirmed'),'parameter_children_traced'),
      ('missing_id',lambda d:d['entries'].pop(),'answer_42_id_coverage'),
      ('wrong_generated_meaning',lambda d:next(e for e in d['entries'] if e['id']=='EMP-001').update(effective_summary='unrelated'),'answer_to_generated_body')]:
        tests.append((name,('records/answers.json',fn),'reseal',expected))
    tests += [
      ('raw_question_changed',('records/dialogue.json',lambda d:d['turns'][0]['question'].update(text='改稿')), 'reseal','v003_original_turn_bytes.1'),
      ('raw_answer_changed',('records/dialogue.json',lambda d:d['turns'][0].update(answer_text='改稿')), 'reseal','v003_original_turn.1'),
      ('turn_order_changed',('records/dialogue.json',lambda d:d['turns'].reverse()),'reseal','dialogue_identity_and_simulation'),
      ('view_text_changed',('records/display.json',lambda d:d['utterances'][0].update(text='改稿')),None,'v003_display_original_text'),
      ('view_map_changed',('records/display.json',lambda d:d['mapping'][0].update(pointer='/turns/1/question/text')),None,'v003_display_mapping'),
      ('generation_source_hash',('records/generation.json',lambda d:d.update(answers_sha256='0'*64)),None,'frozen_interview_binding'),
      ('generation_definition_hash',('records/generation.json',lambda d:d['definition_sha256'].update({'AGENTS.md':'0'*64})),None,'generation_to_execution_definition'),
      ('execution_definition_hash',('records/execution.json',lambda d:d['definition_sha256'].update({'AGENTS.md':'0'*64})),None,'new_execution_provenance'),
      ('input_after_hash',('records/execution.json',lambda d:d['input_after'].update({'inputs/data.txt':'0'*64})),None,'execution_input_preservation'),
      ('output_hash',('records/execution.json',lambda d:d['output_sha256'].update({'outputs/synthetic-run/report.json':'0'*64})),None,'new_execution_provenance'),
      ('executed_snapshot_hash',('sample.json',lambda d:d['latest_run']['executed_definition_sha256'].update({'AGENTS.md':'0'*64})),None,'v003_all_executed_artifact_hashes'),
      ('wrong_run',('records/execution.json',lambda d:d.update(run_id='another-run')),None,'new_execution_provenance'),
      ('source_pointer_changed',('records/execution.json',lambda d:d['source_binding']['fields']['session_id'].update(pointer='/task_id')),None,'v003_execution_source_fields'),
      ('original_run_changed',('records/execution.original.json',lambda d:d.update(run_id='changed')),None,'v003_execution_source_fields'),
      ('wrong_model',('records/execution.json',lambda d:d.update(model='other')),None,'new_execution_provenance'),
      ('overall_failure_promoted',('records/verification.json',lambda d:d['overall_review'].update(all_passed=True)),None,'v003_verification_overall_state'),
      ('failed_independent',('records/verification.json',lambda d:d['checks'][0].update(passed=False)),None,'current_independent_result_binding'),
      ('unknown_schema',('sample.json',lambda d:d['traceability'].update(schema='unknown')),None,'validation_completed')]
    results=[]
    for name,mutation,mode,expected in tests:
        with tempfile.TemporaryDirectory(prefix='trace-v003-artificial-',dir=args.temp_root) as temp:
            root=Path(temp)
            try:
                fixture(root)
                if mutation:change(root,*mutation)
                if mode=='reseal':seal(root)
                else:refresh_trace(root)
                failed=evaluate(root)
                assert failed==[] if expected is None else expected in failed,(expected,failed)
                if mode=='reseal':assert not any('hash' in n or 'binding' in n for n in failed),failed
                results.append({'name':name,'passed':True,'detected':failed})
            except Exception:results.append({'name':name,'passed':False,'error':traceback.format_exc()})
    for name,mutation,expected in [
        ('supplement_valid',None,None),
        ('prior_hash_changed',('records/trace-v003.json',lambda d:d['prior_frozen_sources']['freeze'].update(sha256='0'*64)),'v003_prior_source_hash.freeze'),
        ('prior_turn_text_changed',('records/prior/dialogue.json',lambda d:d['turns'][0]['question'].update(text='改稿')),'v003_prior_dialogue_preserved')]:
        with tempfile.TemporaryDirectory(prefix='supplement-artificial-',dir=args.temp_root) as temp:
            root=Path(temp)
            try:
                fixture(root);prior_fixture(root)
                if mutation:change(root,*mutation)
                refresh_trace(root);failed=evaluate(root)
                assert failed==[] if expected is None else expected in failed,(expected,failed)
                results.append({'name':name,'passed':True,'detected':failed})
            except Exception:results.append({'name':name,'passed':False,'error':traceback.format_exc()})
    # Copies of the current producer presentation test only the mechanical map.
    # They are temporary artificial validator fixtures, never native executions.
    if args.legacy_root:
        results.extend(archived_producer_checks(args))
    for name,mutation,target in [
        ('nested_output_valid',None,None),
        ('nested_output_sibling',lambda r,d:d['output_sha256'].update({'outputs/other/report.html':'hash'}),'output_location'),
        ('nested_output_traversal',lambda r,d:d['output_sha256'].update({'outputs/run/../other/report.html':'hash'}),'output_location'),
        ('nested_output_unregistered',lambda r,d:(r/'outputs/run/final/extra.txt').write_text('unregistered'),'output_coverage'),
        ('nested_output_report_unregistered',lambda r,d:d.update(report_path='outputs/run/final/missing.json'),'v003_explicit_report')]:
        with tempfile.TemporaryDirectory(prefix='nested-output-artificial-',dir=args.temp_root) as temp:
            root=Path(temp);final=root/'outputs/run/final';final.mkdir(parents=True)
            for n in ['report.html','report.json']:(final/n).write_text('{}')
            other=root/'outputs/other';other.mkdir();(other/'report.html').write_text('{}')
            run={'id':'run','output_sha256':{'outputs/run/final/'+n:'hash' for n in ['report.html','report.json']},'report_path':'outputs/run/final/report.json'}
            checks=[]
            try:
                if mutation:mutation(root,run)
                try:samples.check_nested_outputs(root,run,lambda n,p,*args:checks.append((n,bool(p))))
                except ValueError:
                    if not any(not p for n,p in checks):raise
                failed=[n for n,p in checks if not p]
                assert failed==[] if target is None else target in failed,(target,failed)
                results.append({'name':name,'passed':True,'detected':failed})
            except Exception:results.append({'name':name,'passed':False,'error':traceback.format_exc()})
    for name,mutation,target in [
        ('related_receipt_valid',None,None),
        ('related_freeze_wrong_hash',('records/verification.json',lambda d:d['source_binding']['related_sources']['expected_freeze'].update(sha256='0'*64)),'v003_related_source_hash.expected_freeze'),
        ('related_input_wrong_hash',('records/verification.json',lambda d:d['input_sha256'].update({'inputs/README.md':'0'*64})),'v003_verification_source_fields'),
        ('related_definition_wrong_hash',('records/verification.json',lambda d:d['definition_sha256'].update({'AGENTS.md':'0'*64})),'v003_verification_source_fields'),
        ('related_output_wrong_hash',('records/verification.json',lambda d:d['output_sha256'].update({next(iter(d['output_sha256'])):'0'*64})),'v003_verification_source_fields'),
        ('related_pointer_changed',('records/verification.json',lambda d:d['source_binding']['fields']['input_sha256'].update(pointer='/definition_sha256')),'v003_related_field_mapping'),
        ('related_sibling_run',('records/verification.original.json',lambda d:d.update(output_path=d['output_path'].replace(d['run_id'],'other-run'))),'validation_completed')]:
        with tempfile.TemporaryDirectory(prefix='related-receipt-artificial-',dir=args.temp_root) as temp:
            root=Path(temp);checks=[]
            try:
                related_receipt_fixture(root)
                if mutation:change(root,*mutation)
                try:v.check_record_bindings(root,samples.read(root/'records/execution.json'),samples.read(root/'records/verification.json'),lambda n,p:checks.append((n,bool(p))),samples.local)
                except (ValueError,KeyError,TypeError):checks.append(('validation_completed',False))
                failed=[n for n,p in checks if not p]
                assert failed==[] if target is None else target in failed,(target,failed)
                results.append({'name':name,'passed':True,'detected':failed})
            except Exception:results.append({'name':name,'passed':False,'error':traceback.format_exc()})
    result={'scope':__doc__,'native_execution_verified':False,'business_recomputed':False,'all_passed':all(r['passed'] for r in results),'total':len(results),'passed':sum(r['passed'] for r in results),'tests':results}
    if args.output:put(args.output,result)
    print(json.dumps({k:result[k] for k in ['all_passed','total','passed']}));return 0 if result['all_passed'] else 1
if __name__=='__main__':raise SystemExit(main())
