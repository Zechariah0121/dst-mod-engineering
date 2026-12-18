"""用发行 ZIP 在空目录中启动 Python、CLI 及 MCP。"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import zipfile


def check(directory):
    name = 'dst-mod-engineering'
    archive = directory / (name + '.zip')
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert (directory / 'SHA256SUMS.txt').read_text('ascii').strip() == checksum + '  ' + archive.name
    with tempfile.TemporaryDirectory() as temp:
        home = Path(temp)
        with zipfile.ZipFile(archive) as stream:
            for filename in stream.namelist():
                parts = PurePosixPath(filename).parts
                assert parts and parts[0] == name and '..' not in parts and ':' not in filename and '\\' not in filename
            raw = stream.read(name + '/RELEASE-MANIFEST.json')
            manifest = json.loads(raw)
            expected = {name + '/' + part for part in manifest['files']} | {name + '/RELEASE-MANIFEST.json'}
            assert set(stream.namelist()) == expected and len(stream.namelist()) == len(expected)
            for path, info in manifest['files'].items():
                data = stream.read(name + '/' + path)
                assert (len(data), hashlib.sha256(data).hexdigest()) == (info['bytes'], info['sha256'])
            stream.extractall(home)
        root = home / name
        cwd = home / 'empty mod'
        cwd.mkdir()
        env = {k: v for k, v in os.environ.items() if k.upper() in ('SYSTEMROOT', 'PATH', 'WINDIR', 'COMSPEC')}
        env.update({k: str(home) for k in ['HOME', 'USERPROFILE', 'TEMP', 'TMP', 'APPDATA', 'LOCALAPPDATA']})

        def run(*args, request=b''):
            cmd = [sys.executable, '-I', '-S', '-B', '-X', 'utf8', str(root / 'run_kb.py'), *args]
            output = subprocess.run(cmd, env=env, cwd=cwd, input=request, capture_output=True, timeout=90)
            if output.returncode:
                raise RuntimeError((output.stderr or output.stdout).decode('utf-8', 'replace')[:800])
            return output.stdout

        assert (root / 'SKILL.md').read_text('utf-8').startswith('---\nname: dst-mod-engineering')
        status = json.loads(run('status'))
        assert status['package_version'] == manifest['version']
        assert status['manifest_sha256'] == hashlib.sha256(raw).hexdigest()
        assert (status['records'], status['guides']) == (310, 80)
        config = json.loads(run('mcp-config'))['mcpServers']['dst_engineering_kb']
        assert (root / 'run_kb.py').resolve() in [Path(arg).resolve() for arg in config['args'] if arg.endswith('.py')]
        cli = json.loads(run('review', 'EXP-CRAFT-002-C02'))
        assert cli['pointer'] == '/claims/1' and cli['source_epoch'] == manifest['game_version']
        messages = [('initialize', {}), ('tools/list', {})]
        for tool, args in [('search_catalog', {'query': 'EXP-CRAFT-002-C02'}),
                           ('search_kb', {'query': '容器保存物品和恢复槽位', 'top_k': 3}),
                           ('get_entry', {'id': 'guide:references/multiplayer-checklist.md'}),
                           ('lookup_api', {'symbol': 'DoStartLocalFx'}),
                           ('get_entry', {'id': 'EXP-CRAFT-002-C02'})]:
            messages.append(('tools/call', {'name': tool, 'arguments': args}))
        wire = b''.join(json.dumps({'jsonrpc': '2.0', 'id': i, 'method': method, 'params': params}).encode() + b'\n'
                        for i, (method, params) in enumerate(messages))
        replies = [json.loads(row)['result'] for row in run('serve', request=wire).splitlines()]
        assert len(replies) == len(messages)
        assert replies[0]['serverInfo']['manifest_sha256'] == status['manifest_sha256']
        assert len(replies[1]['tools']) == 11
        assert not any(reply['isError'] for reply in replies[2:])
        nav, search, guide, api, claim = [r['structuredContent'] for r in replies[2:]]
        assert nav['results'][0]['matched_pointer'] == '/claims/1'
        assert any(hit['entry']['id'] == 'FACT-DST-002' and hit['reading']['objects'] for hit in search['results'])
        assert guide['objects'] and api['results'][0]['followup']['kind'] == 'BEHAVIOR_CONTRACT'
        assert claim['objects'] == cli['objects']
        assert not (root / 'cache').exists()
        print(json.dumps(dict(status='PASS', package=manifest['version'], sha256=checksum,
                              files=len(expected), tools=len(replies[1]['tools']), requests=len(messages))))


if __name__ == '__main__':
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'dist/release')
