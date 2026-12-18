"""只读核对社区版当前正文引用的原版 Lua 行段。"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def verify(root, source):
    target = json.loads((root / 'source-epochs.json').read_bytes())['source_input_targets'][-1]
    archive = hashlib.sha256()
    with source.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            archive.update(chunk)
    if archive.hexdigest() != target['archive_sha256']:
        raise ValueError('Expected the original scripts.zip for build ' + target['game_version'])
    by_file = defaultdict(list)
    counts = {}
    for family in ('legacy', 'native_ai', 'native_core', 'native_mechanism'):
        doc = json.loads((root / 'current' / (family + '.json')).read_bytes())
        if any(doc[key] != target[key] for key in ('game_version', 'archive_sha256')):
            raise ValueError('Wrong source target in ' + family)
        refs = list(doc['sources'].values())
        if family == 'native_mechanism':
            refs = [r for group in refs for r in group]
        counts[family] = len(refs)
        for ref in refs:
            by_file[ref['source_file']].append(ref)
        for record in doc['entries']:
            scope = record['scope']
            if isinstance(scope, dict):
                for locator in scope.get('source_locators', []):
                    by_file[locator['source_path']].append(locator)
    ranges = set()
    with zipfile.ZipFile(source) as game:
        for name, refs in by_file.items():
            raw = game.read(name)
            checksum = digest(raw)
            lines = raw.decode('utf-8').splitlines()
            for ref in refs:
                first, last = ref['line_start'], ref['line_end']
                if (not 1 <= first <= last <= len(lines) or ref['file_sha256'] != checksum
                        or digest('\n'.join(lines[first-1:last]).encode('utf-8')) != ref['range_sha256']):
                    raise ValueError(f'Lua reference mismatch: {name} {first}-{last}')
                ranges.add((name, first, last))
    return {'game_version': target['game_version'], 'archive_sha256': archive.hexdigest(),
            'lua_files': len(by_file), 'unique_ranges': len(ranges), 'references': counts,
            'runtime_verified': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', type=Path, required=True, help='Path to the original scripts.zip')
    try:
        print(json.dumps(verify(ROOT, parser.parse_args().zip), ensure_ascii=False))
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
