"""Public default discovery, identity boundaries and real source-free entrypoints."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'dst-kb-service'))
sys.path.insert(0, str(ROOT))
from dst_kb.public_reader import PublicReader
from dst_kb.public_guides import GuideContext, registered_guide_files
from dst_kb.public_catalog import PublicCatalog, tokens
from dst_kb.mcp_server import Server
from dst_kb.config import KBError
from dst_kb.service import Service
from dst_kb import native_mechanism, nativecore, review_reader

FUEL_NOTIFICATION_QUESTION = ('为什么初始化燃料和普通改变燃料百分比触发的回调不一样？'
                              'Fueled InitializeFuelLevel、DoDelta、SetPercent 各会通知谁？')

QUESTIONS = [
    ('做一顶装备后有夜视、会耗燃料、可以补充燃料的帽子', 'EXP-CHAIN-GEAR-001'),
    ('自定义法术按鼠标地面施放', 'EXP-CHAIN-SPELL-001'),
    ('角色死亡复活后定时效果如何清理', 'guide:references/characters-brains-stategraphs.md'),
    ('建筑部署收起保存耐久', 'EXP-CHAIN-DEPLOY-001'),
    ('生物两种形态变身恢复', 'EXP-CHAIN-STAGE-001'),
    ('海钓鱼群生成', 'EXP-FISH-001'),
    ('物品容器保存和恢复', 'FACT-DST-002'),
    ('RPC 客户端服务端同步', 'guide:references/networking-rpc.md'),
    ('角色动画bank build symbol', 'guide:references/assets-animation.md'),
    ('锅料理添加配方', 'guide:references/cooker-dishes.md'),
    ('农作物水肥压力', 'EXP-FARM-002'),
    ('组件移除取消定时任务', 'EXP-LIFE-006'),
]


class PublicGuideRegistrationTests(unittest.TestCase):
    def test_opted_in_reference_index_is_single_hop_and_checks_published_bytes(self):
        files = {
            'SKILL.md': ('[Index](references/index.md) <!-- kb-guide-index -->\n'
                         '[Other index](references/other-index.md) <!-- kb-guide-index -->\n'
                         '[Ordinary guide](references/ordinary.md)\n'
                         '[Manual](docs/manual.md) <!-- kb-guide-index -->\n'),
            'references/index.md': ('# Index\n\n'
                '| Build | [Receiver](receiver.md#attach) |\n'
                '| Review | [Receiver](./receiver.md#cleanup) |\n'
                '[Unpublished](unpublished.md) [Private](private.md) [Broken](broken.md)\n'
                '[Cross directory](../docs/archive.md) [Subfolder](nested/nested.md)\n'
                '```markdown\n[Example](fenced.md)\n```\n'
                '<!-- [Comment](comment.md) --> `[Example](inline.md)`\n'),
            'references/other-index.md': '# Other index\n\n[Other subject](other-subject.md)\n',
            'references/receiver.md': '# Receiver\n\n[Deep](deep.md)\n',
            'references/ordinary.md': '# Ordinary\n\n[Deep](deep.md)\n',
            'references/private.md': '# Public title\n\n<!-- local-only -->\n',
            'references/other-subject.md': '# Other subject\n',
            'references/unpublished.md': '# Unpublished\n',
            'references/deep.md': '# Deep\n',
            'references/fenced.md': '# Fenced\n',
            'references/comment.md': '# Commented\n',
            'references/inline.md': '# Inline\n',
            'references/nested/nested.md': '# Nested\n',
            'docs/manual.md': '# Manual\n\n[Archive](archive.md)\n',
            'docs/archive.md': '# Archive\n',
        }
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name, text in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text.encode('utf-8'))

            direct = {'references/index.md', 'references/ordinary.md', 'docs/manual.md', 'references/other-index.md'}
            receiver = 'references/receiver.md'
            other = 'references/other-subject.md'
            self.assertEqual(set(registered_guide_files(root)), direct | {receiver, other, 'references/unpublished.md'})
            manifest = {'schema': 'dst-complete-release/1', 'files': {}}
            for name in files.keys() - {'references/unpublished.md'}:
                raw = (root / name).read_bytes()
                manifest['files'][name] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
            (root / 'RELEASE-MANIFEST.json').write_text(json.dumps(manifest), encoding='utf-8')
            self.assertEqual(set(registered_guide_files(root)), direct | {receiver, other})
            (root / receiver).write_text('# Replaced\n', encoding='utf-8')
            self.assertEqual(set(registered_guide_files(root)), direct | {other})
            (root / receiver).write_bytes(files[receiver].encode('utf-8'))
            (root / 'references/index.md').write_text(files['references/index.md'] + '\n', encoding='utf-8')
            self.assertEqual(set(registered_guide_files(root)), direct | {other})
            (root / 'SKILL.md').write_text(files['SKILL.md'] + '\n', encoding='utf-8')
            self.assertEqual(set(registered_guide_files(root)), direct)

    def test_opted_in_reference_index_rejects_same_directory_symlink(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / 'SKILL.md').write_text('[Index](references/index.md) <!-- kb-guide-index -->\n', encoding='utf-8')
            references = root / 'references'
            references.mkdir()
            (references / 'index.md').write_text('[Secret](linked.md)\n', encoding='utf-8')
            target = references / 'private.md'
            target.write_text('# Fixture\n', encoding='utf-8')
            try:
                (references / 'linked.md').symlink_to(target)
            except OSError as exc:
                self.skipTest(f'Symlink creation unavailable: {exc}')
            self.assertEqual(set(registered_guide_files(root)), {'references/index.md'})


class PublicReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = PublicReader(ROOT)

    def test_all_four_families_read_without_preparing_sources(self):
        catalog = json.loads((ROOT / 'knowledge/CATALOG.json').read_bytes())
        self.assertCountEqual([r['id'] for r in self.reader.rows],
                              [r['id'] for r in catalog['entries']])
        self.assertEqual(len({r['family'] for r in self.reader.rows}), 4)
        with patch('prepare_sources.prepared_runtime', side_effect=AssertionError('must not prepare')):
            for row in self.reader.rows:
                result = self.reader.read(row['id'], maximum=64000)
                self.assertTrue(result['objects'], row['id'])
                self.assertLessEqual(review_reader.size(result), 64000)
                self.assertFalse(result['coding_admission_granted'])

    def test_natural_queries_deliver_body_with_scope(self):
        for question, identifier in QUESTIONS:
            with self.subTest(query=question):
                result = self.reader.call('search_kb', {'query': question, 'top_k': 3})
                hits = {r['entry']['id']: r for r in result['results']}
                self.assertIn(identifier, list(hits), question)
                body = hits[identifier]['reading']
                self.assertTrue(body['objects'])
                self.assertTrue(body['scope'])
                self.assertTrue(any(len(json.dumps(o['value'], ensure_ascii=False)) > 20 for o in body['objects']))
                self.assertLessEqual(review_reader.size(result), 64000)

    def test_character_effect_cleanup_and_skin_queries_return_the_relevant_guides_first(self):
        cases = [
            ('角色死亡复活后定时效果如何清理', 'characters-brains-stategraphs.md', 'StopTimer'),
            ('自有角色换皮肤', 'mod-skin-system.md', '衣柜'),
        ]
        for query, guide, marker in cases:
            with self.subTest(query=query):
                result = self.reader.call('search_kb', {'query': query, 'top_k': 1})
                hit = result['results'][0]
                self.assertEqual(hit['entry']['id'], f'guide:references/{guide}')
                self.assertTrue(any(marker in obj['value'] for obj in hit['reading']['objects']))

    def test_indexed_cases_use_noncanonical_ids_and_the_same_get_entry_contract(self):
        for name in ('clocks-sound', 'entry-ui-network', 'fixtures-release', 'transactions-crafting'):
            with self.subTest(name=name):
                identifier = f'guide:references/lulu-{name}.md'
                hit = self.reader.call('search_kb', {'query': identifier, 'top_k': 1})['results'][0]
                self.assertEqual(hit['entry']['id'], identifier)
                self.assertFalse(hit['entry']['canonical'])
                self.assertNotIn(identifier, {row['id'] for row in self.reader.rows})
                reading = self.reader.call(hit['followup']['tool'], hit['followup']['arguments'])
                self.assertTrue(reading['objects'])
                self.assertFalse(reading['coding_admission_granted'])
                self.assertEqual(reading['guide_sha256'], hashlib.sha256((ROOT / hit['entry']['file']).read_bytes()).hexdigest())

    def test_server_schema_and_dispatch_default_to_public_reader(self):
        server = Server()
        self.addCleanup(server.close)
        for name in ('search_kb', 'get_entry', 'lookup_api'):
            spec = next(t for t in server.tools if t['name'] == name)
            self.assertEqual(spec['inputSchema']['properties']['projection']['default'], 'reviewer')
        with patch('prepare_sources.prepared_runtime', side_effect=AssertionError('must not prepare')):
            self.assertTrue(server.call('search_kb', {'query': QUESTIONS[0][0]})['results'][0]['reading']['objects'])

    def test_legacy_coding_still_passes_only_explicit_arguments(self):
        with patch.object(self.reader, '_pass_legacy', return_value={'old': True}) as legacy:
            args = {'query': 'hat', 'projection': 'coding'}
            self.assertEqual(self.reader.call('search_kb', args), {'old': True})
            legacy.assert_called_once_with('search_kb', args)

    def test_server_explicit_epoch_and_coding_keep_original_config(self):
        with patch('dst_kb.mcp_server.resolve_epoch', return_value=None) as resolve, \
                patch('dst_kb.mcp_server.Service') as factory:
            factory.return_value.search_kb.return_value = {'legacy': True}
            server = Server('explicit-config')
            try:
                self.assertEqual(server.call('search_kb', {'query': 'x', 'mode': 'coding'}), {'legacy': True})
                resolve.assert_called_with('explicit-config', None)
                server.call('search_kb', {'query': 'x', 'source_epoch': '759671'})
                resolve.assert_called_with('explicit-config', '759671')
            finally:
                server.close()

    def test_filters_and_guide_continuation_preserve_scope(self):
        result = self.reader.call('search_kb', {'query': '保存', 'families': ['native_mechanism'], 'coding_statuses': ['hold']})
        self.assertTrue(result['results'])
        self.assertTrue(all(r['entry']['family'] == 'native_mechanism' for r in result['results']))
        with self.assertRaises(KBError) as caught:
            self.reader.call('search_kb', {'query': '保存', 'sides': ['server']})
        self.assertEqual(caught.exception.code, 'UNSUPPORTED_PUBLIC_FILTER')
        identifier = 'guide:references/complex-mod-architecture.md'
        result = self.reader.read(identifier, maximum=5000)
        objects = list(result['objects'])
        seen = set()
        while result['continuation']:
            args = result['continuation']['arguments']
            self.assertNotIn(args['cursor'], seen)
            seen.add(args['cursor'])
            result = self.reader.call(result['continuation']['tool'], args)
            self.assertLessEqual(review_reader.size(result), 64000)
            objects.extend(result['objects'])
        paragraphs = [o['value'] for o in objects if o['pointer'].startswith('/sections/')]
        self.assertEqual(paragraphs, self.reader.records[identifier]['sections'])

    def test_default_guide_delivery_keeps_hud_expectations_and_evidence_together(self):
        identifier = 'guide:references/chain-skill-resource-hud.md'
        query = '背包动作 服务器扣费 owner HUD 重建'
        tools = [('search_kb', {'query': query, 'top_k': 3}),
                 ('get_context_bundle', {'task_description': query, 'budget': 'compact'})]
        for tool, args in tools:
            with self.subTest(tool=tool):
                payload = self.reader.call(tool, args)
                self.assertLessEqual(review_reader.size(payload), payload['max_bytes'])
                result = next(r for r in payload['results'] if r['entry']['id'] == identifier)
                self.assertTrue(result['reading'], result['gap'])
                reading = result['reading']
                self.assertFalse(reading['runtime_validation_performed'])
                context = reading['guide_context']
                self.assertEqual(context['section_role'], 'acceptance_procedure')
                self.assertEqual(context['headings'][-1], '## 客户端手动验收')
                notes = {note['kind']: note for note in context['verification_notes']}
                self.assertIn('实际鼠标输入、远端复制和画面尚未运行。', notes['verification_limit']['quotes'])
                self.assertEqual(notes['reported_check']['heading'], '## 本机验证与复现')
                self.assertTrue(any('隔离专服实际通过' in quote for quote in notes['reported_check']['quotes']))
                self.assertTrue(any('无真人连接' in quote for quote in notes['reported_check']['quotes']))
                for note in notes.values():
                    source = review_reader.at(self.reader.records[identifier], note['pointer'])
                    for quote in note['quotes']:
                        self.assertIn(quote, source)
                selected = reading['objects'][0]
                direct = self.reader.call('get_entry', {'id': identifier, 'pointer': selected['pointer']})
                self.assertEqual(direct['objects'], reading['objects'])
                self.assertNotIn('guide_context', direct)
                full = self.reader.call(result['followup']['tool'], result['followup']['arguments'])
                self.assertEqual(full['objects'], [{'pointer': '', 'value': self.reader.records[identifier]}])
                self.assertTrue(all('guide_context' not in (r['reading'] or {})
                                    for r in payload['results'] if r['entry']['family'] != 'guide'))

    def test_latency_guide_keeps_reported_conditions_and_unmeasured_cases(self):
        identifier = 'guide:docs/player-latency-acceptance.md'
        query = 'Predictive None Wilson remote_predicting 5.92'
        payload = self.reader.call('get_context_bundle', {'task_description': query, 'budget': 'compact'})
        reading = next(r['reading'] for r in payload['results'] if r['entry']['id'] == identifier)
        context = reading['guide_context']
        self.assertEqual(context['headings'][-1], '## 763928 双端实测')
        self.assertEqual(context['section_role'], 'reported_results')
        notes = {note['kind']: ' '.join(note['quotes']) for note in context['verification_notes']}
        self.assertIn('回环专服', notes['reported_check'])
        self.assertIn('隔离夹具', notes['reported_check'])
        self.assertIn('指定往返延迟', notes['verification_limit'])
        self.assertIn('最早可走的精确帧数', notes['verification_limit'])

    def test_nested_markdown_owns_adjacent_prose_and_ignores_fenced_headings(self):
        sections = [
            '# Guide',
            '## Sample one',
            '### Verification',
            'The old sample passed. It was not yet tested over a LAN.',
            '## Sample two',
            '### Manual acceptance',
            'Input and visual feedback were not yet tested.',
            '````text\n## Pretend measured results',
            'The imaginary run passed.\n```',
            '### Pretend nested verification\n````',
            '~~~~text\n## Code comment, not a heading\n~~~~',
            '#### Other-player display\n1. Start a second client.',
        ]
        context = GuideContext(sections).for_pointer('/sections/11')
        self.assertEqual(context['headings'],
                         ['# Guide', '## Sample two', '### Manual acceptance', '#### Other-player display'])
        self.assertEqual(context['section_role'], 'acceptance_procedure')
        self.assertEqual(context['verification_notes'], [{
            'kind': 'verification_limit', 'pointer': '/sections/6',
            'quotes': [sections[6]], 'heading': '### Manual acceptance',
        }])

    def test_guide_context_does_not_borrow_named_sibling_evidence(self):
        sections = [
            '# 三个独立机制',
            '## A 角色的界面',
            'A 被关闭后可重新挂接。',
            '## B 世界物品的实测',
            'B 物品的服务器断言通过。',
            '## C 客机验证',
            'C 特效尚未实测。',
            '## 本机验证与复现',
            '所有样例的 Lua 编译检查通过。',
        ]
        context = GuideContext(sections).for_pointer('/sections/2')
        self.assertEqual(context['verification_notes'], [{
            'kind': 'reported_check', 'pointer': '/sections/8',
            'quotes': [sections[8]], 'heading': '## 本机验证与复现',
        }])

    def test_long_guide_quotes_yield_to_body_and_source_pointers(self):
        identifier = 'guide:references/chain-skill-resource-hud.md'
        query = '背包动作 服务器扣费 owner HUD 重建'
        args = {'task_description': query, 'budget': 'compact'}
        actual = GuideContext(self.reader.records[identifier]['sections'])
        for length in (500, 20000):
            with self.subTest(length=length):
                def long_context(pointer):
                    context = actual.for_pointer(pointer)
                    for note in context['verification_notes']:
                        if note['kind'] == 'verification_limit':
                            note['quotes'] = [note['quotes'][0] + '汉' * length]
                    return context

                guide = self.reader.guides[identifier]
                synthetic = Mock(spec=GuideContext, wraps=actual)
                synthetic.for_pointer.side_effect = long_context
                with patch.dict(guide, {'context': synthetic}):
                    payload = self.reader.call('get_context_bundle', args)
                self.assertLessEqual(review_reader.size(payload), 16000)
                selected = next(r for r in payload['results'] if r['entry']['id'] == identifier)
                self.assertTrue(selected['reading'], selected['gap'])
                context = selected['reading']['guide_context']
                self.assertEqual(context['headings'][-1], '## 客户端手动验收')
                objects = selected['reading']['objects']
                self.assertTrue(objects)
                self.assertEqual(objects[0]['value'], review_reader.at(self.reader.records[identifier], objects[0]['pointer']))
                for note in context['verification_notes']:
                    self.assertTrue(note['quotes_omitted'])
                    self.assertTrue(review_reader.at(self.reader.records[identifier], note['pointer']))
                    self.assertNotIn('quotes', note)
                followup = selected['followup']
                self.assertTrue(self.reader.call(followup['tool'], followup['arguments'])['whole_value_delivered'])

    def test_guide_context_is_built_only_on_first_body_delivery(self):
        identifier = 'guide:references/chain-skill-resource-hud.md'
        with patch('dst_kb.public_reader.GuideContext', wraps=GuideContext) as build:
            reader = PublicReader(ROOT)
            self.addCleanup(reader.close)
            reader.call('search_catalog', {'query': identifier, 'limit': 1})
            reader.call('get_entry', {'id': identifier})
            self.assertEqual(build.call_count, 0)
            reader.call('search_kb', {'query': identifier, 'top_k': 1})
            reader.call('search_kb', {'query': identifier, 'top_k': 1})
            self.assertEqual(build.call_count, 1)

    def test_matched_guide_title_surfaces_original_body_for_both_default_tools(self):
        cases = [
            ('一个装置让目标打人暂时更疼。服务器重开后，只该继续剩下那段时间，该怎么接？',
             'guide:references/chain-timed-effect.md', ('Timer', '写剩余时间', 'postpass')),
            ('瀑布明明有一块是透明的，为什么后面走过的人还是被挡住了？',
             'guide:docs/shader-client-cases.md',
             ('真实客机', '绿色靶在开写深度时被遮住', '具体人物的材质和渲染层')),
        ]
        for query, identifier, phrases in cases:
            index, expected = next((index, value) for index, value in enumerate(self.reader.records[identifier]['sections'])
                                   if all(phrase in value for phrase in phrases))
            for tool, args in [
                ('search_kb', {'query': query, 'top_k': 3}),
                ('get_context_bundle', {'task_description': query, 'budget': 'compact'}),
            ]:
                with self.subTest(identifier=identifier, tool=tool):
                    result = self.reader.call(tool, args)
                    selected = result['results'][0]
                    self.assertEqual(selected['entry']['id'], identifier)
                    self.assertTrue(selected['reading'], selected['gap'])
                    self.assertEqual(selected['reading']['objects'], [{'pointer': f'/sections/{index}', 'value': expected}])
                    self.assertLessEqual(review_reader.size(result), result['max_bytes'])
                    title = self.reader.call('get_entry', {'id': identifier, 'pointer': '/sections/0'})
                    self.assertEqual(title['objects'][0]['value'], self.reader.records[identifier]['sections'][0])

    def test_guide_body_selection_respects_nested_heading_and_keeps_inline_body(self):
        sections = [
            '# Engineering guide',
            'Earlier introduction.',
            '## Rotor settings',
            '### Attach once\nConfigure speed on the owner.',
            '```text\n## Fake options',
            'Apply speed once.\n```',
            '## Unrelated screen',
            'The preview can show Rotor names.',
            'No matching terms.',
        ]
        context = GuideContext(sections)
        pointers = context.body_pointers(tokens('Rotor'))
        self.assertEqual(pointers[0], '/sections/3')
        self.assertNotIn('/sections/2', pointers)
        self.assertNotIn('/sections/7', pointers)
        self.assertNotIn('/sections/8', pointers)
        self.assertEqual(context.for_pointer('/sections/3')['headings'],
                         ['# Engineering guide', '## Rotor settings', '### Attach once'])
        self.assertEqual(context.body_pointers(tokens('Apply speed'))[0], '/sections/5')
        self.assertNotIn('## Fake options', context.for_pointer('/sections/5')['headings'])
        self.assertEqual(GuideContext(['# Empty guide', '## Rotor']).body_pointers(tokens('Rotor')), [])

    def test_selected_owner_retains_legacy_boundaries_and_core_corrections(self):
        for identifier in ('PATTERN-NET-001', 'TEST-NET-001'):
            record = self.reader.records[identifier]
            result = self.reader.read(identifier, '/details')
            self.assertEqual(result['detail_boundaries'], record['details'])
        result = self.reader.read('NC-N004-FINAL-01', '/claims/0/statement', maximum=64000)
        self.assertEqual(result['pointer'], '/claims/0')
        self.assertEqual(result['correction_refs'], self.reader.records['NC-N004-FINAL-01']['correction_refs'])

    def test_module_export_and_bare_identity_groups(self):
        exact = self.reader.lookup({'symbol': 'require("map/object_layout").LayoutForDefinition'})
        self.assertTrue(exact['results'])
        self.assertTrue(all(r['symbol'] == exact['symbol'] for r in exact['results']))
        bare = self.reader.lookup({'symbol': 'Get', 'top_k': 30, 'max_bytes': 64000})
        self.assertGreater(bare['total_groups'], 1)
        for group in bare['groups']:
            self.assertIn('owner', group)
            self.assertIn('source_file', group)
            self.assertIn('visibility', group)
        wrong = self.reader.lookup({'symbol': 'Fueled:TakeFuelItem', 'owner': 'Other'})
        self.assertFalse(wrong['results'])
        for path in ('../scripts/components/fueled.lua', 'scripts/../secrets.lua', 'C:/secret.lua',
                     'scripts\\a.lua', 'scripts/./a.lua', 'scripts//a.lua', 'components/fueled.lua'):
            with self.assertRaises(KBError):
                self.reader.lookup({'symbol': 'Get', 'source_file': path})

    def test_lookup_uses_registered_source_path_without_confusing_locators_and_contracts(self):
        query = {'symbol': 'Deployable:CanDeploy', 'source_file': 'scripts/components/deployable.lua',
                 'owner': 'Deployable', 'family': 'native_core'}
        result = self.reader.call('lookup_api', query)
        self.assertEqual(result['total_groups'], 1)
        self.assertEqual(result['total_matches'], 2)
        self.assertCountEqual([hit['id'] for hit in result['results']], ['DC-C01', 'DC-C02'])
        for hit in result['results']:
            self.assertEqual(hit['source_file'], query['source_file'])
            followup = hit['followup']
            self.assertEqual(followup['kind'], 'SOURCE_LOCATOR')
            located = self.reader.call(followup['tool'], followup['arguments'])
            self.assertEqual(located['objects'][0]['pointer'], '/scope/source_locators/1')
            self.assertEqual(located['objects'][0]['value']['source_path'], query['source_file'])
            self.assertTrue(located['scope'])
            self.assertFalse(located['coding_admission_granted'])
            self.assertEqual(located['record_boundaries']['coding_status'].lower(), 'hold')
        for changed in ({'owner': 'Stackable'}, {'source_file': 'scripts/deployable.lua'},
                        {'family': 'native_mechanism'}, {'symbol': 'Other:CanDeploy'}):
            self.assertFalse(self.reader.call('lookup_api', query | changed)['results'])

        fueled = self.reader.call('lookup_api', {'symbol': 'Fueled:TakeFuelItem',
            'source_file': 'scripts/components/fueled.lua'})['results'][0]['followup']
        self.assertEqual(fueled['kind'], 'BEHAVIOR_CONTRACT')
        self.assertEqual(self.reader.call(fueled['tool'], fueled['arguments'])['objects'][0]['pointer'],
                         '/api_contracts/2')

    def test_lookup_canonicalizes_only_registered_legacy_relative_lua_locator(self):
        args = {'symbol': 'Get', 'source_file': 'scripts/components/stackable.lua', 'top_k': 30}
        results = self.reader.call('lookup_api', args)['results']
        source = next(hit for hit in results if hit['id'] == 'FACT-DST-005')
        self.assertEqual(source['source_file'], args['source_file'])
        self.assertIsNone(source['owner'])
        self.assertEqual(source['followup']['kind'], 'SOURCE_LOCATOR')
        located = self.reader.call(source['followup']['tool'], source['followup']['arguments'])
        self.assertEqual(located['objects'][0]['value']['file'], 'components/stackable.lua')
        owned = self.reader.call('lookup_api', args | {'owner': 'Stackable'})['results']
        self.assertTrue(owned)
        self.assertTrue(all(hit['symbol'] == 'Stackable:Get' and hit['owner'] == 'Stackable' for hit in owned))
        other_file = self.reader.call('lookup_api', args | {'source_file': 'scripts/map/static_layout.lua'})['results']
        self.assertTrue(other_file)
        self.assertTrue(all(hit['symbol'] == 'require("map/static_layout").Get' for hit in other_file))

    def test_public_explicit_ordinary_view_reports_reviewer_and_keeps_cursor(self):
        args = {'id': 'DC-C01', 'pointer': '/claims/1', 'max_bytes': 64000}
        ordinary = self.reader.call('get_entry', args)
        self.assertNotIn('view', ordinary)
        self.assertNotIn('evidence_navigation', ordinary)
        for requested in ('decision', 'reviewer'):
            viewed = self.reader.call('get_entry', args | {'view': requested})
            self.assertEqual(viewed, ordinary | {'view': 'reviewer'})
        initial = self.reader.call('get_entry', {'id': 'EXP-FISH-001', 'view': 'decision', 'max_bytes': 3500})
        self.assertEqual(initial['view'], 'reviewer')
        self.assertLessEqual(review_reader.size(initial), 3500)
        followup = initial['continuation']
        resumed = self.reader.call(followup['tool'], followup['arguments'])
        self.assertEqual(resumed['view'], 'reviewer')
        self.assertTrue(resumed['complete'])

    def test_explicit_evidence_without_prepared_sources_fails_clearly(self):
        args = {'id': 'DC-C01', 'view': 'evidence', 'purpose': 'review'}
        with (patch.object(self.reader, 'legacy', None),
              patch('prepare_sources.prepared_runtime', side_effect=RuntimeError('Fixture has no prepared sources')) as prepare):
            for changed in ({'pointer': '/claims/1'}, {'cursor': 'public-cursor'}):
                with self.assertRaises(KBError) as invalid:
                    self.reader.call('get_entry', args | changed)
                self.assertEqual(invalid.exception.code, 'INVALID_ARGUMENT')
            prepare.assert_not_called()
            for changed in ({}, {'source_epoch': '759671'}):
                with self.assertRaises(KBError) as unavailable:
                    self.reader.call('get_entry', args | changed)
                self.assertEqual(unavailable.exception.code, 'SOURCE_VERIFIED_SERVICE_UNAVAILABLE')
            with self.assertRaises(KBError) as unavailable:
                self.reader.call('resolve_evidence', {'id': args['id']})
            self.assertEqual(unavailable.exception.code, 'SOURCE_VERIFIED_SERVICE_UNAVAILABLE')

    def test_legacy_evidence_dispatch_lists_real_registered_references_and_preserves_holds(self):
        service = Service.__new__(Service)
        service.root = ROOT / 'knowledge'
        service.epoch_context = None
        service.loaded_signature = 'evidence-dispatch-fixture'
        service.ready = Mock()
        # 此测试模拟显式证据请求，数据库应装载原始归档的 32 处引用。
        archived = PublicCatalog(ROOT)
        self.addCleanup(archived.close)
        service._mechanisms = lambda: archived.mechanisms
        service.db = sqlite3.connect(':memory:')
        self.addCleanup(service.db.close)
        service.db.execute('CREATE TABLE entries(id TEXT, type TEXT, json TEXT)')
        service.db.execute('CREATE TABLE meta(key TEXT, value TEXT)')
        for identifier, entry_type in [('DC-C01', nativecore.TYPE), ('EXP-FISH-001', native_mechanism.TYPE)]:
            service.db.execute('INSERT INTO entries VALUES (?, ?, ?)',
                               (identifier, entry_type, json.dumps(archived.records[identifier])))

        def dispatch(name, args):
            return getattr(service, name)(**args)

        with patch.object(self.reader, '_pass_legacy', side_effect=dispatch):
            args = {'id': 'DC-C01', 'view': 'evidence'}
            core = self.reader.call('get_entry', args)
            self.assertEqual(core, self.reader.call('get_entry', args | {'purpose': 'review'}))
            self.assertEqual(core['projection'], 'reviewer')
            self.assertEqual(core['view'], 'evidence')
            self.assertEqual(core['entry']['reference_count'], 32)
            self.assertEqual(len(core['entry']['references']), 32)
            self.assertEqual(core['governance']['DC-C01']['coding_status'].lower(), 'hold')
            self.assertNotIn('objects', core)
            bounded = self.reader.call('get_entry', args | {'max_bytes': 1000})
            self.assertLessEqual(review_reader.size(bounded), 1000)
            self.assertEqual(bounded['withheld_reason'], 'EVIDENCE_MANIFEST_EXCEEDS_BUDGET')
            self.assertEqual(self.reader.call(bounded['retry']['tool'], bounded['retry']['arguments']), core)
            blocked = self.reader.call('get_entry', args | {'projection': 'coding'})
            self.assertTrue(blocked['withheld'])
            self.assertIsNone(blocked['entry'])

            mechanism = self.reader.call('get_entry', args | {'id': 'EXP-FISH-001'})['entry']
            self.assertEqual(mechanism['coding_status'], 'hold')
            self.assertFalse(mechanism['runtime_validation_performed'])
            selected = mechanism['references'][0]
            resolved = self.reader.call('resolve_evidence', {'id': 'EXP-FISH-001',
                'reference_index': selected['reference_index']})['evidence']['value']
            self.assertEqual(resolved, {k: v for k, v in selected.items() if k != 'reference_index'})
            self.assertTrue(service.ready.called)

    def test_total_payload_budget_and_cursor_guard(self):
        result = self.reader.call('search_kb', {'query': '装备 保存 恢复 状态', 'top_k': 30})
        self.assertLessEqual(review_reader.size(result), 64000)
        self.assertLessEqual(review_reader.size(self.reader.lookup({'symbol': 'OnSave', 'top_k': 30, 'max_bytes': 1000})), 1000)
        first = self.reader.read('NC-N004-FINAL-01', maximum=8000)
        self.assertIsNotNone(first['continuation'])
        args = first['continuation']['arguments']
        with self.assertRaises(KBError) as caught:
            self.reader.read('NC-N004-FINAL-02', args['pointer'], args['cursor'], args['max_bytes'])
        self.assertEqual(caught.exception.code, 'INVALID_CURSOR')
        for identifier in ('guide:../LICENSE', 'guide:references/../SKILL.md', 'guide:run_kb.py'):
            with self.assertRaises(KBError): self.reader.read(identifier)

    def test_search_reuses_remaining_budget_for_original_body_with_source_assessment(self):
        args = {'query': FUEL_NOTIFICATION_QUESTION}
        state = {'status': 'PARTIAL', 'snapshot_id': 'a' * 64,
                 'sources': [{'archive_sha256': 'b' * 64, 'kind': 'ZIP',
                              'source_input_index': 0, 'observed_files': {}}],
                 'references': [{'reference_id': f'ID-C03:fixture-source-status-{i}', 'status': 'UNKNOWN',
                                 'affected_entry_ids': ['ID-C03']} for i in range(160)]}
        with patch('dst_kb.evidence_snapshot.active_assessment', return_value=None):
            empty = self.reader.call('search_kb', args)['results'][0]['reading']
        with patch('dst_kb.evidence_snapshot.active_assessment', return_value=state):
            result = self.reader.call('search_kb', args)
            direct = self.reader.call('get_entry', {'id': 'ID-C03', 'pointer': '/claims/3'})
        self.assertLessEqual(review_reader.size(empty), 16000)
        self.assertGreater(review_reader.size(direct), 16000)
        self.assertEqual(result['results'][0]['reading'], direct)
        self.assertEqual(direct['objects'], empty['objects'])
        self.assertEqual(direct['scope'], empty['scope'])
        self.assertEqual(direct['source_input_assessment']['status'], 'PARTIAL')
        self.assertEqual(direct['source_input_assessment']['references'],
                         [{k: ref[k] for k in ('reference_id', 'status')} for ref in state['references']])
        self.assertLessEqual(review_reader.size(result), result['max_bytes'])

    def test_large_search_reading_never_evicts_previously_delivered_bodies(self):
        identifier = 'ID-C03'
        query = '为什么 Fueled InitializeFuelLevel、DoDelta、SetPercent 有不同通知？'
        row_ids = [identifier, 'EXP-GEAR-001', 'NC-N004-FINAL-03',
                   'guide:references/gear-fuel-repair.md']
        rows = [self.reader.registrations[k] for k in row_ids]
        original = self.reader.records[identifier]
        large_claim = original['claims'][3] | {'observation': '完整原对象' * 3500}
        large_record = original | {'claims': [large_claim]}
        with patch.dict(self.reader.records, {identifier: large_record}), \
             patch('dst_kb.evidence_snapshot.active_assessment', return_value=None), \
             patch.object(self.reader.ranker, 'rank', return_value=rows):
            single = self.reader.call('search_kb', {'query': query, 'top_k': 1})
            multiple = self.reader.call('search_kb', {'query': query})
            direct = self.reader.call('get_entry', {'id': identifier, 'pointer': '/claims/0', 'max_bytes': 64000})
            self.assertEqual(self.reader.call(multiple['results'][0]['followup']['tool'],
                                             multiple['results'][0]['followup']['arguments'])['id'], identifier)
        self.assertEqual(single['results'][0]['reading'], direct)
        self.assertEqual(direct['objects'], [{'pointer': '/claims/0', 'value': large_claim}])
        self.assertGreater(review_reader.size(direct), 50000)
        self.assertLessEqual(review_reader.size(direct), 60000)
        self.assertIsNone(multiple['results'][0]['reading'])
        self.assertTrue(all(hit['reading']['objects'] for hit in multiple['results'][1:]))
        self.assertLessEqual(review_reader.size(single), single['max_bytes'])
        self.assertLessEqual(review_reader.size(multiple), multiple['max_bytes'])

    def test_compact_reuses_remaining_budget_when_top_body_with_scope_cannot_fit(self):
        # 让明确的长范围触发预算分支，避免依赖某一版正文的恰好长度。
        original = self.reader.records['ID-C03']
        fixture = original | {'scope': original['scope'] | {'bounds': '补充范围' * 1500}}
        with patch.dict(self.reader.records, {'ID-C03': fixture}), \
             patch('dst_kb.evidence_snapshot.active_assessment', return_value=None):
            args = {'task_description': FUEL_NOTIFICATION_QUESTION, 'budget': 'compact'}
            result = self.reader.call('get_context_bundle', args)
            top, second = result['results'][:2]
            self.assertEqual(top['entry']['id'], 'ID-C03')
            self.assertIsNone(top['reading'])
            self.assertEqual(second['entry']['id'], 'EXP-GEAR-001')
            self.assertTrue(second['reading']['objects'])
            exact = self.reader.call('get_entry', second['followup']['arguments'] | {'pointer': second['reading']['pointer']})
            self.assertEqual(second['reading'], exact)
        self.assertLessEqual(review_reader.size(result), 16000)

    def test_public_search_rejects_query_exceeding_the_response_budget(self):
        with self.assertRaises(KBError) as raised:
            self.reader.call('get_context_bundle', {'task_description': '🧪' * 4000, 'budget': 'compact'})
        self.assertEqual(raised.exception.code, 'REQUEST_EXCEEDS_BUDGET')

    def test_invalid_independent_evidence_does_not_hide_public_body(self):
        with patch('dst_kb.evidence_snapshot.active_assessment', side_effect=KBError('SNAPSHOT_INVALID', 'hash mismatch')):
            result = self.reader.read('EXP-CHAIN-GEAR-001', '/claims/0')
        self.assertTrue(result['objects'])
        self.assertEqual(result['source_input_assessment']['status'], 'UNAVAILABLE')
        self.assertFalse(result['source_input_assessment']['evidence_expansion_allowed'])

    def test_snapshot_verified_once_per_request_then_revalidated(self):
        with patch('dst_kb.evidence_snapshot.active_assessment', return_value=None) as assess:
            self.reader.call('search_kb', {'query': QUESTIONS[0][0], 'top_k': 3})
            self.assertEqual(assess.call_count, 1)
            self.reader.call('search_kb', {'query': QUESTIONS[0][0], 'top_k': 3})
            self.assertEqual(assess.call_count, 2)

    def test_large_partial_source_inventory_cannot_displace_body(self):
        observed = {f'scripts/prefabs/example_{i}.lua': 'f' * 64 for i in range(2000)}
        state = {'status': 'PARTIAL', 'snapshot_id': 'a' * 64,
            'sources': [{'archive_sha256': 'b' * 64, 'kind': 'ZIP', 'source_input_index': 0,
                         'observed_files': observed}],
            'references': [{'reference_id': 'MISSING-REF', 'status': 'MISSING',
                            'affected_entry_ids': ['EXP-GEAR-001']}]}
        with patch('dst_kb.evidence_snapshot.active_assessment', return_value=state):
            result = self.reader.call('search_kb', {'query': QUESTIONS[0][0], 'top_k': 3})
        self.assertTrue(all(r['reading'] and r['reading']['objects'] for r in result['results']))
        self.assertLessEqual(review_reader.size(result), 64000)
        assessment = result['results'][0]['reading']['source_input_assessment']
        self.assertEqual(assessment['status'], 'PARTIAL')
        self.assertEqual(assessment['snapshot_status'], 'PARTIAL')
        self.assertEqual(assessment['references'][0]['status'], 'MISSING')
        self.assertEqual(assessment['sources'][0]['observed_file_count'], 2000)
        self.assertEqual(assessment['sources'][0]['observed_files_sha256'], review_reader.digest(observed))
        self.assertNotIn('observed_files', assessment['sources'][0])
        self.assertEqual(assessment['sources'][0]['archive_sha256'], 'b' * 64)
        self.assertEqual(assessment['source_details']['snapshot_id'], 'a' * 64)

    def test_real_source_free_stdio_and_cli(self):
        requests = [{'jsonrpc': '2.0', 'id': 0, 'method': 'initialize', 'params': {}}]
        requests += [{'jsonrpc': '2.0', 'id': i + 1, 'method': 'tools/call', 'params': {
            'name': 'search_kb', 'arguments': {'query': question, 'top_k': 3}}} for i, (question, _) in enumerate(QUESTIONS)]
        proc = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(ROOT / 'run_kb.py'), 'serve'],
            input='\n'.join(json.dumps(r) for r in requests) + '\n', capture_output=True, text=True, encoding='utf-8', timeout=90)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        responses = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual(len(responses), 13)
        for response in responses[1:]:
            self.assertFalse(response['result']['isError'])
            self.assertTrue(any(r['reading'] and r['reading']['objects'] for r in response['result']['structuredContent']['results']))
        cli = subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(ROOT / 'run_kb.py'), 'review', 'EXP-CHAIN-GEAR-001', '--pointer', '/claims/0'], capture_output=True, text=True, encoding='utf-8', timeout=30)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertTrue(json.loads(cli.stdout)['objects'])
