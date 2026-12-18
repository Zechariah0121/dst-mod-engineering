"""检查社区版直接读取、归档分流及当前索引。"""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'dst-kb-service'))
sys.path.insert(0, str(ROOT))
from dst_kb import community, review_reader
from dst_kb.config import KBError
from dst_kb.public_reader import PublicReader
from scripts import check_current_sources


class CommunityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = PublicReader(ROOT)
        cls.addClassCleanup(cls.reader.close)

    def test_registration_and_all_claim_ids(self):
        r = self.reader
        self.assertEqual((r.game_version, len(r.rows), len(r.guides)), ('768513', 310, 80))
        self.assertEqual(len(r.claim_ids), 884)
        self.assertEqual(sum(len(r.records[k]['api_contracts']) for k in r.mechanisms), 438)
        for child, (key, pointer) in r.claim_ids.items():
            self.assertEqual(review_reader.at(r.records[key], pointer)['id'], child)
        self.assertEqual(sum(len(rows) for rows in json.loads(
            (ROOT / 'current/native_mechanism.json').read_bytes())['sources'].values()), 1626)

    def test_current_claim_is_reachable_without_preparation(self):
        child = 'EXP-CRAFT-002-C02'
        r = self.reader
        result = r.call('search_kb', {'query': child, 'top_k': 1})
        hit = result['results'][0]
        direct = r.call('get_entry', {'id': child})
        self.assertEqual(hit['reading'], direct)
        self.assertEqual(r.call('get_entry', hit['followup']['arguments']), direct)
        self.assertEqual(direct['source_epoch'], '768513')
        self.assertEqual(direct['pointer'], '/claims/1')
        self.assertEqual(direct['record_boundaries']['coding_status'], 'hold')
        self.assertEqual(direct['objects'][0]['value']['id'], child)
        self.assertIn('userid', direct['objects'][0]['value']['statement'])
        self.assertIn('CW-S07', {item['id'] for item in direct['source_references']})
        self.assertFalse(direct['runtime_validation_performed'])
        with self.assertRaises(KBError):
            r.call('get_entry', {'id': child, 'pointer': '/claims/2'})
        with patch.object(r, '_pass_legacy', return_value={}) as delegate:
            r.call('get_entry', {'id': 'EXP-CRAFT-002', 'source_epoch': '759671'})
            delegate.assert_called_once()

    def test_migrations_never_create_a_public_symbol(self):
        r = self.reader
        for symbol, target in [('startfx', 'DoStartLocalFx'),
                               ('inst._wormdigestionsound', 'inst.player_classified.wormdigestionsound')]:
            result = r.call('lookup_api', {'symbol': symbol})
            self.assertEqual(result['results'], [])
            step = result['migration']
            self.assertEqual(step['current_name'], target)
            follow = r.call(step['tool'], step['arguments'])
            self.assertIn(target.split('.')[-1], str(follow['objects']))
            self.assertNotIn('migration', r.call('lookup_api', {'symbol': symbol, 'owner': 'Other'}))
        api = r.call('lookup_api', {'symbol': 'DoStartLocalFx'})
        self.assertEqual(api['results'][0]['visibility'], 'local Lua function')
        self.assertEqual(api['results'][0]['source_file'], 'scripts/prefabs/fx.lua')

    def test_related_guides_are_registered_and_bidirectional(self):
        r = self.reader
        key = 'EXP-CRAFT-002'
        guide = 'guide:references/items-food-plants.md'
        self.assertIn(guide, r.read(key, '/claims/1')['related_ids'])
        self.assertIn(key, r.related[guide])
        for parent, related in r.related.items():
            for item in related:
                self.assertIn(item, r.registrations)
                self.assertIn(parent, r.related[item])

    def test_changed_bytes_cannot_silently_fall_back(self):
        original = community.read_member
        def changed(root, name):
            return original(root, name) + (b' ' if name == 'current/legacy.json' else b'')
        with patch.object(community, 'read_member', side_effect=changed):
            with self.assertRaises(KBError):
                self.reader.read('FACT-DST-001')
            with self.assertRaises(KBError):
                PublicReader(ROOT)

    def test_zip_checker_uses_raw_file_and_normalized_line_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'current').mkdir()
            path = root / 'scripts.zip'
            raw = b'head\r\none\r\ntwo\r\n'
            with zipfile.ZipFile(path, 'w') as stream:
                stream.writestr('scripts/fixture.lua', raw)
            identity = {'game_version': 'sample', 'archive_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
            (root / 'source-epochs.json').write_text(json.dumps({'source_input_targets': [identity]}))
            for family in ('legacy', 'native_ai', 'native_core', 'native_mechanism'):
                (root / 'current' / (family + '.json')).write_text(json.dumps(identity | {'entries': [], 'sources': {}}))
            ref = dict(source_file='scripts/fixture.lua', line_start=2, line_end=3,
                       file_sha256=hashlib.sha256(raw).hexdigest(), range_sha256=hashlib.sha256(b'one\ntwo').hexdigest())
            file = root / 'current/native_mechanism.json'
            for end in [3, 4]:
                ref['line_end'] = end
                file.write_text(json.dumps(identity | {'entries': [], 'sources': {'fixture': [ref]}}))
                if end == 3:
                    self.assertEqual(check_current_sources.verify(root, path)['unique_ranges'], 1)
                else:
                    with self.assertRaisesRegex(ValueError, 'reference mismatch'):
                        check_current_sources.verify(root, path)
