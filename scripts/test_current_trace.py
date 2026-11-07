#!/usr/bin/env python3
"""Test local evidence bindings using explicitly synthetic receipts in temporary copies.

No Codex session or business work is executed. Synthetic session/model fields test
the validator's structure only and must never be cited as native execution proof.
"""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import traceback

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('samples', HERE / 'verify_samples.py')
samples = importlib.util.module_from_spec(spec)
spec.loader.exec_module(samples)


def put(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def fixture(root, sample_root=None):
    if sample_root is not None:
        shutil.copytree(sample_root / 'minutes', root, symlinks=True)
    else:
        # Keep the legacy contract test independent of the current sample version.
        texts = {
            'AGENTS.md': '# 会議の人工検査担当\n原入力を保持する。\n',
            'CLAUDE.md': '@AGENTS.md\n',
            'README.md': '# 人工fixture\n実際の社員実行の証拠ではない。\n',
            'interview.md': '# 人工fixture\n実際のヒアリングではない。\n',
            'records/definition.md': '人工fixture専用の定義。\n',
            'inputs/README.md': '架空の検査入力。\n',
            '.claude/skills/work-002/SKILL.md': (
                '---\nname: work-002\ndescription: Validate fictional meeting inputs.\n---\n'
                '# work-002\n## SKL-004\ninput_dir を使う人工fixture。\n'),
        }
        for name, text in texts.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        (root / '.agents/skills').mkdir(parents=True)
        (root / '.agents/skills/work-002').symlink_to('../../.claude/skills/work-002')
        data = {
            'fixture_only': True, 'schema_version': 2, 'layout_version': 'sample-layout-v003',
            'case': 'minutes', 'human_acceptance': False,
            'hearing_record': 'interview.md', 'definition_record': 'records/definition.md',
            'current_definition_sha256': {name: samples.sha(root / name) for name in texts
                if name in {'AGENTS.md', 'CLAUDE.md', 'interview.md', 'records/definition.md'}
                or name.startswith('.claude/')},
            'input_sha256': {'inputs/README.md': samples.sha(root / 'inputs/README.md')},
            'latest_run': {'id': 'SYNTHETIC-NOT-A-RUN', 'parameters': {'input_dir': 'inputs'},
                'source_commit': '46a32645334997330a395cf1ea5be827892037bf'},
            'cleanup': {'business_rerun': False},
        }
        run = data['latest_run']
        output = root / 'outputs' / run['id']
        put(output / 'report.json', {'fixture_only': True, 'run_id': run['id'],
            'parameters': run['parameters'], 'human_acceptance': False})
        (output / 'report.html').write_text('<p>人工fixture。実行成果ではない。</p>\n')
        run['output_sha256'] = {str(p.relative_to(root)): samples.sha(p) for p in output.iterdir()}
        put(root / 'sample.json', data)
        put(root / 'bundle-manifest.json', {'files': {}, 'symlinks': {}})
    data = samples.read(root / 'sample.json')
    run = data['latest_run']
    report_path = root / 'outputs' / run['id'] / 'report.json'
    report = samples.read(report_path)
    definitions = {'AGENTS.md', 'CLAUDE.md'} | {p for p in samples.copy.snapshot(root)['files'] if p.startswith('.claude/skills/')}
    hashes = {p: samples.sha(root / p) for p in definitions}
    dialogue = {'fixture_only': True, 'provenance': {'human_respondent': False, 'human_acceptance': False},
                'utterances': [{'id':'minutes-Q01','sequence':1,'text':'Fixture question'},
                               {'id':'minutes-A01','sequence':2,'text':'Fixture answer'}]}
    rows = []
    skill_path = '.claude/skills/work-002/SKILL.md'
    for prefix, count in (('EMP',13), ('SKL',13), ('FIX',9), ('GEN',7)):
        for n in range(1, count+1):
            identifier = f'{prefix}-{n:03}'
            # A known literal actually present in each body is enough for this
            # binding test. This is not an interview or a valid business ledger.
            value = 'input_dir' if identifier == 'SKL-004' else 'work-002' if prefix == 'SKL' else '会議' if prefix == 'EMP' and n == 1 else None
            rows.append({'id':identifier,'state':'proposed','value':value,'source_refs':['minutes-A01'],
                         'scope':'skill:minutes-main' if prefix == 'SKL' else 'employee',
                         'output':skill_path + '#skl-004' if identifier == 'SKL-004' else None})
    answers = {'fixture_only':True,'version':'answers-v002','skill':{'slug':'work-002','skill_key':'minutes-main'},'rows':rows,
               'test_permission':{'human_acceptance':False,'normal_production_confirmation':False},
               'parameters':[{'key':'input_dir','parent':'SKL-004','skill_key':'minutes-main',
                              'output':skill_path + '#skl-004','state':'proposed','runtime_value':None,
                              'source_refs':['minutes-A01'],'missing':'Stop and ask'}]}
    put(root / 'records/dialogue.json', dialogue)
    put(root / 'records/answers.json', answers)
    bindings = {'records/dialogue.json':'dialogue-v002.json','records/answers.json':'answers-v002.json','interview.md':'interview-v002.md'}
    handoff = {'fixture_only':True,'files':{source:samples.sha(root / name) for name,source in bindings.items()}}
    put(root / 'records/handoff.json', handoff)
    generation = {'fixture_only':True,'dialogue_sha256':samples.sha(root / 'records/dialogue.json'),
                  'answers_sha256':samples.sha(root / 'records/answers.json'),
                  'handoff_sha256':samples.sha(root / 'records/handoff.json'),
                  'normal_confirmed_count':0,'human_acceptance':False,
                  'definition_sha256':hashes,'input_sha256':data['input_sha256']}
    put(root / 'records/generation.json', generation)
    report.update(fixture_only=True, definition_sha256=hashes, input_sha256=data['input_sha256'])
    put(report_path, report)
    run['output_sha256'] = {p:samples.sha(root / p) for p in run['output_sha256']}
    execution = {'fixture_only':True,'run_id':run['id'],'business_executed':True,'human_acceptance':False,
                 'model':'gpt-6-astra','effort':'xhigh','session_id':'SYNTHETIC-NOT-A-SESSION',
                 'task_id':'SYNTHETIC-NOT-A-TASK','dispatch_id':'SYNTHETIC-NOT-A-DISPATCH',
                 'parameters':run['parameters'],'definition_sha256':hashes,'output_sha256':run['output_sha256'],
                 'input_before':data['input_sha256'],'input_after':data['input_sha256'],
                 'native_observation':{'agents':'synthetic','skill_discovery':'synthetic','skill_selection':'synthetic',
                                       'manual_read':'synthetic','evidence':'Synthetic fixture only; no native observation'}}
    put(root / 'records/execution.json', execution)
    verification = {'fixture_only':True,'run_id':run['id'],'all_passed':True,
                    'checks':[{'name':'synthetic check','passed':True}], 'input_sha256':data['input_sha256'],
                    'output_sha256':run['output_sha256'],'definition_sha256':hashes}
    put(root / 'records/verification.json', verification)
    run.update(evidence_kind='local-native', executed_definition_sha256=hashes,
               independent_verification={'path':'records/verification.json',
                                         'sha256':samples.sha(root / 'records/verification.json'),'checks':1})
    run.pop('records_url', None); run.pop('manifest_url', None)
    data['traceability'] = {'handoff_bindings':bindings, 'files':{str(p.relative_to(root)):samples.sha(p)
                           for p in (root / 'records').rglob('*') if p.is_file()}}
    put(root / 'sample.json', data)
    seal = samples.read(root / 'bundle-manifest.json'); seal.update(samples.copy.snapshot(root))
    put(root / 'bundle-manifest.json', seal)


def reseal_answers(root):
    """Keep a mutated synthetic ledger's hashes valid to isolate semantic checks."""
    data = samples.read(root / 'sample.json')
    handoff = samples.read(root / 'records/handoff.json')
    source = data['traceability']['handoff_bindings']['records/answers.json']
    handoff['files'][source] = samples.sha(root / 'records/answers.json')
    put(root / 'records/handoff.json', handoff)
    generation = samples.read(root / 'records/generation.json')
    generation.update(answers_sha256=samples.sha(root / 'records/answers.json'),
                      handoff_sha256=samples.sha(root / 'records/handoff.json'))
    put(root / 'records/generation.json', generation)
    data['traceability']['files'] = {name:samples.sha(root / name) for name in data['traceability']['files']}
    put(root / 'sample.json', data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--sample-root', type=Path, help='Preserved v002 bundle for legacy fixture compatibility')
    args = parser.parse_args()
    results = []
    parameter_changes = [
        ('parameter_invented_utterance', lambda d:d['parameters'][0].update(source_refs=['minutes-A99']), 'parameter_original_utterance_references'),
        ('parameter_other_case_utterance', lambda d:d['parameters'][0].update(source_refs=['sales-A01']), 'parameter_original_utterance_references'),
        ('answer_other_case_utterance', lambda d:d['rows'][0].update(source_refs=['sales-A01']), 'answer_original_utterance_references'),
        ('parameter_wrong_skill_key', lambda d:d['parameters'][0].update(skill_key='sales-main'), 'parameter_children_traced'),
        ('parameter_wrong_parent_scope', lambda d:next(r for r in d['rows'] if r['id']=='SKL-004').update(scope='skill:sales-main'), 'parameter_children_traced'),
        ('parameter_wrong_parent', lambda d:d['parameters'][0].update(parent='SKL-005'), 'parameter_children_traced'),
        ('parameter_duplicate_identity', lambda d:d['parameters'].append(copy.deepcopy(d['parameters'][0])), 'parameter_children_traced'),
        ('parameter_empty_key', lambda d:d['parameters'][0].update(key=''), 'parameter_children_traced'),
        ('parameter_partial_key', lambda d:d['parameters'][0].update(key='input'), 'parameter_children_traced'),
        ('parameter_key_outside_parent', lambda d:d['parameters'][0].update(key='as_of'), 'parameter_children_traced'),
        ('parameter_wrong_output', lambda d:d['parameters'][0].update(output='.claude/skills/work-002/SKILL.md#skl-005'), 'parameter_children_traced'),
        ('document_sources_are_not_utterances', lambda d:(
            d['rows'][0]['source_refs'].append('formats/employee-format-spec.md#SKL-004'),
            d['parameters'][0]['source_refs'].append('formats/employee-format-spec.md#SKL-004')), None),
    ]
    changes = [
        ('complete_synthetic_binding', None, None),
        ('empty_generated_set', ('records/generation.json', lambda d:d.update(definition_sha256={})), 'generation_definition_coverage'),
        ('dropped_skill_dependency', ('records/generation.json', lambda d:d['definition_sha256'].pop('.claude/skills/work-002/SKILL.md')), 'generation_definition_coverage'),
        ('wrong_dialogue_hash', ('records/generation.json', lambda d:d.update(dialogue_sha256='0'*64)), 'frozen_interview_binding'),
        ('wrong_handoff_source', ('sample.json', lambda d:d['traceability']['handoff_bindings'].update({'records/answers.json':'answers-v001.json'})), 'frozen_interview_binding'),
        ('promoted_simulated_answer', ('records/answers.json', lambda d:d['rows'][0].update(state='confirmed')), 'no_simulated_answer_promoted'),
        ('missing_42nd_item', ('records/answers.json', lambda d:d['rows'].pop()), 'answer_42_id_coverage'),
        ('invented_utterance', ('records/answers.json', lambda d:d['rows'][0]['source_refs'].append('minutes-A99')), 'answer_original_utterance_references'),
        ('body_does_not_follow_answer', ('records/answers.json', lambda d:d['rows'][0].update(value='An invented unrelated purpose')), 'answer_to_generated_body'),
        ('parameter_definition_promoted', ('records/answers.json', lambda d:d['parameters'][0].update(state='confirmed')), 'parameter_children_traced'),
        ('substituted_model', ('records/execution.json', lambda d:d.update(model='other-model')), 'new_execution_provenance'),
        ('business_not_executed', ('records/execution.json', lambda d:d.update(business_executed=False)), 'new_execution_provenance'),
        ('input_changed_during_execution', ('records/execution.json', lambda d:d['input_after'].update({'inputs/README.md':'0'*64})), 'execution_input_preservation'),
        ('unobserved_discovery', ('records/execution.json', lambda d:d['native_observation'].update(evidence='')), 'native_observations_are_separate'),
        ('failed_independent_check', ('records/verification.json', lambda d:d['checks'][0].update(passed=False)), 'current_independent_result_binding'),
        ('invented_check_count', ('sample.json', lambda d:d['latest_run']['independent_verification'].update(checks=50)), 'current_independent_result_binding'),
        ('fictitious_publication', ('sample.json', lambda d:d['latest_run'].update(manifest_url='https://example.invalid/future-commit')), 'current_run_has_no_fictitious_published_evidence'),
        ('unlisted_evidence', ('sample.json', lambda d:d['traceability']['files'].pop('records/dialogue.json')), 'current_evidence_coverage'),
    ]
    changes.extend((name, ('records/answers.json', mutate), expected)
                   for name, mutate, expected in parameter_changes)
    isolated_checks = {name for name, _, _ in parameter_changes}
    for name, change, expected in changes:
        with tempfile.TemporaryDirectory(prefix='synthetic-native-binding-') as temp:
            root = Path(temp) / 'minutes'
            try:
                fixture(root, args.sample_root)
                if change:
                    relative, mutate = change
                    data = samples.read(root / relative); mutate(data); put(root / relative, data)
                    if relative == 'records/answers.json':
                        reseal_answers(root)
                    seal = samples.read(root / 'bundle-manifest.json'); seal.update(samples.copy.snapshot(root)); put(root / 'bundle-manifest.json', seal)
                result = samples.check_case(root, 'minutes')
                failed = [c['name'] for c in result['checks'] if not c['passed']]
                if (expected is None and failed) or (expected is not None and expected not in failed):
                    raise AssertionError(f'Expected {expected}, got {failed}')
                if name in isolated_checks and failed != ([] if expected is None else [expected]):
                    raise AssertionError(f'Expected only {expected}, got {failed}')
                results.append({'name':name,'passed':True,'detected':failed})
            except Exception:
                results.append({'name':name,'passed':False,'error':traceback.format_exc()})
    result = {'all_passed':all(r['passed'] for r in results), 'summary':{'total':len(results),'passed':sum(r['passed'] for r in results)},
              'cases':results,'scope':__doc__,'native_execution_verified':False,'human_acceptance':False}
    if args.output:
        put(args.output, result); print(json.dumps({k:result[k] for k in ('all_passed','summary')}))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['all_passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
