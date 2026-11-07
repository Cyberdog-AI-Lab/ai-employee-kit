"""Strict additive contract for frozen sequential AI interview records.

Raw records are immutable sources. A deterministic projection is display data,
never a new interview or evidence of business execution. No employee work runs.
"""
from pathlib import Path
import hashlib
import json
import re

SCHEMA = 'sequential-interview-v003'
CASE_IDS = {'sales':'case01', 'minutes':'case02', 'reconciliation':'case03'}
ITEMS = {f'{p}-{n:03}' for p,c in [('EMP',13),('SKL',13),('FIX',9),('GEN',7)] for n in range(1,c+1)}
PARAM_FIELDS = {'name','type','unit','required','acquisition','validation','missing_action'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def pointer(value, path):
    if not isinstance(path, str) or not path.startswith('/'):
        raise ValueError('Expected an explicit JSON pointer')
    for key in path[1:].split('/'):
        key = key.replace('~1','/').replace('~0','~')
        value = value[int(key)] if isinstance(value,list) else value[key]
    return value


def source_refs(entry):
    return entry.get('effective_source_ref', entry.get('source_ref', []))


def projection(dialogue, answers):
    """Lossless navigation projection: all omitted metadata stays in raw files."""
    utterances, mapping = [], []
    for i, turn in enumerate(dialogue['turns']):
        for role, identifier, location in [
            ('interviewer_ai', f'{dialogue["case"]}:question:{turn["turn"]:03}', f'/turns/{i}/question/text'),
            ('respondent_ai', turn['answer_id'], f'/turns/{i}/answer_text')]:
            sequence = len(utterances)+1
            utterances.append({'id':identifier,'sequence':sequence,'turn':turn['turn'],
                               'role':role,'text':pointer(dialogue,location),
                               'id_origin':'original answer_id' if role=='respondent_ai' else 'derived case/turn index'})
            mapping.append({'view':f'/utterances/{sequence-1}/text','source':'dialogue','pointer':location})
    rows = []
    for i, entry in enumerate(answers['entries']):
        rows.append({'id':entry['id'],'scope':entry['scope'],'state':entry['status'],
                     'value':entry.get('effective_summary'), 'source_refs':source_refs(entry),
                     'output':entry['output_position'],'unresolved':entry['unresolved']})
        for target, original in [('value','effective_summary'),('state','status'),('output','output_position')]:
            mapping.append({'view':f'/rows/{i}/{target}','source':'answers','pointer':f'/entries/{i}/{original}'})
    return {'schema':SCHEMA,'kind':'mechanical-display-projection','human_acceptance':False,
            'utterances':utterances,'rows':rows,'parameters':answers['runtime_parameters'],
            'mapping':mapping,'raw_metadata_retained':True}


def valid_refs(refs, case_id, ids):
    if not isinstance(refs,list) or not all(isinstance(r,str) for r in refs):
        return False
    # Both old and new namespaces are utterances, never document references.
    return all((r.startswith(case_id+':answer:') and r in ids)
               if re.match(r'case\d+:|(?:sales|minutes|reconciliation)-[QA]',r) else True
               for r in refs)


def check_interview(root, case, data, snap, check, local, prior_definition_sha256=None):
    """Validate raw, display, generation bindings; return bound generation data."""
    trace=data['traceability']
    check('v003_explicit_schema',trace['schema']==SCHEMA)
    contract=read(local(root,root,trace['contract']))
    check('v003_contract_identity',contract['schema']==SCHEMA and contract['case']==case
          and contract['human_acceptance'] is False)
    raw=contract['raw']; required={'dialogue','answers','handoff','interview','generation','freeze'}
    check('v003_raw_coverage',set(raw)==required and len({x['path'] for x in raw.values()})==len(raw))
    paths={name:local(root,root,item['path']) for name,item in raw.items()}
    for name,item in raw.items():
        check('v003_raw_hash.'+name,sha(paths[name])==item['sha256'])
    dialogue,answers,handoff,generation,freeze=(read(paths[n]) for n in ['dialogue','answers','handoff','generation','freeze'])
    case_id=CASE_IDS[case]
    frozen={r['path']:r['sha256'] for r in freeze['files']}
    check('v003_freeze_unique',len(frozen)==len(freeze['files']))
    check('v003_frozen_binding',all(frozen.get(raw[n]['original_name'])==sha(paths[n])
                                   for n in ['dialogue','answers','handoff','interview']))
    check('v003_handoff_binding',handoff['answers_sha256']==sha(paths['answers'])
          and handoff['dialogue_sha256']==sha(paths['dialogue'])
          and handoff['answers_version']==answers['version']
          and handoff['case']==answers['case']==dialogue['case']==case_id)
    turns=dialogue['turns']; ids={t['answer_id'] for t in turns}
    prior_count=0;prior_frozen={}
    if 'prior_frozen_sources' in contract:
        previous=contract['prior_frozen_sources']
        check('v003_prior_source_coverage',set(previous)=={'freeze','dialogue'})
        for name,item in previous.items():
            path=local(root,root,item['path'])
            check('v003_prior_source_hash.'+name,sha(path)==item['sha256']==frozen.get(item['original_name']))
        previous_freeze=read(local(root,root,previous['freeze']['path']))
        prior_frozen={r['path']:r['sha256'] for r in previous_freeze['files']}
        previous_dialogue=read(local(root,root,previous['dialogue']['path']))
        prior_count=len(previous_dialogue['turns'])
        check('v003_prior_dialogue_preserved',0<prior_count<len(turns)
              and previous_dialogue['case']==case_id and turns[:prior_count]==previous_dialogue['turns']
              and prior_frozen.get('dialogue.json')==previous['dialogue']['sha256']
              and len(prior_frozen)==len(previous_freeze['files']))
    turn_files=contract['turn_files']
    check('v003_turn_source_coverage',set(turn_files)=={str(t['turn']) for t in turns})
    check('dialogue_identity_and_simulation',dialogue['simulation'] is True
          and dialogue['human_participant'] is False and len(ids)==len(turns)>0
          and [t['turn'] for t in turns]==list(range(1,len(turns)+1))
          and all(t['answer_id']==f'{case_id}:answer:{t["turn"]:03}' for t in turns))
    for turn in turns:
        q,a=turn['question'],turn['answer_payload']
        source_freeze=prior_frozen if turn['turn']<=prior_count else frozen
        original=turn_files[str(turn['turn'])]
        qp=local(root,root,original['question']);ap=local(root,root,original['answer'])
        check(f'v003_original_turn_bytes.{turn["turn"]}',q==read(qp) and a==read(ap)
              and sha(qp)==turn['question_sha256'] and sha(ap)==turn['answer_sha256'])
        check(f'v003_original_turn.{turn["turn"]}',q['case']==a['case']==case_id
              and q['turn']==a['turn']==turn['turn'] and a['text']==turn['answer_text']
              and bool(q['text'].strip()) and bool(a['text'].strip())
              and q['simulation'] is True and a['human_respondent'] is False and a['human_acceptance'] is False
              and q['native_session_id']!=a['native_session_id']
              and bool(q['native_session_id']) and bool(a['native_session_id'])
              and turn['question_sha256']==a['question_sha256']
              and source_freeze.get(f'turn-{turn["turn"]:03}-question.json')==turn['question_sha256']
              and source_freeze.get(f'turn-{turn["turn"]:03}-answer-original.json')==turn['answer_sha256'])
    display=read(local(root,root,contract['display']['path']))
    check('v003_display_hash',sha(local(root,root,contract['display']['path']))==contract['display']['sha256'])
    expected=projection(dialogue,answers)
    check('v003_display_original_text',display.get('utterances')==expected['utterances'])
    check('v003_display_mapping',display.get('mapping')==expected['mapping'])
    check('v003_display_ledger',display.get('rows')==expected['rows'] and display.get('parameters')==expected['parameters'])
    check('v003_display_provenance',display.get('schema')==SCHEMA
          and display.get('kind')=='mechanical-display-projection' and display.get('human_acceptance') is False
          and display.get('raw_metadata_retained') is True)
    entries=answers['entries'];rows={r['id']:r for r in entries}
    check('answer_42_id_coverage',len(entries)==len(rows)==42 and set(rows)==ITEMS)
    check('no_simulated_answer_promoted',answers['simulation'] is True and answers['human_acceptance'] is False
          and answers['confirmed_count']==0 and all(e['status']!='confirmed' for e in entries))
    check('answer_original_utterance_references',all(valid_refs(source_refs(e),case_id,ids)
          and valid_refs(e.get('source_ref',[]),case_id,ids)
          and all(valid_refs([a['source_ref']],case_id,ids) for a in e.get('assertions',[])) for e in entries))
    registry=answers['skill_registry'];check('v003_single_skill_registry',len(registry)==1)
    skill_key,slug=registry[0]['skill_key'],registry[0]['slug'];skill=f'.claude/skills/{slug}/SKILL.md'
    texts={'EMP':(root/'AGENTS.md').read_text(),'SKL':(root/skill).read_text()}
    if contract.get('producer_layout')=='sales-v004-supplement':
        check_supplement_conversion(root,dialogue,answers,generation,contract,check,local,prior_definition_sha256)
    else:
        check('answer_to_generated_body',all(e.get('effective_summary') in texts[e['id'][:3]]
              for e in entries if e['id'].startswith(('EMP','SKL')) and isinstance(e.get('effective_summary'),str)))
    params=answers['runtime_parameters'];parent=rows['SKL-004']
    check('parameter_children_traced',bool(params) and parent['scope']==skill_key
          and parent['output_position']==skill+'#skl-004'
          and len({(p['skill_key'],p['parent'],p['key']) for p in params})==len(params)
          and all(p['skill_key']==skill_key and p['parent']=='SKL-004' and bool(p['key'])
          and p['status']!='confirmed' and p['value'] is None and not p['definition_gaps']
          and p['output_position']==skill+'#skl-004/'+p['key'] and p['key'] in texts['SKL']
          and bool(p['missing_action']) and set(p['subelements'])==PARAM_FIELDS
          and all(s['status']!='confirmed' and s['value']==p[n]
                  and s['output_position']==p['output_position']+'/'+n for n,s in p['subelements'].items()) for p in params))
    check('parameter_original_utterance_references',all(valid_refs(p['source_ref'],case_id,ids)
          and bool(p['source_ref']) and valid_refs([p['parent_answer_ref']],case_id,ids)
          and p['parent_answer_ref'] in source_refs(parent)
          and all(valid_refs(s['source_ref'],case_id,ids) and bool(s['source_ref']) for s in p['subelements'].values()) for p in params))
    # Named pointer mapping handles recorded producer layouts without rewriting
    # the producer's source. Each normalized value must equal that actual field.
    mapping=contract['generation_fields']
    needed={'dialogue_sha256','answers_sha256','handoff_sha256','definition_sha256','input_sha256',
            'normal_confirmed_count','human_acceptance'}
    check('v003_generation_field_coverage',set(mapping)==needed)
    expected_mapping={name:('/source_originals/'+name.removesuffix('_sha256')+'.json/sha256'
                            if 'source_originals' in generation and name in {'dialogue_sha256','answers_sha256','handoff_sha256'}
                            else '/original_'+name if 'original_'+name in generation else '/'+name)
                      for name in needed}
    check('v003_generation_pointer_mapping',mapping==expected_mapping)
    bound={name:pointer(generation,path) for name,path in mapping.items()}
    check('frozen_interview_binding',all(bound[n+'_sha256']==sha(paths[n]) for n in ['dialogue','answers','handoff'])
          and trace['handoff_bindings']=={raw[n]['path']:raw[n]['original_name'] for n in ['dialogue','answers','interview']})
    check('v003_generation_state',bound['normal_confirmed_count']==0 and bound['human_acceptance'] is False)
    for name in ['dialogue','answers','handoff']:
        check('v003_generated_record_binding.'+name,
              generation[name+'_sha256']==sha(local(root,root,'records/'+name+'.json')))
    if 'conversion_sha256' in generation:
        check('v003_producer_conversion_binding',generation['conversion_sha256']==sha(local(root,root,'records/conversion.json')))
        check_producer_conversion(root,dialogue,answers,check,local)
    return bound


def check_producer_conversion(root, dialogue, answers, check, local):
    """Validate the producer's additive presentation without replacing its source."""
    converted_d=read(root/'records/dialogue.json');converted_a=read(root/'records/answers.json')
    conversion=read(root/'records/conversion.json')
    check('v003_producer_original_recovery',all(converted_d.get(k)==v for k,v in dialogue.items())
          and all(converted_a.get(k)==v for k,v in answers.items()))
    hashes=conversion['source_hashes']; originals=conversion['source_originals']
    check('v003_producer_source_bindings',set(hashes)==set(originals)
          and all(sha(local(root,root,path))==hashes[name] for name,path in originals.items()))
    expected=projection(dialogue,answers)['utterances'];actual=converted_d['utterances']
    check('v003_producer_utterance_projection',len(actual)==len(expected) and all(
          all(a[k]==e[k] for k in ['id','sequence','turn','text'])
          and a['role']==('simulated_respondent_ai' if e['role']=='respondent_ai' else e['role'])
          and a['human'] is False and a['source_pointer']==f'/turns/{i//2}/'+('answer_text' if i%2 else 'question/text')
          for i,(a,e) in enumerate(zip(actual,expected))))
    mapping=conversion['turns_to_utterances'];turns=dialogue['turns']
    check('v003_producer_conversion_map',len(mapping)==len(turns) and all(
          m['source_turn_pointer']==f'/turns/{i}' and m['turn']==t['turn']
          and m['question_id']==f'{dialogue["case"]}:question:{t["turn"]:03}'
          and m['answer_id']==t['answer_id'] and m['target_sequences']==[i*2+1,i*2+2]
          for i,(m,t) in enumerate(zip(mapping,turns))))
    rows=converted_a['rows'];entries=answers['entries']
    check('v003_producer_ledger_recovery',len(rows)==len(entries) and all(
          r['source_entry']==e and r['source_entry_pointer']==f'/entries/{i}'
          and r['id']==e['id'] and r['state']==e['status'] and r['source_refs']==source_refs(e)
          for i,(r,e) in enumerate(zip(rows,entries))))


def check_supplement_conversion(root, dialogue, answers, generation, contract, check, local, prior_definition_sha256=None):
    """Exact sales-v004 producer layout, including explicitly recorded AI rendering.

    This validates bytes, references and mapped text, not the semantic adequacy
    of AI paraphrases. That remains a separately preserved independent review.
    """
    artifacts=contract['producer_artifacts']
    check('v003_supplement_artifact_coverage',set(artifacts)=={
        'records/conversion.json','records/output-correspondence.json','records/rendering-decisions.json'})
    check('v003_supplement_artifact_hashes',all(sha(local(root,root,p))==h for p,h in artifacts.items()))
    conversion=read(root/'records/conversion.json'); mapping=read(root/'records/output-correspondence.json')
    decisions=read(root/'records/rendering-decisions.json'); originals=generation['source_originals']
    check('v003_supplement_original_hashes',conversion['originals']==originals and all(
        sha(local(root,root,o['bundled_path']))==o['sha256'] for o in originals.values()))
    d=read(root/'records/dialogue.json');a=read(root/'records/answers.json');h=read(root/'records/handoff.json')
    check('v003_supplement_original_recovery',all(d.get(k)==v for k,v in dialogue.items())
          and all(a.get(k)==v for k,v in answers.items()) and all(h.get(k)==v for k,v in read(root/originals['handoff.json']['bundled_path']).items()))
    check('v003_supplement_adapter_hashes',all(sha(local(root,root,p))==v for p,v in conversion['adapter_files'].items())
          and all(sha(local(root,root,p))==sha(local(root,root,v)) for p,v in conversion['handoff_bindings'].items()))
    expected=projection(dialogue,answers)['utterances'];actual=d['utterances'];cm=conversion['dialogue']['mapping']
    check('v003_supplement_utterances',len(actual)==len(expected) and all(
          all(x[k]==e[k] for k in ['id','sequence','turn','text']) and x['human'] is False
          and x['role']==('respondent' if i%2 else 'interviewer')
          and x['source_pointer']==f'/turns/{i//2}/'+('answer_text' if i%2 else 'question/text')
          and x['native_session_id']==dialogue['turns'][i//2]['answer_payload' if i%2 else 'question']['native_session_id']
          for i,(x,e) in enumerate(zip(actual,expected))))
    check('v003_supplement_conversion_map',len(cm)==len(expected) and all(
          x['id']==e['id'] and x['source_pointer']==f'/turns/{i//2}/'+('answer_text' if i%2 else 'question/text')
          and x['text_sha256']==hashlib.sha256(e['text'].encode()).hexdigest() for i,(x,e) in enumerate(zip(cm,expected))))
    entries=answers['entries'];mapped=mapping['entries'];rows=a['rows'];ids={t['answer_id'] for t in dialogue['turns']}
    check('v003_supplement_correspondence_coverage',len(mapped)==len(rows)==len(entries)==42
          and {x['id'] for x in mapped}==ITEMS)
    check('v003_supplement_correspondence_source',all(
          x['id']==e['id'] and x['original_pointer']==f'/entries/{i}' and x['source_state']==e['status']
          and x['skill_key']==(e['scope'] if e['id'].startswith('SKL') else None)
          and x['W_output']==('records/definition.md#'+e['id'].lower() if e['id'].startswith('GEN') and e['output_position']=='<record-root>/definition.md' else e['output_position']) and valid_refs(x['source_refs'],dialogue['case'],ids)
          and x['unresolved']==e['unresolved'] for i,(x,e) in enumerate(zip(mapped,entries))))
    check('v003_supplement_correspondence_targets',all(
          (prior_definition_sha256.get(x['W_output'].split('#')[0].split(':frontmatter.')[0]) if prior_definition_sha256 is not None else sha(local(root,root,x['W_output'].split('#')[0].split(':frontmatter.')[0])))==x['target_file_sha256'] for x in mapped))
    check('answer_to_generated_body',all(
          (x['generated_value'] is None if x['optional_omitted'] else
           isinstance(x['generated_value'],str) and x['generated_value'] in local(root,root,x['W_output'].split('#')[0].split(':frontmatter.')[0]).read_text())
          for x in mapped if x['id'].startswith(('EMP','SKL'))))
    check('v003_supplement_ledger_map',conversion['answers']['rows']==[
          {'id':e['id'],'index':i,'original_pointer':f'/entries/{i}'} for i,e in enumerate(entries)]
          and all(r['id']==e['id'] and r['state']==e['status'] and r['value']==x['generated_value']
          and r['source_refs']==x['source_refs'] and r['output']==x['W_output']
          and r['original_entry_pointer']==f'/entries/{i}' and r['original_effective_summary']==e['effective_summary']
          and r['rendering_is_not_new_answer'] is True and r['confirmation']==e.get('confirmation')
          for i,(r,e,x) in enumerate(zip(rows,entries,mapped))))
    changed={e['id'] for e,x in zip(entries,mapped) if e['effective_summary']!=x['generated_value']}
    by_id={x['id']:x for x in mapped};provenance=read(root/originals['source-provenance.json']['bundled_path'])
    decision_ids={x['id'] for x in decisions}
    check('v003_supplement_rendering_coverage',changed==decision_ids|{'SKL-004'} and len(decision_ids)==len(decisions))
    source_objects={'answers.json':answers,'dialogue.json':dialogue,'source-provenance.json':provenance}
    def decision_valid(decision):
        locations=decision['from']; locations=locations if isinstance(locations,list) else [locations]
        return (decision['state']=='proposed' and valid_refs(decision['source_refs'],dialogue['case'],ids)
                and set(decision['source_refs'])<=set(by_id[decision['id']]['source_refs'])
                and all(pointer(source_objects[f],ptr) is not None for f,ptr in (v.split('#',1) for v in locations)))
    check('v003_supplement_rendering_sources',all(decision_valid(x) for x in decisions))
    check('v003_supplement_scope_summary',all(by_id[k]['generated_value']==v['summary']
          for k,v in provenance['supplement']['entry_updates'].items()))
    keys=[p['key'] for p in answers['runtime_parameters']]
    check('v003_supplement_parameter_rendering',by_id['SKL-004']['generated_value']==
          next(e['effective_summary'] for e in entries if e['id']=='SKL-004')+
          ' 実行時キーは '+ '、'.join(keys)+'（AIによる形式化）。')
    children=mapping['parameter_children'];expected_children=[(p,n,s) for p in answers['runtime_parameters'] for n,s in p['subelements'].items()]
    check('v003_supplement_parameter_children',len(children)==len(expected_children)
          and conversion['parameter_children']==children and all(
          c['skill_key']==p['skill_key'] and c['parent']=='SKL-004' and c['key']==p['key'] and c['field']==n
          and all(c[k]==s[k] for k in ['value','status','source_ref','output_position'])
          and valid_refs(c['source_ref'],dialogue['case'],ids)
          for c,(p,n,s) in zip(children,expected_children)))


def bound_field(source, binding):
    value=pointer(source,binding['pointer'])
    transform=binding.get('transform','identity')
    if transform=='input_names_to_paths':
        if any(Path(k).is_absolute() or '..' in Path(k).parts or str(Path(k))!=k or '\\' in k for k in value):
            raise ValueError('Invalid frozen input path')
        return {'inputs/'+k:v for k,v in value.items()}
    if transform=='frozen_runtime_definitions':
        inputs=Path(source['parameters']['input_materials'])
        if not inputs.is_absolute() or inputs.name!='inputs':raise ValueError('Invalid frozen input root')
        base=inputs.parent
        if any(not Path(k).is_absolute() or '..' in Path(k).parts or not Path(k).is_relative_to(base) for k in value):
            raise ValueError('Invalid frozen definition path')
        return {str(Path(k).relative_to(base)):v for k,v in value.items()}
    if transform=='output_names_to_declared_final':
        base=Path(source['output_path']);run=source['run_id']
        if not base.is_absolute() or '..' in base.parts or base.name!='final' or base.parent.name!=run or base.parent.parent.name!='outputs':
            raise ValueError('Invalid declared final output directory')
        if not re.fullmatch(r'[A-Za-z0-9_+\-]+',run) or any(Path(k).name!=k or k in ['.','..'] or '\\' in k for k in value):
            raise ValueError('Invalid declared output filename')
        return {'outputs/'+run+'/final/'+k:v for k,v in value.items()}
    if transform=='relative_hash_paths':
        base=Path(pointer(source,binding['root_pointer']))
        if not base.is_absolute():raise ValueError('Expected an absolute recorded runtime cwd')
        result={str(Path(k).relative_to(base)) if Path(k).is_absolute() else k:v for k,v in value.items()}
        if len(result)!=len(value) or any(Path(k).is_absolute() or '..' in Path(k).parts for k in result):
            raise ValueError('Invalid or duplicate relative hash path')
        return result
    if transform=='output_names_to_paths':
        run=pointer(source,binding['run_pointer'])
        if not re.fullmatch(r'[A-Za-z0-9_+\-]+',run):raise ValueError('Invalid run identifier')
        if any(Path(k).name!=k or k in ['.','..'] for k in value):raise ValueError('Expected output filenames only')
        return {'outputs/'+run+'/'+k:v for k,v in value.items()}
    if transform!='identity':raise ValueError('Unsupported record transformation')
    return value


def check_record_bindings(root, execution, verification, check, local):
    """Bind distribution views to small original runtime/verification receipts."""
    required={
        'execution':{'run_id','model','effort','session_id','task_id','dispatch_id','parameters','input_before','input_after','definition_sha256','output_sha256','human_acceptance'},
        'verification':{'run_id','all_passed','checks','input_sha256','definition_sha256','output_sha256'}
    }
    for name,record in [('execution',execution),('verification',verification)]:
        binding=record['source_binding'];path=local(root,root,binding['path']);source=read(path)
        check('v003_'+name+'_source_hash',sha(path)==binding['sha256'])
        fields=binding['fields']
        check('v003_'+name+'_field_coverage',set(fields)==required[name])
        sources={'primary':source}
        if 'related_sources' in binding:
            related=binding['related_sources']
            check('v003_related_source_schema',name=='verification' and binding.get('format')=='sales-final-comparison-v1'
                  and set(related)=={'expected_freeze'})
            for key,item in related.items():
                related_path=local(root,root,item['path']);sources[key]=read(related_path)
                check('v003_related_source_hash.'+key,sha(related_path)==item['sha256']==source['expected_freeze_sha256'])
            expected_fields={k:{'pointer':'/'+k} for k in required['verification']}
            expected_fields['input_sha256'].update(source='expected_freeze',transform='input_names_to_paths')
            expected_fields['definition_sha256'].update(source='expected_freeze',transform='frozen_runtime_definitions')
            expected_fields['output_sha256'].update(transform='output_names_to_declared_final')
            check('v003_related_field_mapping',fields==expected_fields)
        check('v003_'+name+'_source_fields',all(record[k]==bound_field(sources[b.get('source','primary')],b) for k,b in fields.items()))
        conditions=binding['conditions']
        check('v003_'+name+'_source_conditions',bool(conditions)
              and all(pointer(source,c['pointer'])==c['equals'] for c in conditions))

    overall=verification['overall_review'];original=read(local(root,root,overall['path']))
    check('v003_overall_review_hash',sha(local(root,root,overall['path']))==overall['sha256'])
    check('v003_verification_overall_state',verification['scope']=='business-comparison-only'
          and original['run_id']==verification['run_id']
          and original['business_all_passed'] is verification['all_passed']
          and all(overall[k]==original[k] for k in ['all_passed','business_all_passed','generation_all_passed','status','check_count','passed_count'])
          and overall.get('scope_conformance')==original.get('scope_conformance')
          and original['human_acceptance'] is False)
