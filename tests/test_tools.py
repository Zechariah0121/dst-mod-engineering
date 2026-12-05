"""Portable tool regressions using original synthetic fixtures, not game files."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
FIXTURES = Path(__file__).resolve().parent / 'fixtures'
sys.path.insert(0, str(SCRIPTS))
import check_api as api
import dst_modtest as runner
import dst_zip_tool as ziptool


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.archive = self.root / 'scripts.zip'
        vanilla = FIXTURES / 'vanilla_stub'
        with zipfile.ZipFile(self.archive, 'w') as z:
            for path in sorted(vanilla.rglob('*.lua')):
                z.write(path, path.relative_to(vanilla).as_posix())
        self.mod = self.root / 'mod'
        shutil.copytree(FIXTURES / 'mod', self.mod)

    def tearDown(self):
        self.temp.cleanup()

    def modmain(self, content):
        (self.mod / 'modmain.lua').write_text(content, encoding='utf-8')

    def cli(self, script, *args):
        return subprocess.run([sys.executable, '-B', '-X', 'utf8', str(SCRIPTS / script), *map(str, args)],
                              capture_output=True, text=True, encoding='utf-8', timeout=15)

    def test_direct_read_no_cache(self):
        expected = (FIXTURES / 'vanilla_stub/scripts/components/health.lua').read_bytes()
        self.assertEqual(ziptool.read_member(self.archive, 'components/health.lua'), expected)
        self.assertFalse((self.root / '.zip_cache').exists())
        self.assertFalse((SCRIPTS / '.zip_cache').exists())

    def test_reject_bad_member_paths(self):
        for value in ['../escape', '/absolute', 'C:\\escape', 'scripts/../../escape']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                ziptool.read_member(self.archive, value)

    def test_extract_no_overwrite(self):
        target = self.root / 'export.lua'
        ziptool.extract_one(self.archive, 'components/health.lua', target)
        self.assertEqual(target.read_bytes(), ziptool.read_member(self.archive, 'components/health.lua'))
        target.write_text('owned by someone else', encoding='utf-8')
        with self.assertRaises(FileExistsError):
            ziptool.extract_one(self.archive, 'components/health.lua', target)
        self.assertEqual(target.read_text(encoding='utf-8'), 'owned by someone else')

    def test_explicit_invalid_archive_fails(self):
        with self.assertRaises(ValueError):
            ziptool.scripts_zip(archive=self.root / 'missing.zip')
        invalid = self.root / 'invalid.zip'
        invalid.write_text('not a zip', encoding='utf-8')
        with self.assertRaises(ValueError):
            ziptool.scripts_zip(archive=invalid)

    def test_zip_cli_reads_and_missing_search_has_distinct_exit(self):
        result = self.cli('dst_zip_tool.py', '--zip', self.archive, 'info')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['lua_files'], 2)
        result = self.cli('dst_zip_tool.py', '--zip', self.archive, 'grep', 'DoDelta')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('scripts/components/health.lua:', result.stdout)
        result = self.cli('dst_zip_tool.py', '--zip', self.archive, 'grep', 'NeverDefinedHere')
        self.assertEqual(result.returncode, 1, result.stderr)

    def test_zip_grep_continues_past_nontext_and_extract_keeps_bytes(self):
        members = {
            'scripts/a_invalid.lua': b'-- invalid text: \xff\n',
            'scripts/easing.lua': b'-- Copyright \xa9 2001 Robert Penner\n',
            'scripts/nis/compiled.lua': b'\x1bLua\x51\x00\xffpickup_lag',
            'scripts/z_text.lua': b'local pickup_lag = true\n',
        }
        with zipfile.ZipFile(self.archive, 'a') as archive:
            for name, data in members.items():
                archive.writestr(name, data)

        args = ('dst_zip_tool.py', '--zip', self.archive)
        found = self.cli(*args, 'grep', 'pickup_lag')
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertEqual(found.stdout.splitlines(), ['scripts/z_text.lua:1: local pickup_lag = true'])
        self.assertIn('skipped scripts/a_invalid.lua: cannot decode Lua source as UTF-8', found.stderr)
        self.assertIn('skipped scripts/nis/compiled.lua: compiled Lua bytecode', found.stderr)
        self.assertNotIn('scripts/easing.lua', found.stderr)

        legacy = self.cli(*args, 'show', 'easing.lua')
        self.assertEqual(legacy.returncode, 0, legacy.stderr)
        self.assertIn('Copyright © 2001 Robert Penner', legacy.stdout)
        compiled = self.cli(*args, 'show', 'nis/compiled.lua')
        self.assertEqual(compiled.returncode, 2, compiled.stderr)
        self.assertIn('Use extract for the original bytes', compiled.stderr)
        for name in ('scripts/a_invalid.lua', 'scripts/easing.lua', 'scripts/nis/compiled.lua'):
            with self.subTest(name=name):
                target = self.root / Path(name).name
                result = self.cli(*args, 'extract', name, '--out', target)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(target.read_bytes(), members[name])

    def test_zip_name_preserves_homonyms_sources_and_overrides(self):
        with zipfile.ZipFile(self.archive, 'a') as archive:
            archive.writestr('scripts/languages/chinese_s.po',
                             'msgctxt "STRINGS.NAMES.STUB_ONE"\nmsgid "Tower"\nmsgstr "高塔"\n\n'
                             'msgctxt "STRINGS.NAMES.STUB_TWO"\nmsgid "Tower"\nmsgstr "高塔"\n\n'
                             'msgctxt "STRINGS.UI.STUB_OTHER"\nmsgid "Tower"\nmsgstr "高塔"\n')
            archive.writestr('scripts/languages/chinese_t.po',
                             'msgctxt ""\r\n"STRINGS.NAMES."\r\n"STUB_ONE"\r\n'
                             'msgid "Tower"\r\nmsgstr ""\r\n"高塔"\r\n"樓"\r\n')
            archive.writestr('scripts/prefabs/combined.lua',
                             "-- MakeFake('stub_one', fn)\nreturn MakeTower('stub_one', fn)\n")
            archive.writestr('scripts/recipes.lua', "Recipe2('stub_one', {})\n")
        (self.mod / 'language_custom.po').write_text(
            'msgctxt "STRINGS.NAMES.STUB_ONE"\nmsgid "Tower"\nmsgstr "旧塔"\n\n'
            'msgctxt "STRINGS.NAMES.STUB_ONE"\nmsgid "Tower"\nmsgstr "新塔"\n\n'
            '#~ msgctxt "STRINGS.NAMES.STUB_OLD"\n#~ msgid "Tower"\n#~ msgstr "高塔"\n',
            encoding='utf-8',
        )
        other_mod = self.root / 'other mod'
        other_mod.mkdir()
        (other_mod / 'modmain.lua').write_text("AddPrefabPostInit('stub_one', function() end)\n")
        args = ('--zip', self.archive, 'name')
        result = self.cli('dst_zip_tool.py', *args, '高塔', '--mod-root', self.mod, '--mod-root', other_mod)
        self.assertEqual(result.returncode, 0, result.stderr)
        for text in ('STRINGS.NAMES.STUB_ONE (ID to search: stub_one)',
                     'STRINGS.NAMES.STUB_TWO (ID to search: stub_two)',
                     '[vanilla PO, same key] scripts/languages/chinese_t.po:1',
                     'language_custom.po:1 msgid="Tower", msgstr="旧塔"',
                     'language_custom.po:5 msgid="Tower", msgstr="新塔"',
                     '[stub_one: MakeTower call in prefabs] scripts/prefabs/combined.lua:2',
                     '[stub_one: Recipe2 recipe call] scripts/recipes.lua:1',
                     '[stub_one: AddPrefabPostInit behavior hook]',
                     'Naming entries alone establish no registration'):
            self.assertIn(text, result.stdout)
        for text in ('STUB_OTHER', 'STUB_OLD', 'MakeFake', '[Mod PO, match]'):
            self.assertNotIn(text, result.stdout)
        for query in ('高塔樓', 'tower', 'strings.names.stub_one'):
            with self.subTest(query=query):
                result = self.cli('dst_zip_tool.py', *args, query)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('STRINGS.NAMES.STUB_ONE', result.stdout)

    def test_zip_name_reads_static_mod_lua_without_running_it(self):
        self.modmain(
            'error("this file must not run")\n'
            'GLOBAL.STRINGS.NAMES.LOCAL_ONE = [[静态名称]]\n'
            'STRINGS.NAMES["LOCAL_TWO"] = "静态名称"\n'
            'STRINGS.NAMES = { LOCAL_THREE = "静态名称", ["LOCAL_FOUR"] = "静态名称" }\n'
            'STRINGS.NAMES.CONCAT = "静态名称" .. suffix\n'
            'STRINGS.NAMES.DYNAMIC = GetName("静态名称")\n'
            '-- STRINGS.NAMES.COMMENT = "静态名称"\n'
            '--[=[STRINGS.NAMES.BLOCK_COMMENT = "静态名称"]=]\n'
            'local example = [=[STRINGS.NAMES.IN_STRING = "静态名称"]=]\n'
        )
        result = self.cli('dst_zip_tool.py', '--zip', self.archive, 'name', '静态名称',
                          '--mod-root', self.mod)
        self.assertEqual(result.returncode, 0, result.stderr)
        for key in ('LOCAL_ONE', 'LOCAL_TWO', 'LOCAL_THREE', 'LOCAL_FOUR'):
            self.assertIn(f'STRINGS.NAMES.{key}', result.stdout)
        for key in ('CONCAT', 'DYNAMIC', 'COMMENT', 'BLOCK_COMMENT', 'IN_STRING'):
            self.assertNotIn(f'STRINGS.NAMES.{key}', result.stdout)
        self.assertIn('[Mod Lua naming, match]', result.stdout)
        self.assertNotIn('factory call]', result.stdout)

    def test_zip_name_decodes_lua_escape_bytes_before_utf8(self):
        source = '\n'.join([
            r'STRINGS.NAMES.LUA_ASCII = "A\065"',
            r"STRINGS.NAMES.LUA_UTF8 = '\228\184\173\230\150\135'",
            r'STRINGS.NAMES.LUA_MIXED = "中\230\150\135"',
            r'STRINGS.NAMES.LUA_CONTROLS = "A\tB\nC\\D\"E"',
            r'STRINGS.NAMES.LUA_DIGITS = "\0657"',
            'STRINGS.NAMES.LUA_NEWLINE = "first\\' + '\r\nsecond"',
            'STRINGS.NAMES.LUA_LONG = [=[\n\rfirst\r\nsecond]=]',
            r'STRINGS.NAMES.LUA_BINARY = "\255"',
            r'STRINGS.NAMES.LUA_TOO_BIG = "\256"',
            r'STRINGS.NAMES.LUA_UNSUPPORTED = "\x41"',
        ])
        actual = {key: fields[0][1] for key, _, fields in ziptool.lua_names(source)}
        self.assertEqual(actual, {
            'LUA_ASCII': 'AA',
            'LUA_UTF8': '中文',
            'LUA_MIXED': '中文',
            'LUA_CONTROLS': 'A\tB\nC\\D"E',
            'LUA_DIGITS': 'A7',
            'LUA_NEWLINE': 'first\nsecond',
            'LUA_LONG': 'first\nsecond',
        })
        raw = b'STRINGS.NAMES.RAW = "\xe4\\184\\173"\nSTRINGS.NAMES.BAD = [[\xff]]'
        actual = list(ziptool.lua_names(raw.decode('utf-8', 'surrogateescape')))
        self.assertEqual(actual, [('RAW', 1, [('literal', '中')])])

    def test_zip_name_keeps_only_explicit_global_name_forms(self):
        self.modmain(
            'STRINGS.NAMES.BARE = "名称回归"\n'
            'GLOBAL.STRINGS.NAMES.GLOBAL_OK = "名称回归"\n'
            '_G.STRINGS.NAMES["_G_OK"] = "名称回归"\n'
            'private.STRINGS.NAMES.DECOY = "名称回归"\n'
            'private.GLOBAL.STRINGS.NAMES.NESTED_GLOBAL = "名称回归"\n'
            'private._G.STRINGS.NAMES.NESTED_G = "名称回归"\n'
            'private.STRINGS.NAMES = { DECOY_TABLE = "名称回归" }\n'
        )
        result = self.cli('dst_zip_tool.py', '--zip', self.archive, 'name', '名称回归',
                          '--mod-root', self.mod)
        self.assertEqual(result.returncode, 0, result.stderr)
        for key in ('BARE', 'GLOBAL_OK', '_G_OK'):
            self.assertIn(f'STRINGS.NAMES.{key} (ID to search:', result.stdout)
        for key in ('DECOY', 'NESTED_GLOBAL', 'NESTED_G', 'DECOY_TABLE'):
            self.assertNotIn(f'STRINGS.NAMES.{key} (ID to search:', result.stdout)

    def test_zip_name_reads_leading_global_alias_until_possible_rebinding(self):
        self.modmain(
            '-- Static aliases in the file header.\n'
            'local G = GLOBAL\n'
            'local Engine = _G;\n'
            'local values = G.require("values")\n'
            'G.STRINGS.NAMES.PULSE_STONE = "Alias test label"\n'
            'Engine.STRINGS.NAMES.ALTERNATE = "Alias test label"\n'
            'private.STRINGS.NAMES.DECOY = "Alias test label"\n'
            'private.G.STRINGS.NAMES.NESTED = "Alias test label"\n'
            'local function shadow(G)\n'
            '    G.STRINGS.NAMES.SHADOWED = "Alias test label"\n'
            'end\n'
            'G.STRINGS.NAMES.AFTER_SHADOW = "Alias test label"\n'
            'Engine = private\n'
            'Engine.STRINGS.NAMES.REBOUND = "Alias test label"\n'
        )
        result = self.cli('dst_zip_tool.py', '--zip', self.archive, 'name', 'Alias test label',
                          '--mod-root', self.mod)
        self.assertEqual(result.returncode, 0, result.stderr)
        for key in ('PULSE_STONE', 'ALTERNATE'):
            self.assertIn(f'STRINGS.NAMES.{key} (ID to search:', result.stdout)
        for key in ('DECOY', 'NESTED', 'SHADOWED', 'AFTER_SHADOW', 'REBOUND'):
            self.assertNotIn(f'STRINGS.NAMES.{key} (ID to search:', result.stdout)

    def test_zip_name_skips_unproven_global_alias_declarations(self):
        for prior in ('local G = GLOBAL\n    .private',
                      'local G = GLOBAL\n    ["private"]',
                      'local GLOBAL = {}\nlocal G = GLOBAL',
                      'local G = GLOBAL or {}',
                      'if enable then\nlocal G = GLOBAL',
                      'local config = require("config")\nlocal G = GLOBAL'):
            with self.subTest(prior=prior):
                source = prior + '\nG.STRINGS.NAMES.DECOY = "Alias test label"\n'
                if prior.startswith('if'):
                    source += 'end\n'
                self.assertEqual(list(ziptool.lua_names(source)), [])

    def test_zip_name_reads_explicit_names_table_aliases(self):
        source = '\r\n'.join([
            'SKINS = GLOBAL.STRINGS.SKIN_NAMES',
            'SKINSDESC = GLOBAL.STRINGS.SKIN_DESCRIPTIONS',
            'STRINGS = GLOBAL.STRINGS.NAMES',
            'UI = GLOBAL.STRINGS.UI',
            'local Engine = _G; local Names = Engine.STRINGS.NAMES',
            '-- 直接改名和带引号的键使用原有的字面量解析。',
            'STRINGS.AMULET = "次级生命护身符"',
            r'Names["ESCAPE\095KEY"] = "\228\184\173"',
            'Names.LONG = [=[正文]=]',
            'GLOBAL.STRINGS.NAMES.DIRECT = "原有写法"',
            'private.Names.FOREIGN = "私有表"',
            'SKINS.UNRELATED = "皮肤名"',
            'STRINGS.NAMES.NESTED = "命名表的子表"',
            'Names.CONCAT = "动态" .. suffix',
            'Names[make_key()] = "动态键"',
            'Names.CALL = make_name()',
            'Names.EXTRA = "多值", other',
            'Names, other = private, Names',
            'Names.REBOUND = "已重绑"',
            'local function shadow(STRINGS)',
            '    STRINGS.SHADOWED = "同名参数"',
            'end',
            'STRINGS.AFTER = "保守停止"',
        ])
        self.assertEqual(list(ziptool.lua_names(source)), [
            ('AMULET', 7, [('literal', '次级生命护身符')]),
            ('ESCAPE_KEY', 8, [('literal', '中')]),
            ('LONG', 9, [('literal', '正文')]),
            ('DIRECT', 10, [('literal', '原有写法')]),
        ])

    def test_zip_name_rejects_unproven_names_table_aliases(self):
        for declaration in (
                'local Names = private.STRINGS.NAMES',
                'local Names = private.GLOBAL.STRINGS.NAMES',
                'local Names = GLOBAL.STRINGS.NAMES or {}',
                'local Names = GLOBAL.STRINGS.NAMES\n    .private',
                'local Names = GLOBAL.STRINGS.NAMES\n    ["private"]',
                'local Names = get_table(GLOBAL.STRINGS.NAMES)',
                'local Names = GLOBAL.STRINGS.NAMES, private',
                'local Names = _G.STRINGS.NAMES; Names = private',
                'local Names = _G.STRINGS.NAMES; local Names = private',
                'local GLOBAL = private\nlocal Names = GLOBAL.STRINGS.NAMES',
                'local g = GLOBAL\ng = private\nlocal Names = g.STRINGS.NAMES',
                'if enabled then Names = GLOBAL.STRINGS.NAMES end'):
            with self.subTest(declaration=declaration):
                source = declaration + '\nNames.DECOY = "未证实的来源"'
                self.assertEqual(list(ziptool.lua_names(source)), [])

    def test_zip_name_distinguishes_no_match_from_source_only_id(self):
        with zipfile.ZipFile(self.archive, 'a') as archive:
            archive.writestr('scripts/prefabs/file_only.lua',
                             'local data = { file_only = Factory() }\n'
                             'return Prefab("file_only", fn)')
        args = ('--zip', self.archive, 'name')
        result = self.cli('dst_zip_tool.py', *args, 'file_only')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No exact STRINGS.NAMES match for 'file_only'", result.stdout)
        self.assertIn('[file_only: Prefab factory call] scripts/prefabs/file_only.lua:2', result.stdout)
        self.assertIn('[file_only: prefab-file table key] scripts/prefabs/file_only.lua:1', result.stdout)
        result = self.cli('dst_zip_tool.py', *args, '陌生俗称')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('No exact STRINGS.NAMES match', result.stdout)
        self.assertIn('--mod-root', result.stdout)
        self.assertNotIn('Source leads to verify', result.stdout)

    def test_zip_name_does_not_follow_mod_file_or_directory_links(self):
        outside = self.root / 'outside'
        outside.mkdir()
        hidden = outside / 'hidden.lua'
        hidden.write_text('STRINGS.NAMES.HIDDEN = "仅在外部目录"\n', encoding='utf-8')
        try:
            (self.mod / 'linked.lua').symlink_to(hidden)
            (self.mod / 'linked_dir').symlink_to(outside, target_is_directory=True)
        except OSError as error:
            self.skipTest(f'Cannot create symbolic links here: {error}')
        result = self.cli('dst_zip_tool.py', '--zip', self.archive, 'name', '仅在外部目录',
                          '--mod-root', self.mod)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('No exact STRINGS.NAMES match', result.stdout)
        self.assertNotIn('linked', result.stdout)
        self.assertNotIn('outside', result.stdout)

    def test_server_and_replica_never_merged(self):
        self.modmain('inst.components.health:DoDelta(1)\ninst.components.health:GetValue()\ninst.replica.health:GetValue()')
        data = api.review(self.mod, archive=self.archive)
        self.assertEqual([c['status'] for c in data['calls']], ['DECLARED', 'NEEDS_REVIEW', 'DECLARED'])

    def test_strings_and_long_comments_are_not_calls(self):
        self.modmain('local s="inst.components.health:Fake()"\n--[=[ inst.components.health:Nope() ]=]\ninst.components.health:DoDelta(1)')
        data = api.review(self.mod, archive=self.archive)
        self.assertEqual(data['direct_calls'], 1)
        self.assertEqual(data['needs_review'], 0)

    def test_custom_component(self):
        path = self.mod / 'scripts/components/custom.lua'
        path.parent.mkdir(parents=True)
        path.write_text('local C=Class(function(self) end)\nfunction C:Reset() end\nreturn C', encoding='utf-8')
        self.modmain('inst.components.custom:Reset()')
        data = api.review(self.mod, archive=self.archive)
        self.assertEqual(data['needs_review'], 0)
        self.assertEqual(Path(data['calls'][0]['source']).resolve(), path.resolve())

    def test_other_objects_self_is_not_component_declaration(self):
        tree = api.parse_lua('local C=Class(function(self) end)\nlocal Helper={}\nfunction Helper:Init() self.OnlyHelper=function() end end\nreturn C')
        self.assertNotIn('OnlyHelper', api.declarations(tree))

    def test_invalid_lua_is_failure(self):
        self.modmain('name="bad",\nversion="1",')
        self.assertEqual(len(api.review(self.mod, archive=self.archive)['syntax_errors']), 1)

    def test_empty_input_and_wrong_source_are_errors(self):
        empty = self.root / 'empty'
        empty.mkdir()
        with self.assertRaises(ValueError):
            api.review(empty, archive=self.archive)
        with self.assertRaises(ValueError):
            api.review(self.mod, vanilla=self.root)

    def test_no_calls_is_not_declaration_evidence(self):
        self.assertEqual(api.review(self.mod, archive=self.archive)['direct_calls'], 0)
        result = self.cli('check_api.py', self.mod, '--zip', self.archive)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(json.loads(result.stdout)['direct_calls'], 0)

    def test_api_cli_exit_codes_distinguish_review_and_syntax(self):
        for source, status in [('inst.components.health:DoDelta(1)', 0),
                               ('inst.components.health:Unknown()', 2),
                               ('local = broken', 1)]:
            with self.subTest(status=status):
                self.modmain(source)
                report = self.root / 'report.json'
                result = self.cli('check_api.py', self.mod, '--zip', self.archive, '--out', report)
                self.assertEqual(result.returncode, status, result.stderr)
                data = json.loads(report.read_text(encoding='utf-8'))
                self.assertEqual(bool(data['syntax_errors']), status == 1)
                self.assertEqual(bool(data['needs_review']), status == 2)

    def test_missing_parser_dependency_is_not_reported_as_lua_syntax(self):
        self.modmain('inst.components.health:DoDelta(1)')
        report = self.root / 'report.json'
        for output_args in [[], ['--out', str(report)]]:
            with self.subTest(output_args=output_args):
                result = subprocess.run(
                    [sys.executable, '-S', str(SCRIPTS / 'check_api.py'),
                     str(self.mod), '--zip', str(self.archive), *output_args],
                    capture_output=True, text=True, encoding='utf-8', timeout=15)
                self.assertEqual(result.returncode, 2)
                self.assertIn('luaparser is required', result.stderr)
                self.assertEqual(result.stdout, '')
                self.assertFalse(report.exists())

    def test_stale_same_name_not_used(self):
        mods = self.root / 'game_mods'
        stale = mods / 'mod'
        stale.mkdir(parents=True)
        (stale / 'modinfo.lua').write_text('name="stale"', encoding='utf-8')
        before = (self.mod / 'modinfo.lua').read_bytes()
        record = runner.stage_mod(self.mod, mods, 'unique', 0)
        self.assertEqual((Path(record['staged']) / 'modinfo.lua').read_bytes(), before)
        self.assertEqual(record['sha256'], runner.file_manifest(self.mod))
        self.assertEqual((stale / 'modinfo.lua').read_text(encoding='utf-8'), 'name="stale"')
        with self.assertRaises(ValueError):
            runner.stage_mod(self.mod, mods, 'unique', 0)

    def test_current_token_required(self):
        state = runner.Outcome('new')
        for line in ['LOADING LUA SUCCESS', '[DME:new:READY]', '[DME:old:DONE]', '[MODTEST] SCRIPT_OK', 'status:ok']:
            state.consume(line)
        self.assertFalse(state.passed())
        state.consume('[DME:new:DONE]')
        self.assertTrue(state.passed())

    def test_late_failure_overrides_done(self):
        state = runner.Outcome('x')
        for line in ['LOADING LUA SUCCESS', '[DME:x:READY]', '[DME:x:DONE]', '[DME:x:FAIL] later assertion']:
            state.consume(line)
        self.assertFalse(state.passed())

    def test_script_return_is_not_done(self):
        state = runner.Outcome('x')
        state.consume('LOADING LUA SUCCESS')
        state.consume('[DME:x:READY]')
        self.assertFalse(state.passed())

    def test_every_requested_mod_must_be_loaded(self):
        state = runner.Outcome('x', ['a', 'b'])
        for line in ['LOADING LUA SUCCESS', '[DME:x:READY]', '[DME:x:DONE]', '[DME:x:LOADED:a]']:
            state.consume(line)
        self.assertFalse(state.passed())
        state.consume('[DME:old:LOADED:b]')
        self.assertFalse(state.passed())
        state.consume('[DME:x:LOADED:b]')
        self.assertTrue(state.passed())

    def test_config_and_runner_are_valid_lua(self):
        _, cluster = runner.write_cluster(self.root / 'storage', ['mod'], 11018,
                                          {'0': {'s': '\n\r\t"\\012中文', 'flag': False}})
        api.parse_lua((cluster / 'Master/modoverrides.lua').read_text(encoding='utf-8'))
        key = runner.stage_runner(self.root, 'id', script=None)
        api.parse_lua((Path(key['staged']) / 'modmain.lua').read_text(encoding='utf-8'))
        behavior = FIXTURES / 'behavior.lua'
        key = runner.stage_runner(self.root, 'id2', script=behavior)
        target = Path(key['staged'])
        api.parse_lua((target / 'modmain.lua').read_text(encoding='utf-8'))
        self.assertEqual((target / 'test_script.lua').read_bytes(), behavior.read_bytes())

    def test_nonfinite_cli_inputs_are_rejected_before_environment_checks(self):
        for flag, value in [('--timeout', 'nan'), ('--grace', 'inf'), ('--delay', 'nan')]:
            with self.subTest(flag=flag):
                result = self.cli('dst_modtest.py', self.mod, '--dst', self.root,
                                  '--out', self.root / 'out', flag, value)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stderr.strip(), 'ERROR: Invalid timeout/grace/delay')
                self.assertFalse((self.root / 'out').exists())

    def test_nonfinite_config_numbers_are_rejected(self):
        for value in [float('nan'), float('inf'), -float('inf')]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                runner.lua_value({'value': value})

    def run_fake_server(self, body, timeout=5, grace=0.25):
        command = [sys.executable, '-u', '-c', 'import time\n' + body]
        log = self.root / 'console.log'
        result = runner.run_server(command, self.root, log, 'current', timeout, grace,
                                   quiet=True, expected=['fixture'])
        return result, log.read_text(encoding='utf-8')

    def ready_lines(self):
        return 'print("LOADING LUA SUCCESS\\n[DME:current:LOADED:fixture]\\n[DME:current:READY]", flush=True)\n'

    def test_subprocess_matching_completion_passes_after_observation(self):
        result, log = self.run_fake_server(self.ready_lines() +
            'print("[DME:current:DONE]", flush=True)\ntime.sleep(10)')
        self.assertTrue(result['passed'], result)
        self.assertIsNone(result['failure'])
        self.assertIn('[DME:current:DONE]', log)
        self.assertGreaterEqual(result['elapsed_seconds'], result['observation_after_done_seconds'])

    def test_subprocess_late_failure_is_not_lost(self):
        result, log = self.run_fake_server(self.ready_lines() +
            'print("[DME:current:DONE]", flush=True)\n'
            'time.sleep(0.05)\nprint("[DME:current:FAIL] delayed assertion", flush=True)\ntime.sleep(10)')
        self.assertFalse(result['passed'])
        self.assertIn('delayed assertion', result['failure'])
        self.assertIn('delayed assertion', log)

    def test_subprocess_missing_done_times_out(self):
        result, log = self.run_fake_server(self.ready_lines() + 'time.sleep(10)', timeout=1)
        self.assertFalse(result['passed'])
        self.assertFalse(result['done'])
        self.assertIsNotNone(result['failure'])
        self.assertIn('[DME:current:READY]', log)

    def test_subprocess_early_exit_is_not_success(self):
        result, _ = self.run_fake_server(self.ready_lines() + 'print("[DME:current:DONE]", flush=True)', grace=5)
        self.assertEqual(result['returncode'], 0)
        self.assertFalse(result['passed'])
        self.assertIsNotNone(result['failure'])

    def test_all_repository_lua_fixtures_parse(self):
        for path in FIXTURES.rglob('*.lua'):
            with self.subTest(path=path.relative_to(FIXTURES)):
                api.parse_lua(path.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
