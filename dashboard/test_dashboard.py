"""Local HTTP regressions: real files, refresh, missing inputs, and read boundaries."""
import http.client
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.parse import quote

import serve


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='employee-dashboard-')
        cls.root = Path(cls.temp.name)
        for case in serve.CASES:
            root = cls.root / 'sample' / case
            for d in ('inputs', 'outputs/run-001', '.claude/skills/work-001', '.agents/skills', 'records'):
                (root/d).mkdir(parents=True, exist_ok=True)
            (root/'AGENTS.md').write_text('# Test employee\n<a id="emp-001"></a>\n## Purpose\nRead only.\n<a id="emp-002"></a>\n')
            (root/'interview.md').write_text('# Hearing\n## Work\n**問い：What?**\n\nFictional data.\n')
            for n in ('CLAUDE.md', 'README.md', 'records/definition.md', '.claude/skills/work-001/SKILL.md'):
                (root/n).write_text('Fixture only.\n')
            (root/'.agents/skills/work-001').symlink_to('../../.claude/skills/work-001')
            (root/'inputs/a.csv').write_text('id,value\nA,1\n')
            (root/'inputs/quoted.md').write_text('<script>window.untrusted = true</script>\n')
            (root/'outputs/run-001/report.html').write_text('<!doctype html><script>document.body.dataset.ready="yes"</script>')
            (root/'outputs/run-001/report.json').write_text('{"run_id":"run-001"}')
            (root/'bundle-manifest.json').write_text('{}')
            (root/'sample.json').write_text(json.dumps({'case':case,'latest_run':{'id':'run-001','parameters':{'input_dir':'inputs'},'output_sha256':{f'outputs/run-001/report.{ext}':'hash' for ext in ('html','json')}}}))
        cls.server = serve.make_server(cls.root, 0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join(); cls.temp.cleanup()

    def request(self, path, method='GET', headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port)
        conn.request(method, path, headers=headers or {})
        response = conn.getresponse()
        result = response.status, dict(response.getheaders()), response.read()
        conn.close()
        return result

    def test_v004_registered_assets_and_arbitrary_result_names(self):
        root=self.root/'sample/bento-orders';p=root/'sample.json';before=p.read_bytes()
        names={'styles.css':'body {color: black}', 'filter.js':'window.test=true', 'result.json':'{}', 'unlisted.js':'bad()'}
        try:
            for name,value in names.items():(root/'outputs/run-001'/name).write_text(value)
            d=json.loads(before);d['traceability']={'schema':'sequential-interview-v003','regeneration':{'schema':'impeccable-regeneration-v004'}}
            d['latest_run'].update(output_layout='native-delivery-v004',report_path='outputs/run-001/result.json',primary_output='outputs/run-001/report.html')
            for name in ['styles.css','filter.js','result.json']:d['latest_run']['output_sha256']['outputs/run-001/'+name]='hash'
            p.write_text(json.dumps(d))
            for name,mime in [('styles.css','text/css'),('filter.js','text/javascript')]:
                status,headers,body=self.request('/preview/bento-orders/outputs/run-001/'+name)
                self.assertEqual(status,200);self.assertIn(mime,headers['Content-Type']);self.assertEqual(body,names[name].encode())
            self.assertEqual(self.request('/preview/bento-orders/outputs/run-001/unlisted.js')[0],400)
            _,headers,_=self.request('/preview/bento-orders/outputs/run-001/report.html')
            policy=headers['Content-Security-Policy'];self.assertIn('sandbox allow-scripts;',policy);self.assertNotIn('allow-same-origin',policy);self.assertIn("connect-src 'none'",policy)
            self.assertEqual(self.request('/api/catalog')[0],200)
        finally:
            p.write_bytes(before)
            for name in names:(root/'outputs/run-001'/name).unlink()

    def test_summary_preserves_literal_parameter_placeholders(self):
        self.assertEqual(serve.plain('`outputs/<新しいrun-id>/`'), 'outputs/<新しいrun-id>/')

    def test_paper_preview_uses_registered_bytes_and_a_script_free_report(self):
        root = self.root / 'sample/bento-orders'
        meta = root / 'sample.json'
        before = meta.read_bytes()
        paper = root / 'inputs/order.pdf'
        paper.write_bytes(b'%PDF-1.4 fixture')
        name = 'outputs/run-001/report.html'
        try:
            data = json.loads(before)
            self.assertEqual(self.request('/preview/bento-orders/inputs/order.pdf')[0], 400)
            data['input_sha256'] = {'inputs/order.pdf': hashlib.sha256(paper.read_bytes()).hexdigest()}
            data['latest_run']['layout'] = 'linked-order-slips'
            data['latest_run']['output_sha256'][name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
            meta.write_text(json.dumps(data))
            status, headers, body = self.request('/preview/bento-orders/inputs/order.pdf')
            self.assertEqual((status, headers['Content-Type'], body), (200, 'application/pdf', paper.read_bytes()))
            status, headers, _ = self.request('/preview/bento-orders/' + name)
            self.assertEqual(status, 200)
            self.assertNotIn('allow-scripts', headers['Content-Security-Policy'])
            self.assertIn('allow-popups', headers['Content-Security-Policy'])
            paper.write_bytes(b'changed')
            self.assertEqual(self.request('/preview/bento-orders/inputs/order.pdf')[0], 400)
        finally:
            meta.write_bytes(before)
            paper.unlink()
        self.assertEqual(serve.plain('<a id="section"></a>本文'), '本文')

    def test_registered_record_link_is_inert_and_unlisted_record_is_denied(self):
        root=self.root/'sample/bento-orders';manifest=root/'sample.json';before=manifest.read_bytes()
        record=root/'records/hash-proof.json';unlisted=root/'records/unlisted-private.json'
        try:
            record.write_text('<script>window.untrusted=true</script>');unlisted.write_text('{}')
            d=json.loads(before);d['traceability']={'schema':'sequential-interview-v003','files':{'records/hash-proof.json':'hash'}}
            manifest.write_text(json.dumps(d))
            status,headers,body=self.request('/preview/bento-orders/records/hash-proof.json')
            self.assertEqual(status,200);self.assertIn('text/plain',headers['Content-Type'])
            self.assertEqual(headers['X-Content-Type-Options'],'nosniff');self.assertEqual(body,record.read_bytes())
            self.assertEqual(self.request('/preview/bento-orders/records/unlisted-private.json')[0],400)
        finally:
            manifest.write_bytes(before);record.unlink();unlisted.unlink()

    def test_natural_dialogue_keeps_unknown_answer_and_request(self):
        root = self.root / 'sample/bento-orders'
        p = root / 'interview.md'; before = p.read_bytes()
        manifest = root / 'sample.json'; saved = manifest.read_bytes()
        try:
            p.write_text('# 模擬対話\n## 01 いつもの仕事\n\n**AI（bento-orders-Q01）：** 何に困っていますか？\n\n**担当者役（bento-orders-A01）：** 数の違いは分かりません。確認するものを見せてください。\n')
            data = json.loads(saved); data['latest_run']['business_request'] = '明日の厨房票を見せてください。'
            manifest.write_text(json.dumps(data))
            person = serve.catalog(self.root)['employees'][0]
            self.assertEqual(person['questions'], [{'question':'何に困っていますか？','answer':'数の違いは分かりません。確認するものを見せてください。'}])
            self.assertEqual(person['request'], '明日の厨房票を見せてください。')
            self.assertFalse(person['human_acceptance'])
        finally:
            p.write_bytes(before); manifest.write_bytes(saved)

    def test_sequential_dialogue_uses_exact_bound_text_and_rejects_changed_view(self):
        root = self.root / 'sample/bento-orders'
        manifest = root/'sample.json'; before = manifest.read_bytes()
        view_path = root/'records/display-v003.json'
        contract_path = root/'records/trace-v003.json'
        try:
            view = {'schema':'sequential-interview-v003','kind':'mechanical-display-projection',
                    'human_acceptance':False, 'utterances':[
                        {'id':'case01:question:001','sequence':1,'turn':1,'role':'interviewer_ai','text':'どんなお仕事ですか？\n一つずつ伺います。'},
                        {'id':'case01:answer:001','sequence':2,'turn':1,'role':'respondent_ai','text':'弁当の注文を受けています。\nまだ決めていません。'}]}
            view_path.write_text(json.dumps(view,ensure_ascii=False))
            digest = hashlib.sha256(view_path.read_bytes()).hexdigest()
            contract_path.write_text(json.dumps({'display':{'path':'records/display-v003.json','sha256':digest}}))
            data = json.loads(before)
            data['traceability'] = {'schema':'sequential-interview-v003','contract':'records/trace-v003.json',
                'files':{'records/trace-v003.json':hashlib.sha256(contract_path.read_bytes()).hexdigest(), 'records/display-v003.json':digest}}
            manifest.write_text(json.dumps(data))
            person = serve.catalog(self.root)['employees'][0]
            self.assertTrue(person['sequential_interview'])
            self.assertEqual(person['questions'][0]['question'],view['utterances'][0]['text'])
            self.assertEqual(person['questions'][0]['answer'],view['utterances'][1]['text'])
            self.assertEqual(self.request('/source/bento-orders/records/display-v003.json')[2],view_path.read_bytes())
            view_path.write_text('{}')
            self.assertIn('error',serve.catalog(self.root)['employees'][0])
        finally:
            manifest.write_bytes(before); view_path.unlink(); contract_path.unlink()

    def test_current_evidence_must_be_explicit_and_inside_records(self):
        root = self.root / 'sample/bento-orders'; manifest = root / 'sample.json'; before = manifest.read_bytes()
        evidence = root / 'records/dialogue.json'; evidence.write_text('{"fictional":true}')
        try:
            self.assertEqual(self.request('/source/bento-orders/records/dialogue.json')[0], 400)
            data = json.loads(before); data['traceability'] = {'files': {'records/dialogue.json':'hash'}}
            manifest.write_text(json.dumps(data))
            self.assertEqual(self.request('/source/bento-orders/records/dialogue.json')[2], evidence.read_bytes())
            for invalid in ('inputs/a.csv', 'records/../../private.json', '/private.json'):
                data['traceability']['files'] = {invalid:'hash'}; manifest.write_text(json.dumps(data))
                self.assertIn('error', serve.catalog(self.root)['employees'][0])
        finally:
            manifest.write_bytes(before); evidence.unlink()

    def test_registered_employees_and_real_files(self):
        code, _, body = self.request('/api/catalog')
        self.assertEqual(code,200)
        people=json.loads(body)['employees']
        self.assertEqual([p['id'] for p in people], ['bento-orders', 'metal-quotes', 'plumbing-billing'])
        self.assertEqual(people[0]['purpose'],'Read only.')
        self.assertEqual(people[0]['questions'][0]['answer'],'Fictional data.')
        self.assertTrue(all(not p['problems'] for p in people))

    def test_every_advertised_source_matches_original_bytes(self):
        for person in serve.catalog(self.root)['employees']:
            for entry in person['files']:
                with self.subTest(file=entry['path']):
                    code, headers, body=self.request(entry['source_url'])
                    self.assertEqual(code,200)
                    self.assertEqual(body,(self.root/'sample'/person['id']/entry['path']).read_bytes())
                    self.assertEqual(headers['Content-Type'],'text/plain; charset=utf-8')

    def test_html_preview_is_exact_and_sandboxed(self):
        code,headers,body=self.request('/preview/bento-orders/outputs/run-001/report.html')
        self.assertEqual(code,200)
        self.assertEqual(body,(self.root/'sample/bento-orders/outputs/run-001/report.html').read_bytes())
        self.assertIn('sandbox allow-scripts;',headers['Content-Security-Policy'])
        self.assertIn("connect-src 'none'",headers['Content-Security-Policy'])
        self.assertNotIn('allow-same-origin',headers['Content-Security-Policy'])

    def test_preview_does_not_execute_input_html(self):
        self.assertEqual(self.request('/preview/bento-orders/inputs/quoted.md')[0],400)

    def test_current_report_relative_text_links_are_plain_and_registered(self):
        root=self.root/'sample/bento-orders';manifest=root/'sample.json';before=manifest.read_bytes()
        unsafe=root/'inputs/not-a-report.html';unsafe.write_text('<script>bad()</script>')
        try:
            self.assertEqual(self.request('/preview/bento-orders/inputs/a.csv')[0],400)
            data=json.loads(before);data['traceability']={'schema':'sequential-interview-v003','files':{}}
            data['input_sha256']={'inputs/a.csv':'hash','inputs/quoted.md':'hash','inputs/not-a-report.html':'hash'}
            manifest.write_text(json.dumps(data))
            for name in ['inputs/a.csv','inputs/quoted.md','outputs/run-001/report.json']:
                status,headers,body=self.request('/preview/bento-orders/'+name)
                self.assertEqual(status,200);self.assertEqual(body,(root/name).read_bytes())
                self.assertEqual(headers['Content-Type'],'text/plain; charset=utf-8')
                self.assertEqual(headers['X-Content-Type-Options'],'nosniff')
            for name in ['inputs/not-a-report.html','records/definition.md','outputs/other/report.json','inputs/../README.md','../metal-quotes/inputs/a.csv']:
                self.assertEqual(self.request('/preview/bento-orders/'+name)[0],400)
            data['input_sha256'].pop('inputs/a.csv');manifest.write_text(json.dumps(data))
            self.assertEqual(self.request('/preview/bento-orders/inputs/a.csv')[0],400)
        finally:manifest.write_bytes(before);unsafe.unlink()

    def test_raw_html_is_plain_text_and_not_sniffed(self):
        _,headers,body=self.request('/source/bento-orders/inputs/quoted.md')
        self.assertEqual(headers['X-Content-Type-Options'],'nosniff')
        self.assertTrue(headers['Content-Type'].startswith('text/plain'))
        self.assertIn(b'<script>',body)

    def test_file_change_is_visible_without_build(self):
        p=self.root/'sample/bento-orders/inputs/new.csv';p.write_text('new\n')
        try:
            paths=[f['path'] for f in serve.catalog(self.root)['employees'][0]['files']]
            self.assertIn('inputs/new.csv',paths)
            p.write_text('updated\n')
            self.assertEqual(self.request('/source/bento-orders/inputs/new.csv')[2],b'updated\n')
        finally:p.unlink()

    def test_latest_outputs_follow_manifest_not_filename_guess(self):
        root=self.root/'sample/bento-orders';p=root/'sample.json';before=p.read_bytes()
        later=root/'outputs/run-002';later.mkdir();(later/'report.html').write_text('new report')
        try:
            data=json.loads(before);data['latest_run']={'id':'run-002','output_sha256':{'outputs/run-002/report.html':'hash'}};p.write_text(json.dumps(data))
            output=[f for f in serve.catalog(self.root)['employees'][0]['files'] if f['group']=='outputs']
            self.assertEqual([f['path'] for f in output],['outputs/run-002/report.html'])
            self.assertEqual(self.request('/source/bento-orders/outputs/run-001/report.html')[0],400)
        finally:p.write_bytes(before);(later/'report.html').unlink();later.rmdir()

    def test_run_id_allows_timezone_plus_but_rejects_path_syntax(self):
        root=self.root/'sample/bento-orders';p=root/'sample.json';before=p.read_bytes()
        try:
            data=json.loads(before)
            run='asof-2026-10-15_created-20261104T232105+0900_16c06131'
            data['latest_run']={'id':run,'output_sha256':{'outputs/'+run+'/report.html':'hash'}}
            p.write_text(json.dumps(data))
            self.assertEqual(serve.manifest(self.root,'bento-orders')[1]['latest_run']['id'],run)
            for run in ('../run','run/child','run\\child','..','run%2Fchild','run?x','run#x','run:1','run 1'):
                data['latest_run']['id']=run;p.write_text(json.dumps(data))
                with self.subTest(run=run),self.assertRaises(ValueError):serve.manifest(self.root,'bento-orders')
        finally:p.write_bytes(before)

    def test_nested_outputs_require_explicit_schema_and_registration(self):
        root=self.root/'sample/bento-orders';manifest=root/'sample.json';before=manifest.read_bytes()
        final=root/'outputs/run-001/final';final.mkdir()
        (final/'report.html').write_text('<p>実物</p>');(final/'report.json').write_text('{}')
        (final/'unregistered.html').write_text('not registered')
        try:
            data=json.loads(before)
            data['latest_run'].update(output_layout='registered-subtree-v1',report_path='outputs/run-001/final/report.json',
                output_sha256={f'outputs/run-001/final/report.{ext}':'hash' for ext in ['html','json']})
            manifest.write_text(json.dumps(data))
            with self.assertRaises(ValueError):serve.manifest(self.root,'bento-orders')
            data['traceability']={'schema':'sequential-interview-v003','files':{}};manifest.write_text(json.dumps(data))
            self.assertEqual(self.request('/preview/bento-orders/outputs/run-001/final/report.html')[2],(final/'report.html').read_bytes())
            self.assertEqual(self.request('/source/bento-orders/outputs/run-001/final/report.json')[0],200)
            data['latest_run']['primary_output']='outputs/run-001/final/report.html';manifest.write_text(json.dumps(data))
            self.assertEqual(serve.manifest(self.root,'bento-orders')[1]['latest_run']['primary_output'],data['latest_run']['primary_output'])
            bad_primary=json.loads(json.dumps(data));bad_primary['latest_run']['primary_output']='outputs/run-001/final/unregistered.html';manifest.write_text(json.dumps(bad_primary))
            with self.assertRaises(ValueError):serve.manifest(self.root,'bento-orders')
            manifest.write_text(json.dumps(data))
            self.assertEqual(self.request('/preview/bento-orders/outputs/run-001/final/unregistered.html')[0],400)
            for bad in ['outputs/run-002/report.html','outputs/run-001/../run-002/report.html','outputs/run-001/final/../../run-002/report.html','outputs/run-001//final/report.html','outputs/run-001/./final/report.html']:
                broken=json.loads(json.dumps(data));broken['latest_run']['output_sha256'][bad]='hash';manifest.write_text(json.dumps(broken))
                with self.subTest(path=bad),self.assertRaises(ValueError):serve.manifest(self.root,'bento-orders')
        finally:
            manifest.write_bytes(before)
            for p in final.iterdir():p.unlink()
            final.rmdir()

    def test_missing_output_has_visible_catalog_problem(self):
        p=self.root/'sample/bento-orders/outputs/run-001/report.json';before=p.read_bytes();p.unlink()
        try:
            person=serve.catalog(self.root)['employees'][0]
            self.assertTrue(any('report.json' in x for x in person['problems']))
            self.assertEqual(self.request('/source/bento-orders/outputs/run-001/report.json')[0],404)
        finally:p.write_bytes(before)

    def test_invalid_case_is_rejected(self):
        for case in ('private', 'sales', 'minutes', 'reconciliation'):
            for route in ('source', 'preview', 'download'):
                with self.subTest(case=case, route=route):
                    self.assertEqual(self.request(f'/{route}/{case}/AGENTS.md')[0], 400)

    def test_error_messages_do_not_project_absolute_paths(self):
        p=self.root/'sample/bento-orders/AGENTS.md';before=p.read_bytes();p.unlink()
        try:
            person=serve.catalog(self.root)['employees'][0]
            self.assertIn('見つかりません',person['error'])
            self.assertNotIn(str(self.root),json.dumps(person))
        finally:p.write_bytes(before)
        for exc in (PermissionError(13,'Denied','/Users/private/name'),RuntimeError('loop at /Users/private/name')):
            self.assertNotIn('/Users/',serve.public_error(exc))

    def test_malformed_manifest_returns_clear_error_without_connection_drop(self):
        p=self.root/'sample/bento-orders/sample.json';before=p.read_bytes()
        try:
            for data in ([],None,{'case':'bento-orders','latest_run':[]},{'case':'bento-orders','latest_run':{'id':'run-001','output_sha256':[]}}):
                p.write_text(json.dumps(data))
                self.assertIn('error',serve.catalog(self.root)['employees'][0])
                code,_,body=self.request('/source/bento-orders/AGENTS.md')
                self.assertEqual(code,400)
                self.assertIn('error',json.loads(body))
        finally:p.write_bytes(before)

    def test_missing_purpose_anchors_do_not_expose_whole_agents_as_summary(self):
        p=self.root/'sample/bento-orders/AGENTS.md';before=p.read_bytes()
        try:
            p.write_text('# Test employee\nFull instructions must stay in source view.\n')
            person=serve.catalog(self.root)['employees'][0]
            self.assertNotIn('Full instructions',person['purpose'])
            self.assertTrue(person['problems'])
            self.assertTrue(person['files'])
        finally:p.write_bytes(before)

    def test_missing_input_directory_and_broken_links_are_visible(self):
        p=self.root/'sample/bento-orders/inputs';moved=p.with_name('inputs-parked');p.rename(moved)
        try:self.assertIn('inputs',serve.catalog(self.root)['employees'][0]['error'])
        finally:moved.rename(p)
        broken=p/'broken.txt';broken.symlink_to('missing.txt')
        try:self.assertIn('リンク',serve.catalog(self.root)['employees'][0]['error'])
        finally:broken.unlink()

    def test_codex_symlink_escape_is_not_served(self):
        p=self.root/'sample/bento-orders/.agents/skills/outside';p.symlink_to(self.root)
        try:
            self.assertIn('error',serve.catalog(self.root)['employees'][0])
        finally:p.unlink()

    def test_path_traversal_and_backslash_are_rejected(self):
        for path in ('../../AGENTS.md','../metal-quotes/AGENTS.md','%2e%2e/%2e%2e/AGENTS.md','inputs%5ca.csv','%00'):
            with self.subTest(path=path):self.assertEqual(self.request('/source/bento-orders/'+path)[0],400)

    def test_unlisted_private_file_is_not_served(self):
        p=self.root/'sample/bento-orders/private.txt';p.write_text('must not be served')
        try:self.assertEqual(self.request('/source/bento-orders/private.txt')[0],400)
        finally:p.unlink()

    def test_symlink_escape_rejected(self):
        outside=self.root/'outside.txt';outside.write_text('private')
        p=self.root/'sample/bento-orders/inputs/escape.txt';p.symlink_to(outside)
        try:
            self.assertIn('error',serve.catalog(self.root)['employees'][0])
            self.assertEqual(self.request('/source/bento-orders/inputs/escape.txt')[0],400)
        finally:p.unlink();outside.unlink()

    def test_only_loopback_host_and_same_origin(self):
        self.assertEqual(self.request('/api/catalog',headers={'Host':'attacker.invalid'})[0],403)
        self.assertEqual(self.request('/api/catalog',headers={'Origin':'https://attacker.invalid'})[0],403)

    def test_download_is_exact_attachment(self):
        code,headers,body=self.request('/download/bento-orders/inputs/a.csv')
        self.assertEqual(code,200)
        self.assertIn('attachment;',headers['Content-Disposition'])
        self.assertEqual(body,b'id,value\nA,1\n')

    def test_head_has_no_body_and_same_length(self):
        _,headers,body=self.request('/source/bento-orders/inputs/a.csv','HEAD')
        self.assertEqual(body,b'');self.assertEqual(int(headers['Content-Length']),len(b'id,value\nA,1\n'))

    def test_no_write_endpoint(self):
        self.assertEqual(self.request('/source/bento-orders/inputs/a.csv','POST')[0],501)
        self.assertEqual((self.root/'sample/bento-orders/inputs/a.csv').read_text(),'id,value\nA,1\n')

    def test_no_repo_directory_listing(self):
        for path in ('/sample/','/.git/config','/docs/seminar/','/serve.py','/docs/','/docs/validation-v004.md'):
            self.assertEqual(self.request(path)[0],404)

    def test_only_the_planning_document_is_served_from_docs(self):
        code,headers,body=self.request('/docs/small-business-sample-proposals.md')
        self.assertEqual(code,200)
        self.assertTrue(headers['Content-Type'].startswith('text/plain'))
        self.assertIn('板金の町工場'.encode(),body)

    def test_quote_report_links_to_registered_mail_and_excel(self):
        root = self.root / 'sample/metal-quotes'
        meta = root / 'sample.json'
        original = meta.read_bytes()
        files = {'inputs/quote.xlsx': b'PK workbook fixture', 'inputs/mail.txt': '依頼の原文'.encode()}
        try:
            data = json.loads(original)
            data['latest_run']['layout'] = 'quote-comparison'
            data['input_sha256'] = {name: hashlib.sha256(body).hexdigest() for name, body in files.items()}
            meta.write_text(json.dumps(data))
            for name, body in files.items():
                (root / name).write_bytes(body)
                status, headers, served = self.request('/preview/metal-quotes/' + name)
                self.assertEqual((status, served), (200, body))
                if name.endswith('.xlsx'):
                    self.assertEqual(headers['Content-Type'], serve.XLSX_TYPE)
                    self.assertIn('attachment', headers['Content-Disposition'])
                    self.assertEqual(self.request('/download/metal-quotes/' + name)[2], body)
                (root / name).write_bytes(b'changed')
                self.assertEqual(self.request('/preview/metal-quotes/' + name)[0], 400)
        finally:
            meta.write_bytes(original)
            for name in files:
                (root / name).unlink(missing_ok=True)

    def test_billing_memo_preview_escapes_source_and_checks_hash(self):
        root = self.root / 'sample/plumbing-billing'
        manifest = root / 'sample.json'
        original = manifest.read_bytes()
        name = 'outputs/run-001/foreman.txt'
        memo = root / name
        content = '職長へ\n<em>原票の記述</em>'.encode()
        try:
            data = json.loads(original)
            data['latest_run']['layout'] = 'billing-workbook'
            data['latest_run']['output_sha256'][name] = hashlib.sha256(content).hexdigest()
            data['input_sha256'] = {}
            manifest.write_text(json.dumps(data))
            memo.write_bytes(content)
            status, headers, body = self.request('/preview/plumbing-billing/' + name)
            self.assertEqual(status, 200)
            self.assertIn('&lt;em&gt;原票の記述&lt;/em&gt;'.encode(), body)
            self.assertIn('sandbox allow-downloads', headers['Content-Security-Policy'])
            self.assertEqual(self.request('/download/plumbing-billing/' + name)[2], content)
            memo.write_bytes(b'changed')
            self.assertEqual(self.request('/preview/plumbing-billing/' + name)[0], 400)
        finally:
            manifest.write_bytes(original)
            memo.unlink(missing_ok=True)

    def test_static_ui_is_local_and_has_restrictive_policy(self):
        for path in ('/','/app.js','/styles.css','/source-pages.js','/markdown-view.js','/vendor/markdown-it.min.js'):
            code,headers,_=self.request(path)
            self.assertEqual(code,200)
            self.assertIn("connect-src 'self'",headers['Content-Security-Policy'])
        js=(serve.ASSETS/'app.js').read_text()
        self.assertNotIn('innerHTML',js)
        self.assertNotIn('insertAdjacentHTML',js)


if __name__=='__main__':
    unittest.main(verbosity=2)
