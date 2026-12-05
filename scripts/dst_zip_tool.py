"""Read current DST scripts.zip directly; no extraction cache or game writes."""
import argparse
import ast
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import unicodedata
import zipfile


def scripts_zip(dst=None, archive=None):
    if archive:
        path = Path(archive).resolve()
    elif dst:
        path = Path(dst).resolve() / 'data/databundles/scripts.zip'
    else:
        raise ValueError('Provide --dst INSTALL_ROOT or --zip SCRIPTS_ZIP explicitly.')
    if not path.is_file() or not zipfile.is_zipfile(path):
        raise ValueError(f'Not a ZIP archive: {path}')
    return path


def member_name(value):
    value = value.replace('\\', '/')
    p = PurePosixPath(value)
    if p.is_absolute() or ':' in value or '..' in p.parts or not p.parts:
        raise ValueError(f'Unsafe archive member: {value!r}')
    result = str(p)
    return result if result.startswith('scripts/') else 'scripts/' + result


def lua_members(archive):
    with zipfile.ZipFile(archive) as z:
        return sorted(n for n in z.namelist() if n.startswith('scripts/') and n.endswith('.lua'))


def read_member(archive, member):
    name = member_name(member)
    with zipfile.ZipFile(archive) as z:
        return z.read(name)


class LuaSourceError(ValueError):
    pass


def decode_lua_source(name, data):
    if data.startswith(b'\x1bLua'):
        raise LuaSourceError(f'{name}: compiled Lua bytecode. Use extract for the original bytes.')
    if name == 'scripts/easing.lua':
        # 原版版权行有一个旧编码的 © 字节，其余内容仍严格按 UTF-8 读取。
        data = data.replace(b'Copyright \xa9 2001 Robert Penner', b'Copyright \xc2\xa9 2001 Robert Penner', 1)
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError as error:
        raise LuaSourceError(f'{name}: cannot decode Lua source as UTF-8 ({error})') from error


def extract_one(archive, member, output):
    data = read_member(archive, member)
    target = Path(output).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as f:
        f.write(data)
    return target


NAME_KEY = re.compile(r'[A-Za-z0-9_]+')
NAME_CONTEXT = 'STRINGS.NAMES.'
VANILLA_NAME_FILES = ('scripts/languages/chinese_s.po', 'scripts/languages/chinese_t.po')
PO_CONTEXT = re.compile(
    r'^msgctxt[ \t]+(?:"STRINGS\.NAMES\.|"(?:STRINGS(?:\.NAMES)?\.?)?"[ \t]*\r?$)[^\n]*',
    re.M,
)
PO_END = re.compile(r'^(?:[ \t]*\r?$|#|msgctxt[ \t])', re.M)
PO_FIELD = re.compile(r'(msgctxt|msgid(?:_plural)?|msgstr(?:\[\d+\])?)[ \t]+(".*")')
LUA_TOKENS = re.compile(
    r'(?P<comment>--(?:\[(?P<ceq>=*)\[.*?\](?P=ceq)\]|[^\n]*))'
    r'|\[(?P<seq>=*)\[(?P<long>.*?)\](?P=seq)\]'
    r"""|(?P<quoted>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')"""
    r'|(?P<identifier>[A-Za-z_][A-Za-z0-9_]*)|\.\.|==|[^\s]',
    re.S,
)
LUA_ESCAPE = re.compile(rb'\\([0-9]{1,3}|.)', re.S)
LUA_ESCAPE_BYTES = {
    b'a': b'\a', b'b': b'\b', b'f': b'\f', b'n': b'\n',
    b'r': b'\r', b't': b'\t', b'v': b'\v', b'\n': b'\n',
    b'\\': b'\\', b'"': b'"', b"'": b"'",
}
LUA_GLOBALS = {'GLOBAL', '_G'}
LITERAL_OPERATORS = {'..', '+', '-', '*', '/', '%', '^', '<', '>', '~', '==', 'and', 'or',
                     '[', '(', '{', '.', ':'}
FACTORIES = {'Prefab', 'MakePlayerCharacter', 'MakePlacer'}
RECIPES = {'AddRecipe', 'AddRecipe2', 'Recipe', 'Recipe2'}
REFERENCES_PER_KIND = 5


