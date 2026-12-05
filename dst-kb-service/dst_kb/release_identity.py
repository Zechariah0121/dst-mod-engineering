"""读取发行清单身份，独立于游戏来源及其证据。"""
import hashlib
import json
import re
import stat


IDENTITY_FILES = ('SKILL.md', 'knowledge/PACKAGE-MANIFEST.json', 'dst-kb-service/dst_kb/mcp_server.py')


def read_member(root, name):
    path = root
    for part in name.split('/'):
        path = path / part
        info = path.lstat()
        if (stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0)
                & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0)):
            raise ValueError('Invalid release identity path')
    if not stat.S_ISREG(info.st_mode):
        raise ValueError('Invalid release identity file')
    return path.read_bytes()


def release_identity(root):
    unavailable = {'package_version': None, 'manifest_sha256': None, 'manifest_status': 'INVALID'}
    try:
        raw = read_member(root, 'RELEASE-MANIFEST.json')
    except FileNotFoundError:
        return unavailable | {'manifest_status': 'MISSING'}
    except (OSError, ValueError):
        return unavailable

    try:
        manifest = json.loads(raw)
        version, files = manifest['version'], manifest['files']
        if (manifest['schema'] != 'dst-complete-release/1'
                or not re.fullmatch(r'v[0-9]+(?:\.[0-9]+)+', version)
                or not isinstance(files, dict) or not files):
            return unavailable
        for row in files.values():
            if (type(row['bytes']) is not int or row['bytes'] < 0
                    or not re.fullmatch(r'[0-9a-f]{64}', row['sha256'])):
                return unavailable
        # 用三个包内常量定位发布对象，防止拷入格式正确的旧清单后误报旧发行身份。
        for name in IDENTITY_FILES:
            committed = files[name]
            data = read_member(root, name)
            if len(data) != committed['bytes'] or hashlib.sha256(data).hexdigest() != committed['sha256']:
                return unavailable
    except (OSError, ValueError, TypeError, KeyError):
        return unavailable

    return {'package_version': version, 'manifest_sha256': hashlib.sha256(raw).hexdigest(),
            'manifest_status': 'AVAILABLE'}
