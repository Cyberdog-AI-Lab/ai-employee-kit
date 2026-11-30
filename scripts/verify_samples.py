#!/usr/bin/env python3
"""Validate minimal sample employees and latest-output provenance; never run their work.

Python 3.10+ and PyYAML. Includes all bundle files/relative links, native layout,
local Markdown file destinations, current configuration and saved input/output hashes.
Historical evidence remains at an immutable Git commit; current native runs use
hash-bound local dialogue, answer, generation, execution and verification records.
Does not independently recompute business outcomes, fetch remote links, verify all
Markdown anchor syntax, discover skills in Codex, or claim human acceptance.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import re
import sys
from urllib.parse import unquote

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


copy = load_module('sample_copy', HERE / 'prepare_sample_workspace.py')
CASES = copy.CASES
layout = load_module('employee_layout', HERE / 'verify_employee_workspace.py')
sequential = load_module('sequential_trace', HERE / 'verify_trace_v003.py')
handoff_review = load_module('handoff_review', HERE / 'verify_handoff_review.py')
regenerated = load_module('regenerated_trace', HERE / 'verify_regeneration_v004.py')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local(root, base, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute() or '\\' in name:
        raise ValueError('Expected a nonempty relative path: ' + repr(name))
    target = (base / name).resolve()
    if not target.is_relative_to(root.resolve()) or not target.exists():
        raise ValueError('Missing or outside employee: ' + name)
    return target


def check_nested_outputs(root, run, check):
    """Explicit current-schema nested outputs; every saved file is registered."""
    base=root/'outputs'/run['id']; names=list(run['output_sha256'])
    check('output_location',bool(names) and all(isinstance(n,str) and not Path(n).is_absolute()
          and '\\' not in n and '..' not in Path(n).parts and str(Path(n))==n
          and (root/n).resolve().is_relative_to(base.resolve()) and (root/n).resolve()!=base.resolve()
          for n in names))
    registered={local(root,root,n) for n in names}
    actual={p.resolve() for p in base.rglob('*') if p.is_file()}
    check('output_coverage',registered==actual and not any(p.is_symlink() for p in base.rglob('*'))
          and {p.name for p in registered}>={'report.html','report.json'})
    report=run.get('report_path')
    check('v003_explicit_report',report in names and Path(report).name=='report.json')
    return local(root,root,report)


def check_current_trace(root, case, data, report, snap, check):
    """Check saved evidence bindings; this never substitutes for native execution."""
    run = data['latest_run']
    trace = data['traceability']['files']
    required = {'records/definition.md', 'records/dialogue.json', 'records/answers.json',
                'records/handoff.json', 'records/generation.json',
                'records/execution.json', 'records/verification.json'}
    check('current_evidence_coverage', required <= set(trace)
          and set(trace) == {p for p in snap['files'] if p.startswith('records/')})
    for name, digest in trace.items():
        check('evidence_hash.' + name, name.startswith('records/')
              and sha(local(root, root, name)) == digest)
    schema = data['traceability'].get('schema')
    if 'regeneration' in data['traceability']:
        if schema != sequential.SCHEMA:
            raise ValueError('Regeneration requires the exact sequential interview schema')
        prior_files = {}
        if 'definition_review' in data:
            prior_files = handoff_review.check_review(root, data, check, local, read, sha)
        regenerated.check_trace(root,case,data,snap,check,local,sequential,prior_files)
        return
    if schema == sequential.SCHEMA:
        generation = sequential.check_interview(root, case, data, snap, check, local)
        execution = read(root / 'records/execution.json')
        verification = read(root / 'records/verification.json')
        sequential.check_record_bindings(root, execution, verification, check, local)
    elif schema in (None, 'paper-intake-v1', 'quote-intake-v1', 'billing-intake-v1'):
        generation = read(root / 'records/generation.json')
        dialogue = read(root / 'records/dialogue.json')
        answers = read(root / 'records/answers.json')
        handoff = read(root / 'records/handoff.json')
        execution = read(root / 'records/execution.json')
        verification = read(root / 'records/verification.json')
        bindings = data['traceability']['handoff_bindings']
        expected_bindings = {'records/dialogue.json', 'records/answers.json', 'interview.md'}
        check('frozen_interview_binding', generation['dialogue_sha256'] == sha(root / 'records/dialogue.json')
              and generation['answers_sha256'] == sha(root / 'records/answers.json')
              and generation['handoff_sha256'] == sha(root / 'records/handoff.json')
              and set(bindings) == expected_bindings
              and all(handoff['files'].get(source_name) == sha(local(root, root, name))
                      for name, source_name in bindings.items()))
        utterances = dialogue['utterances']
        utterance_ids = {u['id'] for u in utterances}
        check('dialogue_identity_and_simulation', len(utterance_ids) == len(utterances) > 0
              and [u['sequence'] for u in utterances] == list(range(1, len(utterances) + 1))
              and all(u['text'].strip() for u in utterances)
              and dialogue['provenance']['human_respondent'] is False
              and dialogue['provenance']['human_acceptance'] is False)
        expected = {f'{prefix}-{n:03}' for prefix, count in (('EMP', 13), ('SKL', 13), ('FIX', 9), ('GEN', 7)) for n in range(1, count + 1)}
        rows = answers['rows']
        check('answer_42_id_coverage', len(rows) == len(expected) and {r['id'] for r in rows} == expected)
        check('no_simulated_answer_promoted', generation['normal_confirmed_count'] == 0
              and generation['human_acceptance'] is False
              and answers['test_permission']['human_acceptance'] is False
              and answers['test_permission']['normal_production_confirmation'] is False
              and all(r.get('state') != 'confirmed' for r in rows))
        def valid_utterance_references(refs):
            # Source references also include documents and governing rules. Only the
            # sample dialogue namespaces name utterances; another case is not a source
            # in this employee's dialogue, even if its ID appears in that other case.
            prefixes = tuple(name + '-' for name in (*CASES, *sequential.CASE_IDS, case))
            return all(not ref.startswith(prefixes)
                       or (ref.startswith(case + '-') and ref in utterance_ids)
                       for ref in refs)

        check('answer_original_utterance_references', all(
              valid_utterance_references(r['source_refs']) for r in rows))
        skill = '.claude/skills/' + answers['skill']['slug'] + '/SKILL.md'
        agents_text = (root / 'AGENTS.md').read_text()
        skill_text = (root / skill).read_text()
        check('answer_to_generated_body', all(r['value'] in (agents_text if r['id'].startswith('EMP') else skill_text)
              for r in rows if r['id'].startswith(('EMP', 'SKL')) and r.get('value')))
        parameters = answers['parameters']
        skill_key = answers['skill'].get('skill_key')
        parents = [r for r in rows if r['id'] == 'SKL-004'
                   and r.get('scope') == 'skill:' + str(skill_key)]
        check('parameter_original_utterance_references', all(
              valid_utterance_references(p['source_refs']) for p in parameters))
        check('parameter_children_traced', isinstance(skill_key, str) and bool(skill_key)
              and len(parents) == 1 and isinstance(parents[0]['value'], str)
              and bool(parameters) and all(
              p.get('skill_key') == skill_key and p['parent'] == 'SKL-004'
              and isinstance(p['key'], str) and bool(p['key'])
              and re.search(r'(?<!\w)' + re.escape(p['key']) + r'(?!\w)', parents[0]['value'])
              and p.get('output') == parents[0].get('output') == skill + '#skl-004'
              and p['state'] != 'confirmed'
              and p['runtime_value'] is None and p['source_refs']
              and p['key'] in skill_text and p['missing']
              for p in parameters)
              and len({(p['skill_key'], p['parent'], p['key']) for p in parameters}) == len(parameters))
    else:
        raise ValueError('Unsupported traceability schema: ' + str(schema))
    expected_generated = {'AGENTS.md', 'CLAUDE.md'} | {p for p in snap['files'] if p.startswith('.claude/skills/')}
    check('generation_definition_coverage', set(generation['definition_sha256']) == expected_generated)
    check('generation_to_execution_definition', bool(generation['definition_sha256']) and all(
          run['executed_definition_sha256'].get(name) == digest == sha(local(root, root, name))
          for name, digest in generation['definition_sha256'].items()))
    if schema == 'paper-intake-v1':
        stages = execution['stages']
        first, changed, repeat = stages
        first_report = read(local(root, root, first['report_path']))
        check('paper_intake_stages', first_report['run_id'] == first['run_id']
              and first_report['input_sha256'] == first['inputs']
              and first['inputs'].items() < changed['inputs'].items()
              and changed['inputs'] == repeat['inputs'] == report['input_sha256']
              and all(stage['inputs'] == stage['inputs_after'] for stage in stages)
              and first_report['definition_sha256'] == report['definition_sha256']
              and changed['run_id'] == run['id'] and len({s['run_id'] for s in stages}) == 3
              and all(run['output_sha256'].get(s['report_path']) == s['report_sha256']
                      and run['output_sha256'].get(s['html_path']) == s['html_sha256'] for s in stages[:2])
              and changed['html_sha256'] == repeat['html_sha256'])
        check('paper_runtime_bound', all(sha(local(root, root, p)) == h
              for p, h in run['executed_definition_sha256'].items())
              and {**generation['definition_sha256'], **generation['runtime_sha256']} == run['executed_definition_sha256'])
        identity_verified = (execution['driver'] == 'codex exec' and execution['session_id'] == changed['session_id']
                             and all(s.get('session_id') and s.get('observations') for s in stages))
    elif schema == 'billing-intake-v1':
        controls = execution['duplicate_trials']
        sessions = {execution['session_id']}
        expected_states = {'inputs/issued.pdf': '発行済み', 'inputs/draft.xlsx': '下書き入力済み'}
        check('billing_control_coverage', set(controls) == set(expected_states))
        for path, state in expected_states.items():
            trial = controls[path]
            control_report = read(local(root, root, trial['report_path']))
            baseline = data['input_sha256']
            inputs = trial['input_before']
            rows = [r for r in control_report['results'] if (r['room'], r['item']) == ('201', '混合栓交換')]
            check('billing_duplicate_control.' + path, set(inputs) == set(baseline)
                  and [p for p in inputs if inputs[p] != baseline[p]] == [path]
                  and inputs == trial['input_after'] == control_report['input_sha256']
                  and trial['business_request'] == execution['business_request']
                  and control_report['parameters'] == report['parameters']
                  and control_report['definition_sha256'] == run['executed_definition_sha256']
                  and trial['output_sha256']['outputs/' + run['id'] + '/report.json'] == sha(root / trial['report_path'])
                  and len(rows) == 1 and rows[0]['state'] == state and rows[0]['amount'] is None
                  and control_report['total'] == 0)
            sessions.add(trial['observations']['session_id'])
        check('billing_runtime_bound', {**generation['definition_sha256'], **generation['runtime_sha256']}
              == run['executed_definition_sha256'] and all(sha(local(root, root, n)) == h
              for n,h in run['executed_definition_sha256'].items()))
        check('billing_kit_sources', bool(generation['kit_sources']) and all(
              sha(local(root.parent.parent, root.parent.parent, n)) == h for n,h in generation['kit_sources'].items()))
        identity_verified = execution['driver'] == 'codex exec' and len(sessions) == 3 and all(sessions)
    elif schema == 'quote-intake-v1':
        control = execution['missing_drawing_trial']
        withheld = control['withheld_input']
        partial = read(local(root, root, 'records/missing-drawing.json'))
        expected_inputs = {name: digest for name, digest in data['input_sha256'].items() if name != withheld}
        check('missing_drawing_test_bound_to_inputs', withheld in data['input_sha256']
              and control['input_before'] == expected_inputs == control['input_after'] == partial['input_sha256']
              and control['report_sha256'] == sha(root / 'records/missing-drawing.json')
              and partial['definition_sha256'] == run['executed_definition_sha256']
              and partial['parameters'] == {'sources': list(partial['sources'])}
              and set(partial['sources']) == set(expected_inputs))
        check('quote_runtime_bound', {**generation['definition_sha256'], **generation['runtime_sha256']}
              == run['executed_definition_sha256'] and all(sha(local(root, root, name)) == digest
              for name, digest in run['executed_definition_sha256'].items()))
        check('quote_kit_sources', bool(generation['kit_sources']) and all(
              sha(local(root.parent.parent, root.parent.parent, name)) == digest
              for name, digest in generation['kit_sources'].items()))
        identity_verified = (execution['driver'] == 'codex exec' and bool(execution['session_id'])
                             and bool(control['session_id']) and execution['session_id'] != control['session_id']
                             and execution['business_request'] == control['business_request']
                             and bool(control['observations']))
    else:
        identity_verified = (execution['model'] == 'gpt-6-astra' and execution['effort'] == 'xhigh'
                             and all(isinstance(execution[k], str) and execution[k] for k in ('session_id', 'task_id', 'dispatch_id')))
    check('new_execution_provenance', execution['run_id'] == run['id']
          and execution['business_executed'] is True and execution['human_acceptance'] is False
          and identity_verified
          and execution['parameters'] == run['parameters']
          and execution['definition_sha256'] == run['executed_definition_sha256']
          and execution['output_sha256'] == run['output_sha256'])
    check('execution_input_preservation', data['input_sha256'] == execution['input_before'] == execution['input_after']
          and (schema == 'paper-intake-v1' or generation['input_sha256'] == data['input_sha256']))
    check('native_observations_are_separate', isinstance(execution['native_observation'], dict)
          and {'agents', 'skill_discovery', 'skill_selection', 'manual_read', 'evidence'} <= set(execution['native_observation'])
          and bool(execution['native_observation']['evidence']))
    independent = run['independent_verification']
    checks = verification['checks']
    check('current_independent_result_binding', independent['path'] == 'records/verification.json'
          and independent['sha256'] == sha(root / independent['path'])
          and verification['run_id'] == run['id'] and verification['all_passed'] is True
          and len(checks) == independent['checks'] > 0 and all(c['passed'] is True for c in checks)
          and verification['input_sha256'] == data['input_sha256']
          and verification['output_sha256'] == run['output_sha256']
          and verification['definition_sha256'] == (generation['definition_sha256']
              if schema == sequential.SCHEMA else run['executed_definition_sha256']))
    if schema == sequential.SCHEMA:
        check('v003_all_executed_artifact_hashes', all(
              sha(local(root, root, name)) == digest for name, digest in run['executed_definition_sha256'].items()))
    check('current_run_has_no_fictitious_published_evidence', not any(
          key in run for key in ('records_url', 'manifest_url')) and 'url' not in independent)


def check_case(root, case):
    checks = []

    def check(name, passed, detail=None):
        checks.append({'name': name, 'passed': bool(passed), 'detail': detail})

    try:
        if root.is_symlink() or not root.is_dir():
            raise ValueError('Employee root must be a real directory')
        root = root.resolve()
        # The safe snapshot audit bounds every symlink before other file reads.
        snap = copy.snapshot(root)
        manifest = read(root / 'bundle-manifest.json')
        check('bundle_all_entries_and_hashes', snap == {k: manifest[k] for k in ('files', 'symlinks')})
        check('no_inert_sample_files', not any('.sample.md' in x for x in snap['files']))
        for name in ('AGENTS.md', 'CLAUDE.md', 'README.md', 'interview.md', 'sample.json', 'records/definition.md'):
            check('required.' + name, (root / name).is_file())
        for name in ('inputs', 'outputs', 'records', '.agents/skills', '.claude/skills'):
            check('required.' + name, (root / name).is_dir())
        structure = layout.check_workspace(root)
        check('native_employee_structure', structure['static_checks_passed'], structure['errors'])
        data = read(root / 'sample.json')
        check('identity', data['schema_version'] == 2 and data['layout_version'] == 'sample-layout-v003' and data['case'] == case)
        check('human_acceptance_not_claimed', data['human_acceptance'] is False)
        for key in ('hearing_record', 'definition_record'):
            check('entry.' + key, local(root, root, data[key]).is_file())
        # Scan actual files, not duplicate symlink trees. Archived .txt quotations
        # retain historical paths and are not current navigation documents.
        checked_links = 0
        errors = []
        for relative in snap['files']:
            p = root / relative
            if p.suffix not in ('.md', '.markdown'):
                continue
            refs, missing = layout.markdown_links(p.read_text(encoding='utf-8'))
            errors.extend({'file': relative, 'undefined_reference': x} for x in missing)
            for ref in refs:
                if re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', ref) or ref.startswith('//'):
                    if ref.lower().startswith('file:'):
                        errors.append({'file': relative, 'nonportable_link': ref})
                    continue
                rel = unquote(ref.split('#', 1)[0].split('?', 1)[0])
                if not rel:
                    continue
                checked_links += 1
                try:
                    local(root, p.parent, rel)
                except (ValueError, OSError, RuntimeError) as exc:
                    errors.append({'file': relative, 'link': ref, 'error': str(exc)})
        check('employee_local_markdown_links', not errors, {'checked': checked_links, 'errors': errors})
        run = data['latest_run']
        current_run = run.get('evidence_kind') == 'local-native'
        run_dir = root / 'outputs' / run['id']
        check('latest_run_directly_inside_employee', run_dir.is_dir() and run_dir.parent == root / 'outputs')
        output_paths = [local(root, root, name) for name in run['output_sha256']]
        output_dirs = {run_dir}
        intro = data.get('introductory_run')
        if intro is not None:
            intro_id = intro['id']
            if not re.fullmatch(r'[A-Za-z0-9_-]+', intro_id) or intro_id == run['id']:
                raise ValueError('導入例の実行名が不正です。')
            old = root / 'outputs' / intro_id
            entries = intro['output_sha256']
            declared = {local(root, root, name) for name in entries}
            check('introductory_output', old.is_dir() and not old.is_symlink() and bool(entries)
                  and all(name == str(Path('outputs') / intro_id / Path(name).name) for name in entries)
                  and declared == set(old.iterdir())
                  and all(p.parent == old and p.is_file() and p.suffix in {'.html', '.json'}
                          for p in declared)
                  and all(sha(local(root, root, n)) == digest for n, digest in entries.items()))
            output_dirs.add(old)
        check('only_latest_output', set((root / 'outputs').iterdir()) == output_dirs)
        if 'regeneration' in data.get('traceability',{}):
            presentation_run = run
            if 'definition_review' in data:
                review = data['definition_review']
                presentation_run = dict(run, output_sha256={**run['output_sha256'],
                                        review['presentation']: review['presentation_sha256']})
                for previous in handoff_review.previous_presentations(review):
                    presentation_run['output_sha256'][previous['path']] = previous['sha256']
            report_path=regenerated.check_outputs(root,presentation_run,check,local)
        elif data.get('traceability',{}).get('schema')==sequential.SCHEMA and run.get('output_layout')=='registered-subtree-v1':
            report_path=check_nested_outputs(root,run,check)
        else:
            check('output_location', all(p.parent == run_dir for p in output_paths))
            required_outputs = {'transfer.xlsx', 'foreman.txt', 'report.json'} if data.get('traceability', {}).get('schema') == 'billing-intake-v1' else {'report.html', 'report.json'}
            check('output_coverage', set(output_paths) == set(run_dir.iterdir()) and {p.name for p in output_paths} >= required_outputs)
            report_path=run_dir/'report.json'
        expected_configs = {'AGENTS.md', 'CLAUDE.md', 'interview.md', 'records/definition.md'}
        expected_configs.update(p for p in snap['files'] if p.startswith('.claude/skills/'))
        check('current_configuration_coverage', set(data['current_definition_sha256']) == expected_configs)
        for name, digest in data['current_definition_sha256'].items():
            check('current_config.' + name, sha(local(root, root, name)) == digest)
        input_hashes = {p: h for p, h in snap['files'].items() if p.startswith('inputs/')}
        check('run_inputs_match', data['input_sha256'] == input_hashes)
        for name, digest in run['output_sha256'].items():
            check('run_output.' + Path(name).name, sha(local(root, root, name)) == digest)
        report = read(report_path)
        if 'regeneration' in data.get('traceability',{}):
            report = regenerated.result_view(root)
        check('report_identity_and_acceptance', report['run_id'] == run['id'] and report['human_acceptance'] is False)
        check('run_parameters', report['parameters'] == run['parameters'])
        check('cleanup_does_not_claim_rerun', data['cleanup']['business_rerun'] is False)
        commit = run['source_commit']
        check('immutable_history_commit', isinstance(commit, str) and re.fullmatch(r'[0-9a-f]{40}', commit) is not None)
        if current_run:
            check_current_trace(root, case, data, report, snap, check)
        else:
            repository = 'https://github.com/Cyberdog-AI-Lab/ai-employee-kit'
            base = f'{repository}/blob/{commit}/sample/{case}/records'
            check('historical_record_locations', run['records_url'] == f'{repository}/tree/{commit}/sample/{case}/records'
                  and run['manifest_url'] == f"{base}/runs/{run['id']}/run-manifest.json"
                  and run['independent_verification']['url'] == f"{base}/verification/{run['id']}/independent.json")
            historical = run['independent_verification']
            check('historical_summary_shape', historical['passed_at_source_commit'] is True
                  and type(historical['checks']) is int and historical['checks'] > 0
                  and isinstance(historical['sha256'], str) and re.fullmatch(r'[0-9a-f]{64}', historical['sha256']) is not None)
        executed = run['executed_definition_sha256']
        check('executed_configuration_hash_format', all(isinstance(x, str) and re.fullmatch(r'[0-9a-f]{64}', x) is not None for x in executed.values()))
        if current_run:
            recorded = report['definition_sha256']
        elif case == 'sales':
            recorded = {row['file']:row['sha256'] for row in report['definition_hashes']}
        elif case == 'minutes':
            recorded = report['definition']['hashes']
        else:
            recorded = {name:row['sha256'] for name,row in report['definition_files'].items()}
        # Historical definition paths need not exist in today's package. Bind
        # ALL entries recorded by the original report, not merely current ones.
        principal = {'AGENTS.md'} | {p for p in expected_configs if p.endswith('/SKILL.md')}
        check('executed_configuration_coverage', set(executed) == set(recorded))
        check('report_executed_definition_binding', principal <= set(recorded) and executed == recorded)
        if current_run:
            reported_inputs = report['input_sha256']
            input_rows = reported_inputs
        elif case == 'sales':
            input_rows = report['input_files']
            reported_inputs = {row['file']:row['sha256'] for row in input_rows}
        elif case == 'minutes':
            input_rows = report['input_files']
            reported_inputs = {row['path']:row['sha256'] for row in input_rows}
        else:
            input_rows = report['inputs']
            reported_inputs = {name:row['sha256'] for name,row in input_rows.items()}
        check('report_input_binding', len(input_rows) == len(reported_inputs) and reported_inputs == input_hashes)
        if not current_run:
            check('minimal_records', set(p for p in snap['files'] if p.startswith('records/')) == {'records/definition.md'})
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        check('validation_completed', False, str(exc))
    return {'case': case, 'all_passed': all(x['passed'] for x in checks), 'checks': checks}


def verify(root):
    root = Path(root).resolve()
    sample = root / 'sample'
    actual = sorted(p.name for p in sample.iterdir() if p.is_dir())
    checks = [{'name': 'one_direct_folder_per_employee', 'passed': actual == sorted(CASES), 'actual': actual}]
    results = {case: check_case(sample / case, case) for case in CASES}
    return {'all_passed': all(c['passed'] for c in checks) and all(r['all_passed'] for r in results.values()),
            'scope': __doc__, 'saved_samples_only': True, 'checks': checks, 'results': results,
            'recognition_verified_by_this_script': False, 'historical_evidence_fetched': False, 'business_recomputed': False, 'human_acceptance': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=HERE.parent)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = verify(args.root)
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        args.output.write_text(rendered)
        print(json.dumps({'all_passed': result['all_passed'], 'checks': sum(len(r['checks']) for r in result['results'].values()) + len(result['checks']), 'output': str(args.output)}))
    else:
        print(rendered, end='')
    return 0 if result['all_passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
