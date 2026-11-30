"""Artificial copies exercise v004 trace validation, never native business execution."""
from pathlib import Path
import tempfile,shutil,json,importlib.util,argparse
s=importlib.util.spec_from_file_location('samples',Path(__file__).with_name('verify_samples.py'));v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);args=ap.parse_args();source=Path(__file__).resolve().parents[1];results=[]
 for case in v.regenerated.PUBLISHED_STAGE_SHA256:
  raw=v.read(source/'sample'/case/'records/trace-v003.json')['raw']
  tests=[('valid',None,None,None),
   ('altered_generation_source', 'records/regeneration-v004.json',lambda d:d['source_sha256'].update({'docs/interview-qa.md':'0'*64}),'v004_template_sources'),
   ('stage_source', 'records/regeneration-v004.json',lambda d:d['rows'][0].update(source_refs=['case99:answer:999']),'v004_rows_from_frozen_ledger'),
   ('stage_definition','records/regeneration-v004.json',lambda d:d['definition_sha256'].update({'AGENTS.md':'0'*64}),'generation_to_execution_definition'),
   ('stage_hash','sample.json',lambda d:d['traceability']['regeneration'].update(sha256='0'*64),'v004_stage_hash'),
   ('runtime_projection','records/execution.json',lambda d:d.update(session_id='changed'),'v004_runtime_projection'),
   ('runtime_source','records/runtime-report.original.json',lambda d:d.update(run_id='changed'),'v004_runtime_projection'),
   ('run_id','records/execution.json',lambda d:d.update(run_id='other'),'new_execution_provenance'),
   ('definition','records/execution.json',lambda d:d['definition_sha256'].update({'AGENTS.md':'0'*64}),'v004_run_binding'),
   ('input_after','records/execution.json',lambda d:d['input_after'].update({'inputs/README.md':'0'*64}),'execution_input_preservation'),
   ('output_hash','records/execution.json',lambda d:d['output_sha256'].update({next(iter(d['output_sha256'])):'0'*64}),'v004_run_binding'),
   ('human_acceptance','records/execution.json',lambda d:d.update(human_acceptance=True),'new_execution_provenance'),
   ('independent_failure','records/verification.json',lambda d:d['checks'][0].update(passed=False),'current_independent_result_binding'),
   ('display_mapping','records/display-v003.json',lambda d:d['mapping'][0].update(pointer='/turns/999'),'v003_display_mapping'),
   ('raw_utterance',raw['dialogue']['path'],lambda d:d['turns'][0].update(answer_text='人工改稿'),'v003_original_turn.1'),
   ('child_invented',raw['answers']['path'],lambda d:d['runtime_parameters'][0]['subelements']['name'].update(source_ref=[{'sales':'case01','minutes':'case02','reconciliation':'case03'}[case]+':answer:999']),'parameter_original_utterance_references'),
   ('child_other_case',raw['answers']['path'],lambda d:d['runtime_parameters'][0]['subelements']['name'].update(source_ref=[('case02' if case=='sales' else 'case01')+':answer:001']),'parameter_original_utterance_references')]
  if (source/'sample'/case/'records/ui-revision.json').exists():
   tests += [
    ('ui_wrong_case','records/ui-revision.json',lambda d:d.update(case='other'),'v004_ui_revision_truth'),
    ('ui_false_rerun','records/ui-revision.json',lambda d:d.update(business_rerun=True),'v004_ui_revision_truth'),
    ('ui_wrong_identity','records/ui-revision.json',lambda d:d['identity'].update(task_id='invented'),'v004_ui_identity'),
    ('ui_foreign_path','records/ui-revision.original.json',lambda d:d['before_after' if case=='reconciliation' else 'changes'][0].update(path='/runtime/other/outputs/changed.html'),'v004_ui_change_projection'),
    ('ui_before_hash','records/ui-revision.json',lambda d:d['changes'][0].update(before_sha256='0'*64),'v004_ui_changed_bytes'),
    ('ui_original_hash','records/ui-revision.original.json',lambda d:d['original_report'].update(sha256='0'*64),'v004_ui_original_source'),
    ('ui_business_report_edit','records/runtime-report.original.json',lambda d:d.update(human_acceptance=True),'v004_ui_report_projection'),
    ('ui_hidden_output_delta','records/execution.json',lambda d:d['output_sha256'].update({'outputs/unreported.json':'0'*64}),'v004_ui_output_delta')]
  for name,path,mutate,expected in tests:
   with tempfile.TemporaryDirectory(prefix='artificial-v004-') as tmp:
    kit=Path(tmp);root=kit/'sample'/case;shutil.copytree(source/'sample'/case,root,symlinks=True)
    stage=v.read(root/'records/regeneration-v004.json')
    for n in stage['source_sha256']:
     if n.startswith('.claude/skills/impeccable/'):continue
     target=kit/n;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/n,target)
    if path:
     p=root/path;data=v.read(p);mutate(data);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    data=v.read(root/'sample.json');data['traceability']['files']={str(p.relative_to(root)):v.sha(p) for p in (root/'records').rglob('*') if p.is_file()};(root/'sample.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    manifest=v.read(root/'bundle-manifest.json');manifest.update(v.copy.snapshot(root));(root/'bundle-manifest.json').write_text(json.dumps(manifest)+'\n')
    result=v.check_case(root,case);failed=[c['name'] for c in result['checks'] if not c['passed']]
    ok=not failed if expected is None else expected in failed
    results.append({'case':case,'test':name,'passed':ok,'expected_check':expected,'failed_checks':failed})
 result={'fixture_only':True,'business_verification':False,'all_passed':all(x['passed'] for x in results),'total':len(results),'passed':sum(x['passed'] for x in results),'tests':results}
 if args.output:args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:v for k,v in result.items() if k!='tests'}));return 0 if result['all_passed'] else 1
if __name__=='__main__':raise SystemExit(main())
