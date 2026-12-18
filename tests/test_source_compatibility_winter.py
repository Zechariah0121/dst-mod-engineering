"""冬季版输入可还原历史载荷，不能晋升为当前范围证据。"""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
import prepare_sources
import source_payload as payload


class HistoricalHealthTests(unittest.TestCase):
    def setUp(self):
        # 只模拟这三处行结构，测试不携带游戏文件。
        before = [f'row {n}\n'.encode() for n in range(1, 651)]
        before[73:75] = [b'    flag = false\n', b'    flagtime = 0\n']
        before[615] = b'    if test then\n'
        after = before.copy()
        after[615] = b'    if self.nonlethal_pct and test then\n'
        after[98:101] = [b'guard\n', *(b'    ' + x for x in before[98:101]), b'end\n']
        del after[74]
        self.before, self.after = b''.join(before), b''.join(after)
        self.path = 'scripts/components/health.lua'
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for folder, data in [('old', self.before), ('new', self.after)]:
            path = self.root / folder / self.path
            path.parent.mkdir(parents=True)
            path.write_bytes(data)
        hashes = patch.multiple(payload, HEALTH_759671=payload.sha(self.before),
                               HEALTH_768513=payload.sha(self.after))
        hashes.start()
        self.addCleanup(hashes.stop)

    def slot(self, start, end):
        raw = b''.join(self.before.splitlines(keepends=True)[start - 1:end])
        return {'encoding': 'utf8', 'kind': 'strict_knowledge_excerpt',
                'required_for_knowledge_shape': True,
                'coordinates': [{'source_file': self.path, 'line_start': start, 'line_end': end,
                                 'expected_file_sha256': payload.sha(self.before)}],
                'content_sha256': payload.sha(raw), 'content_bytes': len(raw),
                'original_json_value_sha256': payload.digest(raw.decode()),
                'line_count': end - start + 1}

    def test_reconstruction_is_not_a_current_match(self):
        source = payload.Sources([self.root / 'new'])
        matches = []
        for start, end in [(1, 108), (565, 649)]:
            slot = self.slot(start, end)
            value, match = payload.recover(slot, source)
            self.assertEqual(payload.sha(value.encode()), slot['content_sha256'])
            self.assertEqual(match['historical_line_start'], start)
            self.assertFalse(match['provided_whole_file_equals_original'])
            matches.append(dict(match, id=str(start)))
        direct = {'id': 'direct', 'match_basis': 'EXACT_ORIGINAL_RANGE_CONTENT_HASH'}
        checked = prepare_sources.direct_source_checks(
            {'matches': [*matches, direct], 'gap_statuses': {'other': 'MISSING'}})
        self.assertEqual(checked['matches'], [direct])
        self.assertEqual(checked['gap_statuses'],
                         {'1': 'CHANGED_UNKNOWN', '565': 'CHANGED_UNKNOWN', 'other': 'MISSING'})

    def test_prefer_real_range_from_second_source(self):
        source = payload.Sources([self.root / 'new', self.root / 'old'])
        _, match = payload.recover(self.slot(1, 108), source)
        self.assertEqual(match['source_input_index'], 1)
        self.assertTrue(match['provided_whole_file_equals_original'])
        self.assertEqual(match['match_basis'], 'EXACT_ORIGINAL_RANGE_CONTENT_HASH')

    def test_only_expected_file_and_required_commitments(self):
        source = payload.Sources([self.root / 'new'])
        slot = self.slot(1, 108)
        cache = {}
        self.assertIsNotNone(payload.recover(slot, source, cache)[0])
        for change in [{'required_for_knowledge_shape': False}, {'content_sha256': '0' * 64},
                       {'kind': 'identity_range_cache'}, {'content_bytes': 1}]:
            self.assertEqual(payload.recover({**slot, **change}, source, cache), (None, None))
        with self.assertRaises(ValueError):
            payload.recover(dict(slot, original_json_value_sha256='0' * 64), source)
        (self.root / 'new' / self.path).write_bytes(self.after + b'changed\n')
        self.assertEqual(payload.recover(slot, payload.Sources([self.root / 'new'])), (None, None))


if __name__ == '__main__':
    unittest.main()