def po_quoted_value(token):
    try:
        return ast.literal_eval(token)
    except (SyntaxError, ValueError):
        return None


def po_names(text):
    # 每条目录记录单独保留，包括同一文件里重复出现的键。
    last_offset, line = 0, 1
    for entry in PO_CONTEXT.finditer(text):
        line += text.count('\n', last_offset, entry.start())
        last_offset = entry.start()
        end = PO_END.search(text, entry.end() + 1)
        fields = defaultdict(list)
        field = None
        for row in text[entry.start():end.start() if end else len(text)].splitlines():
            match = PO_FIELD.fullmatch(row.rstrip())
            if match:
                field, literal = match.groups()
            elif field and row.startswith('"'):
                literal = row.rstrip()
            else:
                field = None
                continue
            value = po_quoted_value(literal)
            if isinstance(value, str):
                fields[field].append(value)
        context = ''.join(fields.pop('msgctxt', ()))
        key = context.removeprefix(NAME_CONTEXT)
        if key != context and NAME_KEY.fullmatch(key):
            yield key, line, [(name, ''.join(parts)) for name, parts in fields.items() if any(parts)]


def lua_tokens(text):
    return [token for token in LUA_TOKENS.finditer(text) if token.group('comment') is None]


def lua_escape(match):
    escape = match[1]
    if escape.isdigit():
        return bytes((int(escape),))
    return LUA_ESCAPE_BYTES[escape]


def lua_literal(token):
    # Lua 5.1 的数字转义是十进制字节。整段拼出字节以后再按 UTF-8 解码。
    try:
        if token.group('quoted') is not None:
            data = token.group()[1:-1].encode('utf-8', 'surrogateescape')
            return LUA_ESCAPE.sub(lua_escape, data).decode('utf-8')
        if token.group('long') is not None:
            value = token.group('long').removeprefix('\n')
            return value.encode('utf-8', 'surrogateescape').decode('utf-8')
    except (KeyError, ValueError):
        return None
    return None


def lua_field(tokens, i):
    if i < len(tokens) and NAME_KEY.fullmatch(tokens[i].group()):
        return tokens[i].group(), i + 1
    if i + 2 < len(tokens) and tokens[i].group() == '[' and tokens[i + 2].group() == ']':
        key = lua_literal(tokens[i + 1])
        if key and NAME_KEY.fullmatch(key):
            return key, i + 3
    return None, i


def lua_table_names(tokens, opening):
    depth = 0
    for i in range(opening, len(tokens)):
        value = tokens[i].group()
        if (depth == 1 and tokens[i - 1].group() in {'{', ',', ';'}
                and (key_and_end := lua_field(tokens, i))[0]):
            key, end = key_and_end
            if (end + 2 < len(tokens) and tokens[end].group() == '='
                    and tokens[end + 2].group() in {',', ';', '}'}):
                name = lua_literal(tokens[end + 1])
                if name is not None:
                    yield key, tokens[i].start(), name
        if value in {'{', '(', '['}:
            depth += 1
        elif value in {'}', ')', ']'}:
            depth -= 1
            if depth == 0:
                break


def lua_expression_continues(token):
    return (token.group() in LITERAL_OPERATORS
            or token.group('quoted') is not None or token.group('long') is not None)


def leading_name_bindings(text, tokens):
    # 文件开头只认连续的全局环境别名和 GLOBAL.STRINGS 字段绑定。
    bindings = {}
    start = 0
    while start < len(tokens):
        local = tokens[start].group() == 'local'
        target = start + int(local)
        if target + 2 >= len(tokens):
            break
        alias, equals, root = tokens[target:target + 3]
        name, namespace = alias.group('identifier'), root.group()
        if (name is None or name in LUA_GLOBALS or name in bindings or equals.group() != '='
                or (namespace not in LUA_GLOBALS and bindings.get(namespace) != ())):
            break
        end, path = target + 3, ()
        if [token.group() for token in tokens[end:end + 2]] == ['.', 'STRINGS']:
            end, path = end + 2, ('STRINGS',)
            if (end + 1 < len(tokens) and tokens[end].group() == '.'
                    and (field := tokens[end + 1].group('identifier')) is not None):
                end, path = end + 2, ('STRINGS', field)
        elif not local:
            break
        if end < len(tokens):
            following = tokens[end]
            if following.group() == ';':
                end += 1
            elif (following.group() == ',' or lua_expression_continues(following)
                  or '\n' not in text[tokens[end - 1].end():following.start()]):
                break
        bindings[name] = path
        start = end
    return bindings, start


