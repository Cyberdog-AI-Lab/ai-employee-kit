"""Check a revised definition and presentation independently of the original business run."""
import hashlib
import json
from pathlib import PurePosixPath


def previous_presentations(record):
    if 'previous_presentations' in record:
        return record['previous_presentations']
    return [record['previous_presentation']] if 'previous_presentation' in record else []


def check_review(root, data, check, local, read, sha):
    review = data['definition_review']
    files = data['traceability']['files']
    run = data['latest_run']

    def record(key):
        path = review[key]
        if not path.startswith('records/') or path not in files:
            raise ValueError('Unregistered review record: ' + path)
        return read(local(root, root, path))

    gen, extra, handoff = (record(key) for key in ('generation', 'interview', 'handoff'))
    display_path = read(local(root, root, data['traceability']['contract']))['display']['path']
    base = read(local(root, root, display_path))['utterances']
    ledger = read(local(root, root, extra['base_ledger']))
    check('review_trial_scope', gen['case'] == extra['case'] == handoff['case'] == data['case']
          and gen['version'] == extra['version'] == handoff['version'] == data['definition_version']
          and all(r['human_acceptance'] is False and r['simulation'] is True
                  and r['normal_confirmed_count'] == 0 for r in (gen, extra, handoff))
          and gen['business_rerun'] is ('business_replay' in gen))
    check('review_source_handoff', review['sha256'] == files[review['generation']]
          and gen['handoff_sha256'] == files[review['handoff']]
          and handoff['ledger_delta'] == review['interview']
          and handoff['ledger_delta_sha256'] == files[review['interview']]
          and handoff['base_handoff_sha256'] == files[handoff['base_handoff']]
          and extra['base_display'] == display_path and extra['base_display_sha256'] == files[display_path]
          and extra['base_ledger'] == 'records/answers.json'
          and extra['base_ledger_sha256'] == handoff['ledger_base_sha256'] == files[extra['base_ledger']]
          and handoff['hearing_sha256'] == sha(root / data['hearing_record']))
    sequence = [u['text'] for u in base] + [extra['question'], extra['answer']]
    hearing = (root / data['hearing_record']).read_text()
    # Each utterance must occur after its predecessor, verbatim.
    remaining = hearing
    for text in sequence:
        _, found, remaining = remaining.partition(text) if text else ('', '', '')
        if not found:
            break
    check('review_transcript_in_order', bool(found))
    affected = set(handoff['affected'])
    ids = {u['id'] for u in base if u['role'] == 'respondent_ai'} | {extra['answer_id']}
    ledger_rows = ledger['rows'] if 'rows' in ledger else ledger['entries']
    check('review_scoped_ledger', len(ledger_rows) == 42 and affected == set(extra['updates']) == {'SKL-007','SKL-008'}
          and extra['answer_id'] not in {u['id'] for u in base}
          and all(row['state'] == 'proposed' and extra['answer_id'] in row['source_refs']
                  and set(row['source_refs']) <= ids for row in extra['updates'].values()))
    check('review_current_definition', gen['definition_sha256'] == data['current_definition_sha256'])
    prior = gen['prior_files']
    historical = run['executed_definition_sha256']
    check('review_preserves_executed_definition', set(prior) == {p for p in historical if historical[p] != gen['definition_sha256'][p]}
          and all(p.startswith('records/pre-review/') and p in files and files[p] == historical[key]
                  for key, p in prior.items()))
    art = gen['presentation']
    path = PurePosixPath(review['presentation'])
    history = previous_presentations(review)
    history_paths = [entry['path'] for entry in history]
    check('review_previous_presentation_preserved', history == previous_presentations(gen)
          and len(set(history_paths)) == len(history_paths)
          and all(PurePosixPath(entry['path']).parent == path.parent
                  and PurePosixPath(entry['path']).suffix == '.html' and entry['path'] != str(path)
                  and entry['path'] not in run['output_sha256']
                  and entry['sha256'] == sha(local(root, root, entry['path'])) for entry in history))
    check('review_presentation_bound', art['source_run'] == run['id'] and str(path) == art['path']
          and path.parent == PurePosixPath('outputs', run['id']) and path.suffix == '.html'
          and str(path) not in run['output_sha256']
          and art['sha256'] == review['presentation_sha256'] == sha(local(root, root, str(path)))
          and art['source'] == run['report_path'] and art['source_sha256'] == run['output_sha256'][art['source']]
          and art['renderer_sha256'] == sha(local(root, root, art['renderer'])))
    if 'business_replay' in gen:
        replay = gen['business_replay']
        archived = read(local(root, root, art['source']))
        archived['created_at_utc'] = replay['created_at_utc']
        replay_bytes = (json.dumps(archived, ensure_ascii=False, indent=2) + '\n').encode()
        inputs = replay['archived_data_sha256']
        check('review_replay_binding', replay['parameters'] == run['parameters']
              and replay['input_sha256'] == data['input_sha256']
              and replay['processor_sha256'] == sha(local(root, root, replay['processor']))
              and replay['checker_sha256'] == files['records/independent-business.py']
              and replay['definition_sha256'] == gen['definition_sha256']
              and replay['fresh_result_sha256'] == hashlib.sha256(replay_bytes).hexdigest()
              and art['source'] in inputs and all(run['output_sha256'].get(p) == v for p,v in inputs.items())
              and replay['checks_passed'] > 0 and replay['human_acceptance'] is False)
    if 'original_interview' in gen:
        saved = gen['original_interview']
        check('review_retains_previous_hearing', saved == 'records/pre-review/interview.md.txt' and saved in files)
        return {**prior, 'interview.md': saved}
    return prior
