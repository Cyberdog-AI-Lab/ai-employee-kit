#!/usr/bin/env python3
"""Regressions for the direct employee layout and provenance bindings.

Use real, small minutes fixtures copied into temporary directories. No AI work,
network, external software, or user data is run. Explicit checks survive python -O.
"""
from pathlib import Path
import argparse
import importlib.util
import json
import shutil
import sys
import tempfile
import traceback

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('samples', HERE / 'verify_samples.py')
samples = importlib.util.module_from_spec(spec)
spec.loader.exec_module(samples)


def require(value, message):
    if not value:
        raise AssertionError(message)


def reseal(root):
    path = root / 'bundle-manifest.json'
    data = samples.read(path)
    data.update(samples.copy.snapshot(root))
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def change_json(path, mutate):
    data = samples.read(path)
    mutate(data)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--temp-root', type=Path, help='fixture parent; default OS temporary directory outside KIT')
    parser.add_argument('--sample-root', type=Path, default=HERE.parent / 'sample',
                        help='sample directory; a preserved historical bundle can exercise legacy evidence')
    args = parser.parse_args()
    if args.temp_root is None and Path(tempfile.gettempdir()).resolve().is_relative_to(HERE.parent):
        parser.error('Default temporary directory must be outside KIT; set --temp-root')
    results = []
    template = args.sample_root.resolve() / 'minutes'
    metadata = samples.read(template / 'sample.json')
    current = metadata['latest_run'].get('evidence_kind') == 'local-native'
    regenerated = 'regeneration' in metadata.get('traceability', {})
    reference = next((template / '.claude/skills').glob('*/references/*.md'))
    reference_name = str(reference.relative_to(template))
    connection = next((template / '.agents/skills').iterdir()).relative_to(template)
    primary = metadata['latest_run'].get('primary_output', 'outputs/' + metadata['latest_run']['id'] + '/report.html')

    def copy_governing_sources(kit, employee):
        stage_path = employee / 'records/regeneration-v004.json'
        if not stage_path.exists():
            return
        for name in samples.read(stage_path)['source_sha256']:
            if name.startswith('.claude/skills/impeccable/'):
                continue
            target = kit / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(args.sample_root.resolve().parent / name, target)

    def run(name, mutate, failure, seal=True):
        with tempfile.TemporaryDirectory(prefix='employee-sample-test-', dir=args.temp_root) as directory:
            root = Path(directory) / 'sample/minutes'
            shutil.copytree(template, root, symlinks=True)
            copy_governing_sources(Path(directory), root)
            try:
                mutate(root)
                if seal:
                    reseal(root)
                result = samples.check_case(root, 'minutes')
                failed = [x['name'] for x in result['checks'] if not x['passed']]
                if failure is None:
                    require(result['all_passed'], repr(failed))
                else:
                    require(not result['all_passed'] and failure in failed, repr(failed))
                results.append({'case': name, 'passed': True, 'detected': failed})
            except Exception:
                results.append({'case': name, 'passed': False, 'error': traceback.format_exc()})

    run('complete_employee_stands_alone', lambda w: None, None)
    run('inert_AGENTS_name_is_not_a_config', lambda w: (w / 'AGENTS.md').rename(w / 'employee-agents.sample.md'), 'native_employee_structure')
    run('missing_Codex_discovery_connection', lambda w: (w / connection).unlink(), 'native_employee_structure')
    run('README_cannot_route_to_another_employee', lambda w: (w / 'README.md').write_text('[real config](../AGENTS.md)'), 'employee_local_markdown_links')
    run('missing_hearing_record', lambda w: (w / 'interview.md').unlink(), 'required.interview.md')
    run('modified_output_even_with_fresh_bundle_hash', lambda w: (w / primary).write_text('changed'), 'run_output.' + Path(primary).name)
    run('modified_config_even_with_fresh_bundle_hash', lambda w: (w / 'AGENTS.md').write_text((w / 'AGENTS.md').read_text() + '\nNew policy.\n'), 'current_config.AGENTS.md')
    run('modified_skill_reference_even_with_fresh_bundle_hash', lambda w: (w / reference_name).write_text('Changed business input contract.\n'), 'current_config.' + reference_name)
    run('modified_input_even_with_fresh_bundle_hash', lambda w: (w / 'inputs/README.md').write_text('changed'), 'run_inputs_match')
    if not current:
        run('historical_summary_must_remain_unambiguous', lambda w: change_json(w / 'sample.json', lambda d: d['latest_run']['independent_verification'].update(passed_at_source_commit=False)), 'historical_summary_shape')
    run('archived_evidence_requires_immutable_commit', lambda w: change_json(w / 'sample.json', lambda d: d['latest_run'].update(source_commit='main')), 'immutable_history_commit')
    run('evidence_cannot_route_to_invented_publication', lambda w: change_json(w / 'sample.json', lambda d: d['latest_run'].update(manifest_url='https://example.invalid/')), 'current_run_has_no_fictitious_published_evidence' if current else 'historical_record_locations')
    run('latest_report_must_remain_bound_to_executed_definition', lambda w: change_json(w / 'sample.json', lambda d: d['latest_run']['executed_definition_sha256'].update({'AGENTS.md':'0'*64})), 'report_executed_definition_binding')
    dependency = 'CLAUDE.md' if current else 'records/runtime-v001/definition-manifest.json'
    run('cannot_drop_executed_definition_dependency', lambda w: change_json(w / 'sample.json', lambda d: d['latest_run']['executed_definition_sha256'].pop(dependency)), 'executed_configuration_coverage')
    def replace_input_and_its_current_hash(w):
        p = w / 'inputs/README.md'
        p.write_text('Changed input, with a rewritten current metadata hash.\n')
        change_json(w / 'sample.json', lambda d: d['input_sha256'].update({'inputs/README.md':samples.sha(p)}))
    run('report_input_binding_survives_resealed_metadata', replace_input_and_its_current_hash, 'report_input_binding')
    run('cleanup_cannot_claim_business_rerun', lambda w: change_json(w / 'sample.json', lambda d: d['cleanup'].update(business_rerun=True)), 'cleanup_does_not_claim_rerun')
    run('parameters_must_match_latest_report', lambda w: change_json(w / 'sample.json', lambda d: d['latest_run']['parameters'].update(as_of='2026-01-01')), 'run_parameters')
    run('sample_cannot_claim_human_acceptance', lambda w: change_json(w / 'sample.json', lambda d: d.update(human_acceptance=True)), 'human_acceptance_not_claimed')
    run('mismatched_run_id', lambda w: change_json(w / 'sample.json', lambda d: d['latest_run'].update(id='wrong-run')), 'latest_run_directly_inside_employee')
    run('tamper_without_resealing_bundle', lambda w: (w / 'README.md').write_text('changed'), 'bundle_all_entries_and_hashes', seal=False)

    if current and not regenerated:
        run('simulated_respondent_cannot_become_human', lambda w: change_json(w / 'records/dialogue.json', lambda d: d['provenance'].update(human_respondent=True)), 'dialogue_identity_and_simulation')
        run('simulated_answer_cannot_become_confirmed', lambda w: change_json(w / 'records/answers.json', lambda d: d['rows'][0].update(state='confirmed')), 'no_simulated_answer_promoted')
        run('missing_answer_id_detected', lambda w: change_json(w / 'records/answers.json', lambda d: d['rows'].pop()), 'answer_42_id_coverage')
        run('invented_original_utterance_detected', lambda w: change_json(w / 'records/answers.json', lambda d: d['rows'][0]['source_refs'].append('minutes-A99')), 'answer_original_utterance_references')
        run('generated_body_must_follow_frozen_answer', lambda w: change_json(w / 'records/answers.json', lambda d: d['rows'][0].update(value='A different business purpose.')), 'answer_to_generated_body')
        frozen_answer = samples.read(template / 'sample.json')['traceability']['handoff_bindings']['records/answers.json']
        run('frozen_handoff_hash_cannot_move', lambda w: change_json(w / 'records/handoff.json', lambda d: d['files'].update({frozen_answer:'0'*64})), 'frozen_interview_binding')
        run('generated_definition_set_cannot_be_empty', lambda w: change_json(w / 'records/generation.json', lambda d: d.update(definition_sha256={})), 'generation_definition_coverage')
        run('actual_execution_model_is_bound', lambda w: change_json(w / 'records/execution.json', lambda d: d.update(model='different-model')), 'new_execution_provenance')
        run('execution_requires_preserved_inputs', lambda w: change_json(w / 'records/execution.json', lambda d: d['input_after'].update({'inputs/README.md':'0'*64})), 'execution_input_preservation')
        run('independent_checks_must_pass', lambda w: change_json(w / 'records/verification.json', lambda d: d['checks'][0].update(passed=False)), 'current_independent_result_binding')
        run('independent_check_count_cannot_be_invented', lambda w: change_json(w / 'sample.json', lambda d: d['latest_run']['independent_verification'].update(checks=999999)), 'current_independent_result_binding')
        run('unlisted_record_cannot_disappear_from_audit', lambda w: (w / 'records/unlisted.json').write_text('{}'), 'current_evidence_coverage')

    if 'definition_review' in metadata:
        review = metadata['definition_review']
        run('added_reply_remains_a_simulation',
            lambda w: change_json(w / review['interview'], lambda d: d.update(human_acceptance=True)),
            'review_trial_scope')
        run('trial_keeps_the_original_words',
            lambda w: (w / 'interview.md').write_text('短い要約に置換しました。'),
            'review_transcript_in_order')
        run('trial_uses_the_recorded_business_result',
            lambda w: change_json(w / review['generation'],
                                  lambda d: d['presentation'].update(source_sha256='0' * 64)),
            'review_presentation_bound')
        run('trial_html_has_its_own_integrity_check',
            lambda w: (w / review['presentation']).write_text('<p>変更</p>'),
            'review_presentation_bound')

    if regenerated:
        # Detailed v004 raw-dialogue, child-reference and UI-projection negative
        # cases are in test_regeneration_v004.py; retain shared envelope tests here.
        run('actual_execution_model_is_bound', lambda w: change_json(w / 'records/execution.json', lambda d: d.update(model='different-model')), 'new_execution_provenance')
        run('execution_requires_preserved_inputs', lambda w: change_json(w / 'records/execution.json', lambda d: d['input_after'].update({'inputs/README.md':'0'*64})), 'execution_input_preservation')
        run('independent_checks_must_pass', lambda w: change_json(w / 'records/verification.json', lambda d: d['checks'][0].update(passed=False)), 'current_independent_result_binding')
        run('independent_check_count_cannot_be_invented', lambda w: change_json(w / 'sample.json', lambda d: d['latest_run']['independent_verification'].update(checks=999999)), 'current_independent_result_binding')
        run('unlisted_record_cannot_disappear_from_audit', lambda w: (w / 'records/unlisted.json').write_text('{}'), 'current_evidence_coverage')

    with tempfile.TemporaryDirectory(prefix='employee-layout-test-', dir=args.temp_root) as directory:
        root = Path(directory)
        shutil.copytree(args.sample_root, root / 'sample', symlinks=True)
        for employee in (root / 'sample').iterdir():
            if employee.is_dir():
                copy_governing_sources(root, employee)
        try:
            before = samples.verify(root)
            require(before['all_passed'], 'Complete fixture did not pass')
            (root / 'sample/workspaces').mkdir()
            shutil.move(root / 'sample/minutes', root / 'sample/workspaces/minutes')
            after = samples.verify(root)
            require(not after['all_passed'] and not after['checks'][0]['passed'], 'Legacy split layout was accepted')
            require(not after['results']['minutes']['all_passed'], 'Direct minutes root was optional')
            results.append({'case': 'legacy_workspaces_detour_is_rejected', 'passed': True})
        except Exception:
            results.append({'case': 'legacy_workspaces_detour_is_rejected', 'passed': False, 'error': traceback.format_exc()})
    report = {'all_passed': all(x['passed'] for x in results), 'summary': {'total': len(results), 'passed': sum(x['passed'] for x in results)}, 'cases': results, 'human_acceptance': False, 'scope': __doc__}
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        args.output.write_text(rendered)
        print(json.dumps({k: report[k] for k in ('all_passed', 'summary')}))
    else:
        print(rendered, end='')
    return 0 if report['all_passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