def lua_name_namespace(tokens, i, aliases):
    if i == 0 or tokens[i - 1].group() not in {'.', ':'}:
        return True
    if i < 2 or tokens[i - 1].group() != '.' or (i > 2 and tokens[i - 3].group() in {'.', ':'}):
        return False
    namespace = tokens[i - 2].group()
    return namespace in LUA_GLOBALS or aliases.get(namespace) == ()


def lua_names(text):
    # 只收集命名表的静态字面赋值。加载顺序和动态表达式仍需查源码。
    if 'STRINGS' not in text or 'NAMES' not in text:
        return
    text = re.sub(r'\r\n|\n\r|\r', '\n', text)
    tokens = lua_tokens(text)
    aliases, start = leading_name_bindings(text, tokens)
    bare_strings_is_global = aliases.get('STRINGS', ('STRINGS',)) == ('STRINGS',)
    for i in range(start, len(tokens) - 3):
        name = tokens[i].group()
        unqualified = i == 0 or tokens[i - 1].group() not in {'.', ':'}
        # 裸用可能是重新赋值、同名形参或局部声明。保留此前线索，此后停止跟踪该别名。
        if unqualified and name in aliases and tokens[i + 1].group() not in {'.', '['}:
            del aliases[name]
            if name == 'STRINGS':
                bare_strings_is_global = False
        names_alias = unqualified and aliases.get(name) == ('STRINGS', 'NAMES')
        if names_alias:
            field_at = i + 1
        elif (i + 4 < len(tokens) and name == 'STRINGS'
              and (bare_strings_is_global or not unqualified)
              and [token.group() for token in tokens[i + 1:i + 3]] == ['.', 'NAMES']
              and lua_name_namespace(tokens, i, aliases)):
            field_at = i + 3
            if tokens[field_at].group() == '=' and tokens[field_at + 1].group() == '{':
                for key, offset, value in lua_table_names(tokens, field_at + 1):
                    yield key, text.count('\n', 0, offset) + 1, [('literal', value)]
                continue
        else:
            continue
        operator = tokens[field_at].group()
        if operator not in {'.', '['}:
            continue
        key, end = lua_field(tokens, field_at + (operator == '.'))
        if not key or end + 1 >= len(tokens) or tokens[end].group() != '=':
            continue
        value = lua_literal(tokens[end + 1])
        following = tokens[end + 2] if end + 2 < len(tokens) else None
        if value is not None and (following is None or (
                not lua_expression_continues(following)
                and (not names_alias or following.group() != ','))):
            yield key, text.count('\n', 0, tokens[i].start()) + 1, [('literal', value)]


