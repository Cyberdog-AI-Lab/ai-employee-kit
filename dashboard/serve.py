#!/usr/bin/env python3
"""Read-only, offline sample showcase. Python 3.10+, standard library only."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import hashlib
from pathlib import Path, PurePosixPath
import re
import stat
from urllib.parse import quote, unquote, urlsplit

if __package__:
    from . import billing_preview
else:
    import billing_preview

CASES = ('bento-orders', 'metal-quotes', 'plumbing-billing')
XLSX_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
PAPER_TYPES = {'.pdf': 'application/pdf', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg'}
ASSETS = Path(__file__).resolve().parent
STATIC = {'/': 'index.html', '/index.html': 'index.html', '/app.js': 'app.js', '/source-pages.js': 'source-pages.js', '/styles.css': 'styles.css', '/markdown-view.js': 'markdown-view.js', '/vendor/markdown-it.min.js': 'vendor/markdown-it.min.js'}
# The single planning document shown from the comparison table (not the docs folder).
STATIC['/docs/small-business-sample-proposals.md'] = '../docs/small-business-sample-proposals.md'
STATIC.update({'/assets/NotoSansJP.ttf':'assets/NotoSansJP.ttf', '/assets/NotoSansJP-OFL.txt':'assets/NotoSansJP-OFL.txt'})
TEXT_TYPES = {'.md', '.markdown', '.json', '.csv', '.tsv', '.txt', '.xml', '.log', '.yaml', '.yml', '.toml', '.py', '.js', '.css', '.html', '.svg'}


def public_error(exc):
    """Never project exception paths or low-level runtime details."""
    if isinstance(exc, FileNotFoundError):
        return 'ファイルが見つかりません。「再読込」で一覧を更新してください。'
    if isinstance(exc, UnicodeError):
        return 'UTF-8のテキストとして読み込めません。元ファイルを確認してください。'
    if isinstance(exc, json.JSONDecodeError):
        return 'sample.jsonのJSON形式を確認してください。'
    if isinstance(exc, OSError):
        return 'ファイルを読み込めません。権限と保存状態を確認してください。'
    if isinstance(exc, ValueError):
        return str(exc)  # Only our fixed validation messages remain here.
    return '表示元の構成を読み込めません。sample.jsonとリンクを確認してください。'


def plain(text):
    text = re.sub(r'<a\b[^>]*>\s*</a>', '', text)
    text = re.sub(r'\[([^]]+)\]\([^)]*\)', r'\1', text)
    return re.sub(r'[*`]', '', text).replace('\\\n', '\n').strip()


def bounded(root, relative):
    """Resolve only a named file inside one employee; reject traversal/escape."""
    if not isinstance(relative, str) or not relative or '\\' in relative or '\x00' in relative:
        raise ValueError('不正なファイル名です。')
    p = PurePosixPath(relative)
    if p.is_absolute() or '..' in p.parts:
        raise ValueError('社員フォルダの外は参照できません。')
    candidate = root.joinpath(*p.parts)
    if not candidate.resolve().is_relative_to(root.resolve()):
        raise ValueError('社員フォルダの外へ向くリンクです。')
    return candidate


def regular(root, relative):
    p = bounded(root, relative)
    if not stat.S_ISREG(p.stat().st_mode):
        raise ValueError('通常のファイルではありません。')
    return p


def file_tree(root, relative):
    base = bounded(root, relative)
    if not base.is_dir():
        raise ValueError(f'{relative}フォルダが見つかりません。')
    paths = []
    # Never follow directory symlinks. All named entries are checked again before
    # reading, including symlinked files, so unrelated folders cannot be exposed.
    todo = [base]
    while todo:
        directory = todo.pop()
        for p in sorted(directory.iterdir()):
            name = str(p.relative_to(root))
            bounded(root, name)
            if p.is_symlink() and not p.exists():
                raise ValueError('参照先が存在しないリンクがあります。')
            if p.is_dir() and not p.is_symlink():
                todo.append(p)
            elif p.is_file() and p.name not in ('.DS_Store',):
                regular(root, name)
                paths.append(name)
    return sorted(paths)


def employee_root(kit, case):
    if case not in CASES:
        raise ValueError('この社員は登録されていません。')
    sample = kit / 'sample'
    root = sample / case
    if root.is_symlink() or not root.is_dir() or not root.resolve().is_relative_to(kit.resolve()):
        raise ValueError('社員フォルダが見つかりません。')
    return root


def manifest(kit, case):
    root = employee_root(kit, case)
    data = json.loads(regular(root, 'sample.json').read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError('sample.jsonはJSONオブジェクトで指定してください。')
    if data.get('case') != case:
        raise ValueError('sample.jsonの社員名が一致しません。')
    run = data.get('latest_run')
    if not isinstance(run, dict) or not isinstance(run.get('output_sha256'), dict):
        raise ValueError('sample.jsonのlatest_runとoutput_sha256を確認してください。')
    run_id = run.get('id')
    if not isinstance(run_id, str) or not re.fullmatch(r'[A-Za-z0-9_+\-]+', run_id):
        raise ValueError('最新実行の識別子が不正です。')
    outputs = list(run['output_sha256'])
    review = data.get('definition_review')
    if review is not None:
        previews = [review['presentation']]
        if 'previous_presentations' in review:
            previews.extend(entry['path'] for entry in review['previous_presentations'])
        elif 'previous_presentation' in review:
            previews.append(review['previous_presentation']['path'])
        for preview in previews:
            if preview in outputs or PurePosixPath(preview).suffix != '.html':
                raise ValueError('試作の引継ぎ文書を確認してください。')
            outputs.append(preview)
    regenerated = data.get('traceability',{}).get('regeneration',{}).get('schema')=='impeccable-regeneration-v004' and run.get('output_layout')=='native-delivery-v004'
    nested = data.get('traceability',{}).get('schema')=='sequential-interview-v003' and (run.get('output_layout')=='registered-subtree-v1' or regenerated)
    base = PurePosixPath('outputs') / run_id
    for name in outputs:
        path=PurePosixPath(name)
        invalid=(not path.is_relative_to(base) or path==base or str(path)!=name) if nested else path.parent!=base
        if invalid:
            raise ValueError('最新成果の場所が一致しません。')
        candidate=bounded(root,name)
        if nested and (not candidate.resolve().is_relative_to((root/str(base)).resolve()) or '..' in path.parts):
            raise ValueError('最新実行の外を参照しています。')
    if nested and (run.get('report_path') not in outputs or (PurePosixPath(run['report_path']).suffix!='.json' if regenerated else PurePosixPath(run['report_path']).name!='report.json')):
        raise ValueError('最新レポートが成果一覧にありません。')
    primary_suffix = '.xlsx' if run.get('layout') == 'billing-workbook' else '.html'
    if 'primary_output' in run and (run['primary_output'] not in outputs or PurePosixPath(run['primary_output']).suffix != primary_suffix):
        raise ValueError('主要成果の登録と形式を確認してください。')
    intro = data.get('introductory_run')
    if intro is not None:
        old_id = intro['id']
        if not isinstance(old_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]+', old_id) or old_id == run_id:
            raise ValueError('導入例の実行名を確認してください。')
        for name, digest in intro['output_sha256'].items():
            path = PurePosixPath(name)
            if (str(path) != name or path.parent != PurePosixPath('outputs', old_id)
                    or path.suffix not in {'.html', '.json'} or not re.fullmatch(r'[0-9a-f]{64}', digest)):
                raise ValueError('導入例の成果の場所を確認してください。')
            bounded(root, name)
            outputs.append(name)
    return root, data, outputs


def allowed_files(kit, case):
    root, data, outputs = manifest(kit, case)
    groups = {
        'definition': ['AGENTS.md', 'CLAUDE.md'] + file_tree(root, '.claude/skills'),
        'interview': ['interview.md'],
        'inputs': file_tree(root, 'inputs'),
        'outputs': outputs,
        'reference': ['README.md', 'records/definition.md', 'sample.json', 'bundle-manifest.json'],
    }
    if 'input_labels' in data:
        available = set(groups['inputs'])
        ordered = [name for name in data['input_labels'] if name in available]
        groups['inputs'] = ordered + sorted(available.difference(ordered))
    # Current evidence is explicitly named in the employee manifest. Do not turn
    # records/ into an unrestricted file browser or expose external audit paths.
    trace = data.get('traceability', {}).get('files', {})
    if not isinstance(trace, dict):
        raise ValueError('対話と実行の記録一覧を確認してください。')
    for name in trace:
        p = PurePosixPath(name)
        suffixes=('.json','.md','.txt') if data.get('traceability',{}).get('schema')=='sequential-interview-v003' else ('.json','.md')
        checker = name=='records/independent-business.py' and data.get('traceability',{}).get('regeneration',{}).get('schema')=='impeccable-regeneration-v004'
        if not name.startswith('records/') or (p.suffix not in suffixes and not checker):
            raise ValueError('対話と実行の記録は社員内のrecordsに置いてください。')
        bounded(root, name)
        if name not in groups['reference']:
            groups['reference'].append(name)
    return root, data, groups


def source(kit, case, name):
    root, _, groups = allowed_files(kit, case)
    if name not in {p for group in groups.values() for p in group}:
        raise ValueError('このファイルは表示対象ではありません。')
    return regular(root, name)


def endpoint(kind, case, name):
    return f'/{kind}/{case}/{quote(name, safe="/")}'


def sequential_questions(root, data):
    """Read only the declared, hash-bound mechanical view, never guess speakers."""
    trace = data.get('traceability', {})
    contract_name = trace.get('contract')
    if contract_name not in trace.get('files', {}):
        raise ValueError('対話の対応表が確認記録にありません。')
    contract = json.loads(regular(root, contract_name).read_text(encoding='utf-8'))
    display = contract['display']
    path = display['path']
    if path not in trace['files'] or trace['files'][path] != display['sha256']:
        raise ValueError('対話の表示記録が確認記録と一致しません。')
    raw = regular(root, path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != display['sha256']:
        raise ValueError('対話の表示記録が保存時から変わっています。')
    view = json.loads(raw)
    turns = view['utterances']
    if (view.get('schema') != 'sequential-interview-v003'
            or view.get('kind') != 'mechanical-display-projection'
            or view.get('human_acceptance') is not False or len(turns) % 2):
        raise ValueError('対話の表示形式を確認してください。')
    questions = []
    for i in range(0, len(turns), 2):
        q, a = turns[i:i+2]
        if (q['role'] != 'interviewer_ai' or a['role'] != 'respondent_ai'
                or q['sequence'] != i+1 or a['sequence'] != i+2
                or q['turn'] != i//2+1 or a['turn'] != i//2+1
                or not isinstance(q['text'], str) or not isinstance(a['text'], str)):
            raise ValueError('対話の順序と話者を確認してください。')
        questions.append({'question': q['text'], 'answer': a['text'],
                          'question_id': q['id'], 'answer_id': a['id']})
    revision = data.get('definition_review')
    if revision is not None:
        path = revision['interview']
        if path not in trace['files'] or not path.startswith('records/'):
            raise ValueError('追加の対話が確認記録にありません。')
        source = regular(root, path).read_bytes()
        if hashlib.sha256(source).hexdigest() != trace['files'][path]:
            raise ValueError('追加の対話が保存時から変わっています。')
        extra = json.loads(source)
        if (extra['base_display_sha256'] != display['sha256'] or extra['simulation'] is not True
                or extra['human_acceptance'] is not False or extra['case'] != data['case']):
            raise ValueError('追加の対話と元の会話の対応を確認してください。')
        questions.append({k: extra[k] for k in ('question', 'answer', 'question_id', 'answer_id')})
    return questions


def catalog(kit):
    people = []
    for case in CASES:
        try:
            root, data, groups = allowed_files(kit, case)
            agents = regular(root, 'AGENTS.md').read_text(encoding='utf-8')
            hearing = regular(root, 'interview.md').read_text(encoding='utf-8')
            heading = re.search(r'^#\s+(.+)', agents, re.M)
            title = plain(heading.group(1)).split(' — ')[0] if heading else case
            purpose_section = re.search(r'<a id="emp-001"></a>(.*?)<a id="emp-002"></a>', agents, re.S)
            purpose = plain(re.sub(r'^#+[^\n]*\n', '', purpose_section.group(1), flags=re.M)) if purpose_section else 'AGENTS.mdの全文で仕事内容を確認してください。'
            sequential = data.get('traceability', {}).get('schema') == 'sequential-interview-v003'
            if sequential:
                questions = sequential_questions(root, data)
            else:
                questions = []
                for part in re.split(r'^## ', hearing, flags=re.M)[1:]:
                    natural_q = re.search(r'\*\*AI(?:（[^）]+）)?：\*\*\s*(.+)', part)
                    natural_a = re.search(r'\*\*担当者役（([^）]+)）：\*\*\s*(.+)', part)
                    if natural_q and natural_a:
                        turn = {'question': natural_q.group(1).strip(), 'answer': natural_a.group(2).strip()}
                        if not natural_a.group(1).startswith(case + '-'):
                            turn['respondent'] = natural_a.group(1)
                        questions.append(turn)
                        continue
                    q = re.search(r'\*\*問い：(.+?)\*\*', part)
                    if q:
                        answer = part[q.end():].strip().split('\n\n', 1)[0]
                        questions.append({'question': plain(q.group(1)), 'answer': plain(answer)})
            files = []
            problems = [] if purpose_section else ['AGENTS.md: 仕事内容の見出し（EMP-001）を抽出できません。全文を参照してください。']
            for group, names in groups.items():
                for name in names:
                    try:
                        p = regular(root, name)
                        info = p.stat()
                        paper = (group == 'inputs' and name in data.get('input_sha256', {})
                                 and p.suffix.lower() in PAPER_TYPES)
                        linked = (data['latest_run'].get('layout') in ('linked-order-slips', 'quote-comparison')
                                  and name in data['latest_run']['output_sha256'] and p.suffix == '.html')
                        billing = (data['latest_run'].get('layout') == 'billing-workbook'
                                   and ((group == 'inputs' and p.suffix == '.xlsx') or
                                        (group == 'outputs' and p.suffix in {'.xlsx', '.txt'})))
                        label = data.get('input_labels', {}).get(name) or data.get('output_labels', {}).get(name)
                        intro = data.get('introductory_run', {})
                        if name in intro.get('output_sha256', {}):
                            label = f"{intro['label']} ／ {p.name}"
                        files.append({'path': name, 'group': group, 'name': p.name,
                                      'label': label, 'paper_type': PAPER_TYPES[p.suffix.lower()] if paper else None,
                                      'links_to_papers': linked or billing,
                                      'size': info.st_size, 'modified': info.st_mtime,
                                      'text': p.suffix.lower() in TEXT_TYPES,
                                      'source_url': endpoint('source', case, name),
                                      'download_url': endpoint('download', case, name),
                                      'preview_url': endpoint('preview', case, name) if paper or billing or (group == 'outputs' and p.suffix == '.html') else None})
                    except (OSError, ValueError, RuntimeError) as exc:
                        problems.append(f'{name}: {public_error(exc)}')
            connections = []
            link_dir = bounded(root, '.agents/skills')
            if link_dir.is_dir():
                for p in sorted(link_dir.iterdir()):
                    if p.is_symlink():
                        bounded(root, str(p.relative_to(root)))
                        if not p.exists():
                            raise ValueError('Codex用Skillのリンク先が見つかりません。')
                        connections.append({'from': str(p.relative_to(root)), 'to': str(p.readlink())})
            people.append({'id': case, 'title': title, 'purpose': purpose, 'questions': questions,
                           'parameters': data['latest_run'].get('parameters', {}),
                           'run_id': data['latest_run']['id'], 'primary_output': data.get('definition_review', {}).get('presentation', data['latest_run'].get('primary_output')), 'human_acceptance': data.get('human_acceptance', False),
                           'request': data['latest_run'].get('business_request', ''),
                           'simulation': True, 'sequential_interview': sequential,
                           'definition_version': data.get('definition_version'), 'files': files,
                           'connections': connections, 'problems': problems})
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
            people.append({'id': case, 'title': case, 'error': public_error(exc), 'files': [], 'questions': []})
    return {'employees': people, 'read_at': datetime.now(timezone.utc).isoformat()}


class Handler(BaseHTTPRequestHandler):
    server_version = 'EmployeeShowcase/1'

    def send_bytes(self, status, body, mime, *, policy=None, filename=None):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'SAMEORIGIN')
        self.send_header('Content-Security-Policy', policy or "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'")
        if filename:
            self.send_header('Content-Disposition', "attachment; filename*=UTF-8''" + quote(filename, safe=''))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def json_response(self, data, status=200):
        self.send_bytes(status, json.dumps(data, ensure_ascii=False).encode(), 'application/json; charset=utf-8')

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        # Restrict local Host/Origin to reduce DNS-rebinding/cross-site access.
        port = self.server.server_port
        if self.headers.get('Host') not in (f'127.0.0.1:{port}', f'localhost:{port}'):
            self.json_response({'error': 'ローカル接続のみ利用できます。'}, 403)
            return
        origin = self.headers.get('Origin')
        if origin and origin not in (f'http://127.0.0.1:{port}', f'http://localhost:{port}'):
            self.json_response({'error': '別のページからは参照できません。'}, 403)
            return
        try:
            route = unquote(urlsplit(self.path).path)
            if route == '/favicon.ico':
                self.send_bytes(204, b'', 'image/x-icon')
            elif route in STATIC:
                p = self.server.assets / STATIC[route]
                mime = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.ttf':'font/ttf', '.txt':'text/plain; charset=utf-8', '.md':'text/plain; charset=utf-8'}[p.suffix]
                self.send_bytes(200, p.read_bytes(), mime)
            elif route == '/api/catalog':
                self.json_response(catalog(self.server.kit))
            elif route.startswith(('/source/', '/preview/', '/download/')):
                _, kind, case, name = route.split('/', 3)
                p = source(self.server.kit, case, name)
                body = p.read_bytes()
                if kind == 'preview':
                    _, data, outputs = manifest(self.server.kit, case)
                    historic = data.get('introductory_run', {}).get('output_sha256', {})
                    if name in historic and hashlib.sha256(body).hexdigest() != historic[name]:
                        raise ValueError('導入例の成果が登録時の内容と一致しません。')
                    sequential=data.get('traceability',{}).get('schema')=='sequential-interview-v003'
                    registered_text=(name in outputs or name in data.get('input_sha256',{}) or name in data.get('traceability',{}).get('files',{})) and p.suffix in {'.csv','.tsv','.md','.json','.txt'}
                    if name.startswith('inputs/') and name in data.get('input_sha256', {}) and p.suffix.lower() in PAPER_TYPES:
                        if hashlib.sha256(body).hexdigest() != data['input_sha256'][name]:
                            raise ValueError('原票が登録時の内容と一致しません。')
                        self.send_bytes(200, body, PAPER_TYPES[p.suffix.lower()])
                    elif (data['latest_run'].get('layout') == 'billing-workbook'
                          and ((p.suffix == '.xlsx' and name in data['input_sha256'])
                               or (p.suffix in {'.xlsx', '.txt'} and name in data['latest_run']['output_sha256']))):
                        expected = {**data['input_sha256'], **data['latest_run']['output_sha256']}[name]
                        if hashlib.sha256(body).hexdigest() != expected:
                            raise ValueError('帳票が登録時の内容と一致しません。')
                        label = {**data.get('input_labels', {}), **data.get('output_labels', {})}.get(name, p.name)
                        self.send_bytes(200, billing_preview.preview(body, p.name, label, endpoint('download', case, name)),
                                        'text/html; charset=utf-8', policy="sandbox allow-downloads; default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'")
                    elif (data['latest_run'].get('layout') == 'quote-comparison' and name in data['input_sha256']
                          and p.suffix in {'.txt', '.xlsx'}):
                        if hashlib.sha256(body).hexdigest() != data['input_sha256'][name]:
                            raise ValueError('原票が登録時の内容と一致しません。')
                        if p.suffix == '.xlsx':
                            self.send_bytes(200, body, XLSX_TYPE, filename=p.name)
                        else:
                            self.send_bytes(200, body, 'text/plain; charset=utf-8')
                    elif (data['latest_run'].get('layout') in ('linked-order-slips', 'quote-comparison') and p.suffix == '.html'
                          and name in data['latest_run']['output_sha256']):
                        if hashlib.sha256(body).hexdigest() != data['latest_run']['output_sha256'][name]:
                            raise ValueError('帳票が登録時の内容と一致しません。')
                        downloads = ' allow-downloads' if data['latest_run'].get('layout') == 'quote-comparison' else ''
                        self.send_bytes(200, body, 'text/html; charset=utf-8', policy=f"sandbox allow-popups allow-popups-to-escape-sandbox{downloads}; default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'")
                    elif sequential and registered_text:
                        # Relative report links keep their original bytes and
                        # path, but input/text files never become executable HTML.
                        self.send_bytes(200, body, 'text/plain; charset=utf-8')
                    elif name in outputs and p.suffix == '.html':
                        # Preserve report bytes and its sandboxed inline charts.
                        self.send_bytes(200, body, 'text/html; charset=utf-8', policy="sandbox allow-scripts; default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src data:; font-src data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'")
                    elif sequential and name in outputs and p.suffix in {'.css','.js'}:
                        # Only explicitly registered local report assets can execute.
                        mime='text/css' if p.suffix=='.css' else 'text/javascript'
                        self.send_bytes(200,body,mime+'; charset=utf-8')
                    else:
                        raise ValueError('登録済みの成果HTML・資料テキストだけを表示できます。')
                elif kind == 'download':
                    self.send_bytes(200, body, XLSX_TYPE if p.suffix == '.xlsx' else 'application/octet-stream', filename=p.name)
                else:
                    if p.suffix.lower() not in TEXT_TYPES:
                        raise ValueError('この形式はダウンロードして確認してください。')
                    self.send_bytes(200, body, 'text/plain; charset=utf-8')
            else:
                self.json_response({'error': 'ページが見つかりません。'}, 404)
        except (BrokenPipeError, ConnectionResetError):
            pass  # Changing files/tabs can cancel a large response.
        except FileNotFoundError as exc:
            self.json_response({'error': public_error(exc)}, 404)
        except (ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
            self.json_response({'error': public_error(exc)}, 400)
        except OSError as exc:
            self.json_response({'error': public_error(exc)}, 500)


def make_server(kit, port=8765, *, assets=ASSETS):
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.kit = Path(kit).resolve()
    server.assets = Path(assets)
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--root', type=Path, default=ASSETS.parent, help='KIT root; default parent of dashboard/')
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error('port must be 0..65535')
    try:
        server = make_server(args.root, args.port)
    except OSError as exc:
        parser.exit(1, f'起動できません: {exc}\n別の --port を指定してください。\n')
    print(f'AI社員ラボ: http://127.0.0.1:{server.server_port}\n終了: Ctrl+C / 読み取り専用 / 外部接続不要', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
