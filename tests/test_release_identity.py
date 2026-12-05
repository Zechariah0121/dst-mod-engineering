"""验证命令行与已连接服务报告同一发行清单。"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'dst-kb-service'))
from dst_kb.mcp_server import Server
from dst_kb.release_identity import IDENTITY_FILES, release_identity


def request(method, **params):
    return {'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}


def identity(payload):
    return {key: payload[key] for key in ('package_version', 'manifest_sha256', 'manifest_status')}


class ReleaseIdentityTests(unittest.TestCase):
    def make_manifest(self, root):
        files = {}
        for name in IDENTITY_FILES:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            data = name.encode('utf-8')
            path.write_bytes(data)
            files[name] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        return {'schema': 'dst-complete-release/1', 'version': 'v2026.11.25.1', 'files': files}

    def test_available_identity_uses_exact_manifest_bytes_and_stays_bound_to_session(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / 'RELEASE-MANIFEST.json'
            raw = json.dumps(self.make_manifest(root), indent=2).encode('utf-8') + b'\n'
            path.write_bytes(raw)
            expected = {'package_version': 'v2026.11.25.1', 'manifest_status': 'AVAILABLE',
                        'manifest_sha256': hashlib.sha256(raw).hexdigest()}
            self.assertEqual(release_identity(root), expected)
            server = Server(package_root=root)
            info = server.handle(request('initialize'))['result']['serverInfo']
            self.assertEqual(info['version'], '0.3.2')
            self.assertEqual(identity(info), expected)
            path.unlink()
            with patch.object(server, 'call', return_value={'results': []}):
                result = server.handle(request('tools/call', name='search_catalog'))['result']
            self.assertEqual(identity(result['structuredContent']), expected)
            self.assertEqual(result['structuredContent'], json.loads(result['content'][0]['text']))

    def test_missing_corrupt_and_stale_manifests_do_not_assert_a_version(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / 'RELEASE-MANIFEST.json'
            unknown = {'package_version': None, 'manifest_sha256': None}
            self.assertEqual(release_identity(root), unknown | {'manifest_status': 'MISSING'})
            expected = unknown | {'manifest_status': 'INVALID'}
            path.write_bytes(b'{')
            self.assertEqual(release_identity(root), expected)
            manifest = self.make_manifest(root)
            path.write_text(json.dumps(manifest), encoding='utf-8')
            self.assertEqual(release_identity(root)['manifest_status'], 'AVAILABLE')
            del manifest['files']['dst-kb-service/dst_kb/mcp_server.py']
            path.write_text(json.dumps(manifest), encoding='utf-8')
            self.assertEqual(release_identity(root), expected)
            manifest = self.make_manifest(root)
            path.write_text(json.dumps(manifest), encoding='utf-8')
            (root / 'SKILL.md').write_text('Edited after release', encoding='utf-8')
            self.assertEqual(release_identity(root), expected)

    def test_live_stdio_public_and_catalog_status_match(self):
        messages = [request('initialize'),
                    request('tools/call', name='search_catalog', arguments={'query': '', 'limit': 1})]
        args = [sys.executable, '-I', '-B', '-X', 'utf8', str(ROOT / 'run_kb.py')]
        for mode, tool_count in (('auto', 11), ('catalog', 2)):
            with self.subTest(mode=mode):
                status = subprocess.run([*args, 'status', '--mode', mode],
                    capture_output=True, text=True, encoding='utf-8', timeout=30, check=True)
                serve = subprocess.run([*args, 'serve', '--mode', mode],
                    input=''.join(json.dumps(msg) + '\n' for msg in messages),
                    capture_output=True, text=True, encoding='utf-8', timeout=30, check=True)
                metadata = json.loads(status.stdout)
                handshake, reply = [json.loads(line)['result'] for line in serve.stdout.splitlines()]
                self.assertEqual(len(metadata['tools']), tool_count)
                self.assertEqual(handshake['serverInfo']['version'], '0.3.2')
                self.assertEqual(identity(handshake['serverInfo']), identity(metadata))
                self.assertEqual(identity(reply['structuredContent']), identity(metadata))
                self.assertEqual(reply['structuredContent'], json.loads(reply['content'][0]['text']))


if __name__ == '__main__':
    unittest.main()
