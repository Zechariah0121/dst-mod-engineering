"""Portable KB entrypoint: public catalog or fully source-verified MCP."""
import sys
sys.dont_write_bytecode = True
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess

ROOT = Path(__file__).resolve().parent
# Locate our packaged helper even when the caller uses Python isolated mode.
# Never depend on the client's working directory or inherited PYTHONPATH.
sys.path.insert(0, str(ROOT))
from prepare_sources import PreparationError, prepared_runtime


def public_review(argv):
    """Short, explicit public-review commands; keep the catalog's admission rules."""
    parser = argparse.ArgumentParser(description='Find or review registered public knowledge without preparing sources. These commands do not deliver Coding context or verify source evidence.')
    commands = parser.add_subparsers(dest='command', required=True)
    find = commands.add_parser('find', help='Find candidate IDs across all registered families')
    find.add_argument('query')
    find.add_argument('--limit', type=int, default=5)
    read = commands.add_parser('read', help='Review a record by ID, preserving Scope, HOLD and evidence limits')
    read.add_argument('id')
    read.add_argument('--pointer', default='', help='Optional record-relative JSON Pointer from a previous response')
    read.add_argument('--cursor', default='', help='Continuation cursor from a previous response')
    read.add_argument('--max-bytes', type=int, default=12000)
    args = parser.parse_args(argv)
    if sys.version_info < (3, 10):
        parser.error('Python 3.10+ is required')
    sys.path.insert(0, str(ROOT / 'dst-kb-service'))
    from dst_kb.public_reader import PublicReader
    from dst_kb.config import KBError
    if args.command == 'find':
        tool, values = 'search_catalog', {'query': args.query, 'limit': args.limit}
    else:
        tool, values = 'read_public_entry', {'id': args.id, 'purpose': 'review',
                                           'pointer': args.pointer, 'cursor': args.cursor,
                                           'max_bytes': args.max_bytes}
    try:
        server = PublicReader(ROOT)
        try:
            print(json.dumps(server.call(tool, values), ensure_ascii=False))
            return 0
        finally:
            server.close()
    except (KBError, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({'error': {'code': getattr(exc, 'code', 'CONFIG_ERROR'), 'message': str(exc)},
                          'service_started': False, 'client_configuration_modified': False},
                         ensure_ascii=False), file=sys.stderr)
        return 2


def unified_review(argv):
    """Explicit complete-object review through the existing tools."""
    parser = argparse.ArgumentParser(description='Review a complete registered object by ID, or navigate an exact API across families.')
    parser.add_argument('id', nargs='?')
    parser.add_argument('--api')
    parser.add_argument('--pointer', default='')
    parser.add_argument('--cursor', default='')
    parser.add_argument('--max-bytes', type=int, default=24000)
    parser.add_argument('--view', choices=['reviewer', 'decision', 'evidence'], help='Explicit get_entry view for ID review')
    parser.add_argument('--source-file')
    parser.add_argument('--source-epoch')
    parser.add_argument('--limit', type=int, default=5)
    args = parser.parse_args(argv)
    if sys.version_info < (3, 10):
        parser.error('Python 3.10+ is required')
    if bool(args.id) == bool(args.api):parser.error('Supply exactly one ID or --api SYMBOL')
    if args.api and (args.pointer or args.cursor or args.view):parser.error('--pointer/--cursor/--view apply to ID review')
    if args.id and args.source_file:parser.error('--source-file applies to --api')
    if not 1000 <= args.max_bytes <= 64000:parser.error('--max-bytes must be 1000..64000')
    if not 1 <= args.limit <= 30:parser.error('--limit must be 1..30')
    sys.path.insert(0, str(ROOT / 'dst-kb-service'))
    from dst_kb.config import KBError
    from dst_kb.public_reader import PublicReader
    values = {'projection': 'reviewer', 'max_bytes': args.max_bytes}
    if args.source_epoch:values['source_epoch'] = args.source_epoch
    if args.api:
        tool = 'lookup_api'
        values.update(symbol=args.api, family='all', top_k=args.limit)
        if args.source_file:values['source_file'] = args.source_file
    else:
        tool = 'get_entry'
        values.update(id=args.id, purpose='review', pointer=args.pointer, cursor=args.cursor)
        if args.view is not None:
            values['view'] = args.view
    try:
        server = PublicReader(ROOT)
        try:
            print(json.dumps(server.call(tool, values), ensure_ascii=False))
            return 0
        finally:
            server.close()
    except (KBError, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({'error': {'code': getattr(exc, 'code', 'CONFIG_ERROR'), 'message': str(exc)}}, ensure_ascii=False), file=sys.stderr)
        return 2