def is_link(path):
    status = path.lstat()
    return stat.S_ISLNK(status.st_mode) or bool(
        getattr(status, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def raise_walk_error(error):
    raise error


def mod_name_files(root):
    # Windows 的联接点不是普通符号链接，同样跳过，避免遍历到显式目录之外。
    for directory, subdirs, files in os.walk(root, onerror=raise_walk_error):
        directory = Path(directory)
        subdirs[:] = sorted(name for name in subdirs if name not in {'.git', '.hg', '.svn'}
                            and not is_link(directory / name))
        for name in sorted(files):
            file = directory / name
            if (file.suffix.lower() in {'.lua', '.po'} and not is_link(file)
                    and file.is_file()):
                yield file


def normalized_name(value):
    return unicodedata.normalize('NFC', value.strip()).casefold()


def source_hints(files, ids):
    raw_ids = b'|'.join(key.encode('ascii') for key in sorted(ids))
    quoted_ids = re.compile(rb"""["'](?:%s)["']""" % raw_ids, re.I)
    assignment_ids = re.compile(rb'\b(?:%s)\s*=' % raw_ids, re.I)
    hits = defaultdict(list)
    counts = defaultdict(int)
    last_hit = {}

    def add_lead(key, kind, path, line):
        bucket = key, kind
        if last_hit.get(bucket) == (path, line):
            return
        last_hit[bucket] = path, line
        counts[bucket] += 1
        if len(hits[bucket]) < REFERENCES_PER_KIND:
            hits[bucket].append((path, line))

    for relative, path, read in files:
        in_prefabs = 'prefabs' in relative.parts[:-1]
        stem = relative.stem.lower()
        if in_prefabs and stem in ids:
            add_lead(stem, 'prefab filename', path, 1)
        data = read()
        if not quoted_ids.search(data) and not (in_prefabs and assignment_ids.search(data)):
            continue
        text = data.decode('utf-8-sig', 'replace')
        tokens = lua_tokens(text)
        for i, token in enumerate(tokens):
            if token.group('quoted') is None:
                key = token.group().lower()
                # 多个 prefab 共用文件时，数据表也可能提供源码入口。
                if (in_prefabs and key in ids and 0 < i < len(tokens) - 1
                        and tokens[i - 1].group() in {'{', ',', ';'} and tokens[i + 1].group() == '='):
                    add_lead(key, 'prefab-file table key', path, text.count('\n', 0, token.start()) + 1)
                continue
            key = token.group()[1:-1].lower()
            if key not in ids:
                continue
            kind = 'prefab-file quoted ID' if in_prefabs else 'quoted ID reference'
            if (i >= 2 and i + 1 < len(tokens) and tokens[i - 1].group() == '('
                    and tokens[i + 1].group() in {',', ')'}):
                function = tokens[i - 2].group()
                if function in FACTORIES:
                    kind = f'{function} factory call'
                elif in_prefabs and re.fullmatch(r'Make[A-Z]\w*', function):
                    kind = f'{function} call in prefabs'
                elif function == 'AddPrefabPostInit':
                    kind = f'{function} behavior hook'
                elif function in RECIPES:
                    kind = f'{function} recipe call'
            add_lead(key, kind, path, text.count('\n', 0, token.start()) + 1)
    return hits, counts


def name_lookup(archive, value, mod_roots):
    query = normalized_name(value)
    if not query:
        raise ValueError('Provide a non-empty display name or ID.')
    query_key = query.removeprefix(NAME_CONTEXT.casefold())
    records = defaultdict(list)
    matched_keys = set()

    def collect(rows, kind, path):
        for key, line, fields in rows:
            matched = (query_key == key.casefold()
                       or any(query == normalized_name(name) for _, name in fields))
            if matched:
                matched_keys.add(key)
            records[key].append((matched, kind, path, line, fields))

    mod_lua_files = {}
    with zipfile.ZipFile(archive) as z:
        members = set(z.namelist())
        for member in VANILLA_NAME_FILES:
            if member in members:
                text = z.read(member).decode('utf-8-sig', 'replace')
                collect(po_names(text), 'vanilla PO', member)
        print(f'Vanilla archive {archive}')
        if not members.intersection(VANILLA_NAME_FILES):
            print('No vanilla Chinese localization PO files found in this ZIP.')
        for directory in mod_roots:
            root = Path(directory)
            if not root.is_dir() or is_link(root):
                raise ValueError(f'Provide a Mod directory that is not a link: {root}')
            root = root.resolve()
            if root in mod_lua_files:
                continue
            print(f'Mod root {root}')
            mod_lua_files[root] = []
            for file in mod_name_files(root):
                if file.suffix.lower() == '.po':
                    text = file.read_text(encoding='utf-8-sig', errors='replace')
                    collect(po_names(text), 'Mod PO', file.as_posix())
                else:
                    text = file.read_bytes().decode('utf-8-sig', 'surrogateescape')
                    collect(lua_names(text), 'Mod Lua naming', file.as_posix())
                    mod_lua_files[root].append(file)

        ids = {key.lower() for key in matched_keys}
        if not ids and NAME_KEY.fullmatch(query_key):
            ids.add(query_key)
        source_results = []
        if ids:
            vanilla_lua = sorted(n for n in members if n.startswith('scripts/') and n.endswith('.lua'))
            source_results.append(('Vanilla ZIP', *source_hints(
                ((PurePosixPath(n), n, lambda n=n: z.read(n)) for n in vanilla_lua), ids)))
            for root, files in mod_lua_files.items():
                source_results.append((f'Mod {root}', *source_hints(
                    ((f.relative_to(root), f.as_posix(), f.read_bytes) for f in files), ids)))

        if matched_keys:
            print('\nNaming candidates')
            for key in sorted(matched_keys):
                print(f'{NAME_CONTEXT}{key} (ID to search: {key.lower()})')
                for matched, kind, path, line, fields in records[key]:
                    mark = 'match' if matched else 'same key'
                    names = ', '.join(f'{field}={json.dumps(name, ensure_ascii=False)}' for field, name in fields)
                    print(f'  [{kind}, {mark}] {path}:{line} {names}'.rstrip())
        else:
            print(f'No exact STRINGS.NAMES match for {value!r}.')
            if not any(hits for _, hits, _ in source_results):
                print('Try the exact in-game label, the prefab ID, or --mod-root for the enabled Mod.')
                print('For dynamic labels, inspect the Mod source for displaynamefn or SetName.')
                return

        print('\nSource leads to verify')
        print('Check loading and registration around factory calls. Read hooks and consumers for behavior changes.')
        print('Naming entries alone establish no registration, behavior or load order.')
        for label, hits, counts in source_results:
            print(label)
            if not hits:
                print('  No static filename or quoted ID leads.')
            for (key, kind), paths in sorted(hits.items()):
                for path, line in paths:
                    print(f'  [{key}: {kind}] {path}:{line}')
                omitted = counts[key, kind] - len(paths)
                if omitted > 0:
                    print(f'  [{key}: {kind}] {omitted} further leads omitted.')
        print('Open the reported Mod file or use show <ZIP member> --start <line> for vanilla source.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument('--dst')
    source.add_argument('--zip')
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('info')
    ls = sub.add_parser('list')
    ls.add_argument('contains', nargs='?', default='')
    show = sub.add_parser('show')
    show.add_argument('member')
    show.add_argument('--start', type=int, default=1)
    show.add_argument('--count', type=int, default=120)
    grep = sub.add_parser('grep')
    grep.add_argument('pattern', help='Literal text by default')
    grep.add_argument('--regex', action='store_true')
    grep.add_argument('--path', default='')
    grep.add_argument('--limit', type=int, default=100)
    name = sub.add_parser('name', help='Look up a display name or ID and locate source leads')
    name.add_argument('value', help='Exact Chinese or English name, ID, or STRINGS.NAMES context')
    name.add_argument('--mod-root', action='append', default=[],
                      help='Also check this local Mod directory. Repeat for multiple Mods.')
    extract = sub.add_parser('extract')
    extract.add_argument('member')
    extract.add_argument('--out', required=True, help='Exact new file path; never overwrite')
    a = p.parse_args()
    try:
        archive = scripts_zip(a.dst, a.zip)
        if a.command == 'info':
            print(json.dumps({'archive': str(archive), 'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
                              'lua_files': len(lua_members(archive))}, indent=2))
        elif a.command == 'list':
            print('\n'.join(n for n in lua_members(archive) if a.contains in n))
        elif a.command == 'show':
            if a.start < 1 or a.count < 1:
                raise ValueError('start/count must be positive')
            name = member_name(a.member)
            lines = decode_lua_source(name, read_member(archive, name)).splitlines()
            for i in range(a.start - 1, min(len(lines), a.start - 1 + a.count)):
                print(f'{i+1}: {lines[i]}')
        elif a.command == 'grep':
            if a.limit < 1:
                raise ValueError('limit must be positive')
            rx = re.compile(a.pattern if a.regex else re.escape(a.pattern))
            found = 0
            with zipfile.ZipFile(archive) as z:
                for name in lua_members(archive):
                    if a.path not in name:
                        continue
                    try:
                        lines = decode_lua_source(name, z.read(name)).splitlines()
                    except LuaSourceError as error:
                        print(f'WARNING: skipped {error}', file=sys.stderr)
                        continue
                    for i, line in enumerate(lines, 1):
                        if rx.search(line):
                            print(f'{name}:{i}: {line}')
                            found += 1
                            if found >= a.limit:
                                print(f'[stopped at limit={a.limit}; refine query]', file=sys.stderr)
                                return 0
            return 0 if found else 1
        elif a.command == 'name':
            name_lookup(archive, a.value, a.mod_root)
        else:
            print(extract_one(archive, a.member, a.out))
        return 0
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, re.error) as e:
        print(f'ERROR: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
