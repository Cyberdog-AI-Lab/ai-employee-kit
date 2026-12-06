"""Freeze the three public sample screens into a static Vercel Build Output v3."""
import argparse
from collections import defaultdict
from contextlib import contextmanager
import hashlib
from http.client import HTTPConnection
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
from threading import Thread
from urllib.parse import unquote

import serve


@contextmanager
def snapshot(revision):
    repo = serve.ASSETS.parent
    commit = subprocess.check_output(
        ['git', 'rev-parse', '--verify', '--end-of-options', revision + '^{commit}'],
        cwd=repo, text=True).strip()
    with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryFile() as archive:
        subprocess.run(['git', 'archive', commit, '--', 'dashboard', 'sample',
                        'docs/small-business-sample-proposals.md', 'NOTICE', 'LICENSE'],
                       cwd=repo, stdout=archive, check=True)
        archive.seek(0)
        with tarfile.open(fileobj=archive) as tar:
            tar.extractall(directory, filter='data')
        yield Path(directory), commit


def export(kit, commit, output):
    static = output / 'static'
    overrides = {}
    sandboxed = defaultdict(list)

    def save(url, body, mime):
        path = unquote(url.lstrip('/'))
        # The CLI may ignore dot-directories when uploading. Keep the public
        # document URLs while storing the Skill files in ordinary directories.
        name = path.replace('/.claude/', '/claude-skills/')
        target = static / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
        overrides[name] = {'contentType': mime}
        if name != path:
            overrides[name]['path'] = path

    with serve.make_server(kit, 0, assets=kit / 'dashboard') as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        def read(url):
            conn = HTTPConnection('127.0.0.1', server.server_port, timeout=15)
            try:
                conn.request('GET', url)
                response = conn.getresponse()
                body = response.read()
                if response.status != 200:
                    raise ValueError(f'{url} returned HTTP {response.status}')
                return body, response.headers
            finally:
                conn.close()

        def copy(url, expected=None):
            body, headers = read(url)
            if expected and hashlib.sha256(body).hexdigest() != expected:
                raise ValueError(f'{url} does not match the registered SHA-256')
            save(url, body, headers['Content-Type'])
            policy = headers['Content-Security-Policy']
            if policy.startswith('sandbox '):
                sandboxed[policy].append(url)
            return headers

        try:
            for url in serve.STATIC:
                if url != '/':
                    copy(url)
            common = read('/')[1]
            data = json.loads(read('/api/catalog')[0])
            for person in data['employees']:
                if person.get('error') or person['problems']:
                    raise ValueError(f"Invalid catalog entry: {person['id']}")
                case = person['id']
                _, manifest, _ = serve.manifest(kit, case)
                hashes = {**manifest['input_sha256'], **manifest['current_definition_sha256'],
                          **manifest['latest_run']['output_sha256'],
                          **manifest.get('introductory_run', {}).get('output_sha256', {})}
                # These two records are directly linked by the bento definition.
                if case == 'bento-orders':
                    for name in ('records/answers.json', 'records/generation.json'):
                        hashes[name] = manifest['traceability']['files'][name]
                person['files'] = [f for f in person['files'] if f['path'] in hashes]
                if {f['path'] for f in person['files']} != set(hashes):
                    raise ValueError(f'Missing registered files for {case}')
                for file in person['files']:
                    name = file['path']
                    copy(file['download_url'], hashes[name])
                    if file['text']:
                        copy(file['source_url'], hashes[name])
                    else:
                        file['source_url'] = None
                    if file['preview_url']:
                        copy(file['preview_url'])
                    file.pop('modified')
                # The comparison report links to these original files using
                # relative preview URLs, even though the file picker saves them.
                if case == 'metal-quotes':
                    for name in ('inputs/request.txt', 'inputs/quotation.xlsx'):
                        copy(serve.endpoint('preview', case, name), hashes[name])
        finally:
            server.shutdown()
            thread.join()

    data.pop('read_at')
    data['source_commit'] = commit
    save('/api/catalog', json.dumps(data, ensure_ascii=False).encode(), 'application/json; charset=utf-8')
    for name in ('LICENSE', 'NOTICE', 'dashboard/vendor/markdown-it.LICENSE'):
        save('/' + name.removeprefix('dashboard/'), (kit / name).read_bytes(), 'text/plain; charset=utf-8')
    routes = [{'src': '/(.*)', 'headers': {k: common[k] for k in
               ('Content-Security-Policy', 'Referrer-Policy', 'X-Frame-Options', 'X-Content-Type-Options')},
               'continue': True}]
    for policy, urls in sandboxed.items():
        routes.append({'src': '^/(?:' + '|'.join(re.escape(url[1:]) for url in urls) + ')$',
                       'headers': {'Content-Security-Policy': policy}, 'continue': True})
    routes.extend([
        {'src': '/(?:download/.*|preview/metal-quotes/inputs/quotation\\.xlsx)$',
         'headers': {'Content-Disposition': 'attachment'}, 'continue': True},
        {'src': '^/$', 'dest': '/index.html'},
        {'handle': 'filesystem'},
    ])
    (output / 'config.json').write_text(json.dumps(
        {'version': 3, 'routes': routes, 'overrides': overrides}, indent=2) + '\n')
    return len(overrides)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='New standalone directory for deployment')
    parser.add_argument('--ref', required=True, help='Verified public Git commit or ref')
    args = parser.parse_args()
    dest = args.destination.resolve()
    if dest.exists():
        parser.error('Choose a new destination for this release.')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with snapshot(args.ref) as (kit, commit), tempfile.TemporaryDirectory(dir=dest.parent) as stage:
        project = Path(stage) / 'project'
        count = export(kit, commit, project / '.vercel/output')
        project.rename(dest)
        print(f'{commit}: {count} static files in {dest}')


if __name__ == '__main__':
    main()