def main(argv=None):
    supplied = list(sys.argv[1:] if argv is None else argv)
    if supplied and supplied[0] in ('find', 'read'):
        return public_review(supplied)
    if supplied and supplied[0] == 'review':
        return unified_review(supplied[1:])
    if supplied and supplied[0] == 'maintain-sources':
        from scripts.source_compatibility import main as compatibility_main
        return compatibility_main(supplied[1:])
    if supplied and supplied[0] == 'rebuild-knowledge':
        from scripts.rebuild_knowledge import main as rebuild_main
        return rebuild_main(supplied[1:])
    parser = argparse.ArgumentParser(description=__doc__, epilog='maintain-sources assess|assess-registered|locate|legacy-inventory|legacy-assess: read-only maintenance of any explicit target ZIP; run maintain-sources --help for options.')
    parser.add_argument('command', choices=['serve', 'status', 'validate', 'reindex', 'call', 'mcp-config', 'maintain-sources', 'find', 'read', 'review'],
                        help='find QUERY / read ID / review ID / review --api SYMBOL: public knowledge access; see each command --help')
    parser.add_argument('--tool')
    parser.add_argument('--arguments-file', type=Path)
    parser.add_argument('--source-epoch', choices=['759671'])
    parser.add_argument('--mode', choices=['auto', 'full', 'catalog'], default='auto',
                        help='auto reads public knowledge without prepared sources; full requires verified sources at startup; catalog uses the legacy two-tool interface')
    args = parser.parse_args(argv)
    if sys.version_info < (3, 10):
        parser.error('Python 3.10+ is required')
    if args.command != 'call' and (args.tool or args.arguments_file or args.source_epoch):
        parser.error('--tool, --arguments-file and --source-epoch apply only to call')
    if args.command == 'mcp-config':
        print(json.dumps({'mcpServers': {'dst_engineering_kb': {
            'command': sys.executable,
            'args': ['-B', '-X', 'utf8', str(ROOT / 'run_kb.py'), 'serve', '--mode', args.mode]
        }}}, ensure_ascii=False, indent=2))
        return 0
    try:
        fallback_notice = None
        values = None
        if args.command == 'call':
            if not args.tool:
                parser.error('call requires --tool')
            values = json.loads(args.arguments_file.read_text(encoding='utf-8-sig')) if args.arguments_file else {}
            if not isinstance(values, dict):
                parser.error('Arguments must be a JSON object')
            if args.source_epoch:
                if values.get('source_epoch', args.source_epoch) != args.source_epoch:
                    parser.error('Conflicting source_epoch values')
                values['source_epoch'] = args.source_epoch
        config = build = None
        if args.mode in ('auto', 'full') and args.command in ('serve', 'status', 'call'):
            if args.mode == 'full':
                # Full requires complete sources, but does not imply Coding
                # projection. Always expose the current-package public schema.
                prepared_runtime(ROOT)
            sys.path.insert(0, str(ROOT / 'dst-kb-service'))
            from dst_kb.public_reader import PublicReader
            from dst_kb.config import KBError
            server = None
            try:
                server = PublicReader(ROOT)
                if args.command == 'status':
                    print(json.dumps(server.boundary() | server.package_identity | {'records': len(server.rows),
                        'guides': len(server.guides), 'tools': [t['name'] for t in server.tools]}, ensure_ascii=False))
                elif args.command == 'call':
                    print(json.dumps(server.call(args.tool, values), ensure_ascii=False))
                else:
                    while True:
                        line = sys.stdin.buffer.readline(1024 * 1024 + 1)
                        if not line or len(line) > 1024 * 1024:
                            break
                        try:
                            result = server.handle(json.loads(line))
                        except (ValueError, UnicodeError):
                            result = {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'Invalid JSON'}}
                        if result is not None:
                            sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False) + '\n').encode('utf-8'))
                            sys.stdout.buffer.flush()
                return 0
            except KBError as exc:
                raise PreparationError(exc.code, str(exc)) from exc
            finally:
                if server is not None:
                    server.close()
        if args.mode != 'catalog':
            try:
                config, build = prepared_runtime(ROOT)
            except PreparationError as exc:
                if args.mode != 'auto':
                    raise
                from scripts.catalog_fallback_policy import catalog_fallback
                fallback_notice = catalog_fallback(args.mode, exc.code, ROOT)
                if fallback_notice is None:
                    raise
        if build is None:
            sys.path.insert(0, str(ROOT / 'dst-kb-service'))
            from dst_kb.public_catalog import main as catalog_main
            from dst_kb.config import KBError
            try:
                return catalog_main(ROOT, args.command, args.tool, values, fallback_notice=fallback_notice)
            except KBError as exc:
                raise PreparationError(exc.code, str(exc)) from exc
        try:
            with sqlite3.connect(':memory:') as database:
                database.execute('CREATE VIRTUAL TABLE runtime_fts5_check USING fts5(value)')
        except sqlite3.Error as exc:
            raise PreparationError('FTS5_REQUIRED', 'Full MCP requires SQLite FTS5: ' + str(exc)) from exc
        command = [sys.executable, '-B', '-X', 'utf8', str(build / 'dst-kb-service' / 'dst_kb_cli.py'),
                   '--config', str(config), args.command]
        if values is not None:
            command += ['--tool', args.tool, '--arguments', json.dumps(values, ensure_ascii=False)]
        env = dict(os.environ)
        for name in ('DST_KB_PATH', 'DST_KB_INDEX', 'DST_KB_CONFIG'):
            env.pop(name, None)
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        return subprocess.run(command, env=env).returncode
    except (PreparationError, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({'error': {'code': getattr(exc, 'code', 'CONFIG_ERROR'), 'message': str(exc)},
                          'service_started': False, 'client_configuration_modified': False},
                         ensure_ascii=False, indent=2), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
