"""社区版正文按稳定登记 ID 读取，历史环境单独保留。"""
import hashlib
import json
import re

from .config import KBError
from .native_mechanism import STATES, local_refs
from .release_identity import read_member


def committed(root, path, commitment):
    data = read_member(root, path)
    if len(data) != commitment['bytes'] or hashlib.sha256(data).hexdigest() != commitment['sha256']:
        raise KBError('PUBLIC_PACKAGE_CHANGED', 'Published knowledge changed: ' + path)
    return data


def _validate_span(ref):
    path = ref.get('source_file', ref.get('source_path', ''))
    if (not re.fullmatch(r'scripts/[\w./-]+\.lua', path)
            or any(part in ('', '.', '..') for part in path.split('/'))
            or type(ref['line_start']) is not int or type(ref['line_end']) is not int
            or not 1 <= ref['line_start'] <= ref['line_end']
            or not all(re.fullmatch(r'[0-9a-f]{64}', ref[k]) for k in ('file_sha256', 'range_sha256'))):
        raise ValueError('Invalid current Lua reference')


def load_current(server):
    root = server.package_root
    manifest = json.loads(read_member(root, 'RELEASE-MANIFEST.json'))
    files = manifest['files']
    target = json.loads(committed(root, 'source-epochs.json', files['source-epochs.json']))['source_input_targets'][-1]
    server.game_version = target['game_version']
    server.archive_sha256 = target['archive_sha256']
    server.current_files, server.claim_ids, server.references = {}, {}, {}
    catalog = {r['id']: r for r in server.rows}
    current = {}
    for family in ('legacy', 'native_ai', 'native_core', 'native_mechanism'):
        name = 'current/' + family + '.json'
        server.current_files[name] = files[name]
        doc = json.loads(committed(root, name, files[name]))
        if (doc['format'] != 'dst-community/1' or manifest['game_version'] != doc['game_version']
                or any(doc[key] != target[key] for key in ('game_version', 'archive_sha256'))):
            raise ValueError('Community release and source target differ')
        sources = doc['sources']
        mechanism = family == 'native_mechanism'
        if mechanism:
            by_file = {}
            for path, ranges in sources.items():
                for ref in ranges:
                    _validate_span(ref)
                by_file[path] = {r['id']: r for r in ranges}
                if len(by_file[path]) != len(ranges):
                    raise ValueError('Duplicate source ID in mechanism document')
        else:
            for ref in sources.values():
                _validate_span(ref)
        for index, entry in enumerate(doc['entries']):
            key = entry['id']
            row = catalog[key]
            if (key in current or row['family'] != family or not entry.get('scope')
                    or entry['historical_record'] != {'file': 'knowledge/' + row['file'], 'pointer': row['pointer']}
                    or any(row.get(field) != entry.get(field) for field in STATES
                           if field in entry or family in ('native_core', 'native_mechanism'))):
                raise ValueError('Record identity, scope or admission changed: ' + key)
            current[key] = row | {'title': entry['title'], 'file': name, 'pointer': '/entries/' + str(index)}
            server.records[key] = entry
            if mechanism:
                refs = by_file[row['file']]
                server.mechanisms[key] = {
                    'entry': entry, 'index': index,
                    'registration': {'file': name, 'sha256': files[name]['sha256'],
                                     'review': {'scope': 'static_lua', 'historical_record': entry['historical_record']}},
                    'document': {'source_epoch': doc['game_version'], 'archive_sha256': doc['archive_sha256'],
                                 'source_references': sources[row['file']],
                                 'limitations': ['仅限所列 Lua 分支，未验证引擎内部、实机表现或联机时序。']}}
                for pos, claim in enumerate(entry['claims']):
                    child = claim['id']
                    if child in server.claim_ids or child in catalog:
                        raise ValueError('Duplicate claim ID: ' + child)
                    server.claim_ids[child] = (key, '/claims/' + str(pos))
                ids = local_refs(entry)
            else:
                refs = sources
                ids = entry.get('evidence_refs', []) + [
                    ref for item in entry.get('claims', []) for ref in item.get('evidence_refs', [])]
                if isinstance(entry['scope'], dict):
                    for locator in entry['scope'].get('source_locators', []):
                        _validate_span(locator)
            if any(i not in refs for i in ids):
                raise ValueError('Unresolved Lua reference: ' + key)
            server.references[key] = refs
    if set(catalog) != set(current):
        raise ValueError('Missing community record')
    server.rows = [current[r['id']] for r in server.rows]
    index = json.loads(committed(root, 'current/CATALOG.json', files['current/CATALOG.json']))
    if index.get('game_version') != server.game_version or index['entries'] != server.rows:
        raise ValueError('Rebuild the community catalog before reading')


def verify_session(server, name):
    # 一次请求可能读取同一文件多次，跨请求必须重新验字节。
    checked = getattr(server, '_checked_files', None)
    if checked is not None and name in checked:
        return
    try:
        committed(server.package_root, name, server.current_files[name])
    except (OSError, ValueError) as exc:
        raise KBError('PUBLIC_PACKAGE_CHANGED', 'Cannot read community file: ' + name) from exc
    if checked is not None:
        checked.add(name)
