"""Current-package knowledge reading; source validation is a separate channel.

PublicCatalog remains the manifest-checked canonical registry. Guides are
navigation companions, never additions to that canonical registry.
"""
import copy
import hashlib
import json
import re
from pathlib import Path

from .config import KBError
from .public_catalog import IDENTITY, PublicCatalog, at, tokens
from .public_guides import GuideContext, fit_guide_context, guide_bytes, registered_guide_files
from . import community, review_reader, native_mechanism
from .mcp_server import TOOLS as LEGACY_TOOLS, tool, STR, check_arguments

LEGACY_SOURCE_LOCATOR = re.compile(r'/sources/[0-9]+/locator_structured/[0-9]+')
SEARCH_READING_TARGET = 16000
SEARCH_READING_GAP = 'NO_COMPLETE_RELEVANT_OBJECT_WITHIN_SEARCH_BUDGET'

INSTRUCTIONS = ('Read-only current-package DST knowledge. Default search_kb, get_entry and '
    'lookup_api read maintained community content without source preparation. Read a claim '
    'by its exact ID or follow a related guide. Search returns complete '
    'relevant original objects with their Scope, corrections and evidence state; follow '
    'get_entry continuations unchanged. Guides are navigation companions, not canonical '
    'records. Research/HOLD and source-version boundaries remain binding. Reading grants '
    'no Coding admission or runtime verification. Explicit projection=coding uses the '
    'legacy source-verified admission path. Source evidence expansion requires separately '
    'verified sources; unavailable or invalid evidence is never delivered as verified.')

TOOLS = copy.deepcopy(LEGACY_TOOLS)
PUBLIC_DESCRIPTIONS = {
    'search_kb': 'Discover current public knowledge across four families and registered task guides. Default reviewer reading returns relevant complete original body objects with Scope, corrections and independent source state. Guide excerpts include their headings and authored verification notes where available. Explicit projection=coding or mode=coding retains legacy admission. scope_logic combines supported explicit filters.',
    'get_entry': 'Read a record, guide or exact mechanism claim ID. A claim ID selects its parent and whole claim. Follow continuations unchanged or use a parent ID and record-relative JSON pointer. Explicit view=evidence lists historical source references through the prepared service, even with purpose=review. Use resolve_evidence for one reference. Explicit coding or source_epoch retains legacy source checks and admission.',
    'lookup_api': 'Find declared API identities. Qualified names match their owner. Bare names group by symbol, owner, file and visibility. Supports require("module").field. Follow followup to a source locator or contract. A retired name may have a migration link with zero exact matches. Navigation does not establish public visibility or behavior.',
    'get_context_bundle': 'Select public knowledge and guide body objects for a task, preserving Scope and evidence limits. Guide excerpts include their headings and authored verification notes where available. compact/normal/deep bound the whole response at 16000/32000/64000 bytes. Default reviewer uses current public package; explicit coding uses legacy admission.',
}
for spec in TOOLS:
    if spec['name'] in PUBLIC_DESCRIPTIONS:
        spec['description'] = PUBLIC_DESCRIPTIONS[spec['name']]
    props = spec['inputSchema']['properties']
    if 'source_epoch' in props:
        props['source_epoch']['description'] = ('Explicit legacy source-verified environment. '
            'Source-dependent requests without an epoch use the prepared default environment.')
    if 'projection' in props:
        props['projection']['default'] = 'reviewer'
    if 'top_k' in props:
        props['top_k']['maximum'] = 30
    if spec['name'] == 'get_entry':
        props['view']['description'] = ('Current public records use whole-object reviewer delivery. '
            'Evidence selects a prepared source reference manifest, with no pointer or cursor.')
        props['max_bytes']['description'] = 'Complete response budget. Defaults to 24000 for public review and 64000 for evidence.'
    if spec['name'] == 'lookup_api':
        props['family']['enum'] += ['native_ai', 'native_core']
        props['family']['default'] = 'all'
TOOLS += [
    tool('search_catalog', 'Navigate current public knowledge and registered companion guides.',
         {'query': STR, 'limit': {'type': 'integer', 'minimum': 1, 'maximum': 30}}),
    tool('read_public_entry', 'Read a public object with complete Scope and content-bound continuation.',
         {'id': STR, 'purpose': {'type': 'string', 'enum': ['review']},
          'pointer': STR, 'cursor': STR,
          'max_bytes': {'type': 'integer', 'minimum': 1000, 'maximum': 64000}}, ['id']),
]


def family_name(name):
    return {'native_core': 'core', 'native_ai': 'n001'}.get(name, name)


def canonical_script_path(path):
    return (isinstance(path, str) and path.startswith('scripts/') and path.endswith('.lua')
            and not re.search(r'[\\:\x00-\x1f\x7f]', path)
            and all(part not in ('', '.', '..') for part in path.split('/')))


def fit_guide_reading(reading, maximum):
    context = reading['guide_context']
    available = maximum - review_reader.size(reading) + review_reader.size(context)
    fitted = fit_guide_context(context, available)
    return None if fitted is None else reading | {'guide_context': fitted}


class PublicReader(PublicCatalog):
    tools = TOOLS
    instructions = INSTRUCTIONS

    def __init__(self, root):
        super().__init__(root, current=True)
        self.package_root = Path(root).resolve()
        self.registrations = {r['id']: r for r in self.rows}
        self.guides = {}
        for name, raw in registered_guide_files(self.package_root).items():
            identifier = 'guide:' + name
            text = raw.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')
            record = {'id': identifier, 'title': next((line.lstrip('# ').strip() for line in text.splitlines() if line.startswith('#')), name),
                      'scope': 'Public task guide; follow its linked records and their individual source/version boundaries.',
                      'sections': [p for p in re.split(r'\n\s*\n', text) if p.strip()]}
            self.guides[identifier] = {'sha256': hashlib.sha256(raw).hexdigest()}
            self.records[identifier] = record
            self.registrations[identifier] = {'id': identifier, 'title': record['title'], 'family': 'guide', 'file': name, 'pointer': '', 'canonical': False}
        self._ranking_rows = list(self.registrations.values())
        self.related = {}
        for guide in self.guides:
            # 双向链接只依据已登记的指南正文中明写的条目编号。
            mentions = re.findall(r'(?<![\w-])[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+(?![\w-])',
                                  '\n'.join(self.records[guide]['sections']), flags=re.ASCII)
            for key in dict.fromkeys(mentions):
                key = self.claim_ids.get(key, (key,))[0]
                if key in self.records and key not in self.related.get(guide, []):
                    self.related.setdefault(key, []).append(guide)
                    self.related.setdefault(guide, []).append(key)
        self.legacy = None
        self._apis = None

    @property
    def api_rows(self):
        if self._apis is not None:
            return self._apis
        self._apis = []
        for row in self.rows:
            self._index_apis(self.records[row['id']], row, '')
        return self._apis

    def _index_apis(self, node, row, pointer):
        if isinstance(node, dict):
            source_file = next((node[key] for key in ('source_file', 'source_path', 'file')
                                if node.get(key) is not None), None)
            # 基础族的 locator_structured 以 scripts 为相对根，完整定位对象仍保留原路径。
            if (row['family'] == 'legacy' and LEGACY_SOURCE_LOCATOR.fullmatch(pointer)
                    and isinstance(source_file, str) and not source_file.startswith('scripts/')):
                source_file = 'scripts/' + source_file
            if not canonical_script_path(source_file):
                source_file = None
            typed_identity = source_file is not None and all(isinstance(node.get(k), str) for k in ('symbol', 'visibility'))
            if typed_identity:
                identity = native_mechanism.api_identity(node | {'source_file': source_file})
                if identity:
                    self._apis.append(identity | {'id': row['id'], 'family': row['family'], 'pointer': pointer})
            for key in ('symbol', 'function', 'signature'):
                if key == 'symbol' and typed_identity:
                    continue
                value = node.get(key)
                if not isinstance(value, str):
                    continue
                match = IDENTITY.fullmatch(value.strip())
                if match:
                    symbol = match[1]
                    self._apis.append({'id': row['id'], 'family': row['family'], 'symbol': symbol,
                        'owner': node.get('owner', re.split(r'[.:][^.:]+$', symbol)[0] if re.search(r'[.:]', symbol) else None),
                        'source_file': source_file,
                        'visibility': node.get('visibility', 'NOT_RECORDED'),
                        'identity_kind': node.get('identity_kind'), 'pointer': pointer})
            for key, value in node.items():
                self._index_apis(value, row, pointer + '/' + str(key).replace('~', '~0').replace('/', '~1'))
        elif isinstance(node, list):
            for i, value in enumerate(node):
                self._index_apis(value, row, pointer + '/' + str(i))

    def boundary(self):
        return {'service_mode': 'public_reader', 'game_version': self.game_version,
                'historical_source_epoch': '759671', 'coding_context_delivered': False,
                'runtime_validation_performed': False}

    def assessment(self, identifier):
        try:
            cache = getattr(self, '_request_assessment_cache', None)
            if cache is not None and cache:
                state, failure = cache[0]
                if failure is not None:
                    raise failure
            else:
                try:
                    from .evidence_snapshot import active_assessment
                    state = active_assessment(self.package_root)
                except ImportError:
                    state = None
                except Exception as exc:
                    if cache is not None:
                        cache.append((None, exc))
                    raise
                if cache is not None:
                    cache.append((state, None))
        except ImportError:
            state = None
        except Exception as exc:
            return {'status': 'UNAVAILABLE', 'error': {'code': getattr(exc, 'code', 'EVIDENCE_STATE_INVALID'), 'message': str(exc)},
                    'evidence_expansion_allowed': False}
        if state is None:
            return {'status': 'NOT_ASSESSED', 'evidence_expansion_allowed': False}
        references = [{k: r[k] for k in ('reference_id', 'status') if k in r}
            for r in state.get('references', []) if identifier in r.get('affected_entry_ids', [])]
        sources = []
        for index, source in enumerate(state.get('sources', [])):
            observed = source.get('observed_files', {})
            sources.append({k: source[k] for k in ('archive_sha256', 'kind', 'source_input_index') if k in source} | {
                'observed_file_count': len(observed),
                'observed_files_sha256': review_reader.digest(observed),
                'source_record_sha256': review_reader.digest(source),
                'snapshot_pointer': '/sources/' + str(index)})
        return {key: state[key] for key in ('snapshot_id',) if key in state} | {
            'sources': sources,
            'source_details': {'snapshot_id': state.get('snapshot_id'), 'pointer': '/sources',
                'fingerprint_encoding': 'json.dumps(ensure_ascii=False, sort_keys=True) UTF-8 SHA256'},
            'snapshot_status': state.get('status'), 'compared_to': 'historical_record',
            'status': ('NOT_ASSESSED' if not references else 'PARTIAL' if any(r.get('status') in
                ('CHANGED_UNKNOWN', 'MISSING', 'UNKNOWN') for r in references) else 'COMPLETE'),
            'references': references,
            'runtime_game_verified': False}

    def read(self, identifier, pointer='', cursor='', maximum=24000, *, view=None):
        if identifier in self.claim_ids:
            if pointer:
                raise KBError('INVALID_ARGUMENT', 'Use either a claim ID or a parent ID with a pointer')
            identifier, pointer = self.claim_ids[identifier]
        if identifier not in self.records:
            raise KBError('INVALID_ID', 'Unknown registered knowledge or guide ID')
        record = self.records[identifier]
        row = self.registrations[identifier]
        if identifier in self.guides:
            guide = self.guides[identifier]
            raw = guide_bytes(self.package_root, row['file'])
            if raw is None or hashlib.sha256(raw).hexdigest() != guide['sha256']:
                raise KBError('PUBLIC_PACKAGE_CHANGED', 'Guide changed during this reader session')
        else:
            community.verify_session(self, row['file'])
        family = family_name(row['family'])
        context = {'entry_registration': row, 'scope': record.get('scope', record.get('scope_text')),
            'source_input_assessment': self.assessment(identifier),
            'record_boundaries': {k: record[k] for k in ('does_not_prove', 'does_not_mean', 'knowledge_kind',
                'knowledge_status', 'retrieval_status', 'coding_status', 'historical_status', 'unknowns',
                'evidence_strength', 'evidence_level', 'confidence') if k in record},
            'correction_refs': record.get('correction_refs', []),
            'correction_warnings': self._corrections(record),
            'evidence_status': 'PUBLIC_LOCATORS_NOT_SOURCE_VERIFICATION'}
        if family == 'legacy':
            context['detail_boundaries'] = record.get('details', {})
            context['source_locators'] = record.get('sources', [])
        if identifier in self.guides:
            context['guide_sha256'] = self.guides[identifier]['sha256']
        else:
            context['historical_record'] = record['historical_record']
            context['edition_game_version'] = self.game_version
        if identifier in self.related:
            context['related_ids'] = self.related[identifier][:6]
        # All stored local reference metadata is available in the whole record;
        # attach selected mechanism references rather than every global source.
        if identifier in self.mechanisms:
            document = self.mechanisms[identifier]['document']
            context.update({key: document[key] for key in ('limitations', 'source_epoch', 'archive_sha256') if key in document})
            refs = native_mechanism.local_refs(at(record, review_reader.owner_pointer(record, family, pointer)))
            context['source_references'] = [r for r in self.mechanisms[identifier]['document']['source_references'] if r['id'] in refs]
        elif record.get('evidence_refs'):
            owner = review_reader.owner_pointer(record, family, pointer)
            selected = at(record, owner)
            keys = record['evidence_refs']
            if owner.startswith('/claims/') and isinstance(selected, dict):
                keys = selected.get('evidence_refs', [])
            context['archive_sha256'] = self.archive_sha256
            context['source_references'] = [self.references[identifier][ref] for ref in keys]
        return review_reader.read(record, family, context, pointer, cursor, maximum, view=view)

    def _corrections(self, record):
        ids = set()
        for ref in record.get('correction_refs', []) + record.get('claim_refs', []) + record.get('sources', []):
            if isinstance(ref, str): ids.add(ref)
            elif isinstance(ref, dict):
                for key in ('claim_id', 'id'):
                    if isinstance(ref.get(key), str): ids.add(ref[key])
        result = [r for r in self.read_file('data/claims.json')['claims'] if r['id'] in ids and r.get('status') == 'superseded']
        for ref in record.get('correction_refs', []):
            if not isinstance(ref, dict) or not ref.get('artifact_path'):
                continue
            name = ref['artifact_path']
            if name not in self.files or self.files[name]['sha256'] != ref.get('sha256'):
                raise KBError('PUBLIC_PACKAGE_CHANGED', 'Correction artifact commitment mismatch')
            result.append({'reference': ref, 'value': at(self.read_file(name), ref.get('pointer', ''))})
        return result

    def _pass_legacy(self, name, args):
        if self.legacy is None:
            try:
                import sys
                sys.path.insert(0, str(self.package_root))
                from prepare_sources import prepared_runtime
                config, _ = prepared_runtime(self.package_root)
                from .mcp_server import Server
                self.legacy = Server(config, public_default=False)
            except Exception as exc:
                raise KBError('SOURCE_VERIFIED_SERVICE_UNAVAILABLE', str(exc)) from exc
        result = self.legacy.call(name, args)
        return result

    def call(self, name, args):
        # A response binds one fully verified snapshot. Revalidate on the next
        # request, never trust mtimes or carry source verification across calls.
        self._request_assessment_cache = []
        self._checked_files = set()
        try:
            return self._call(name, args)
        finally:
            del self._checked_files
            del self._request_assessment_cache

    def _search_reading(self, row, terms, maximum):
        identifier = row['id']
        record = self.records[identifier]
        family = family_name(row['family'])
        guide_context = None
        if family == 'guide':
            guide = self.guides[identifier]
            if 'context' not in guide:
                guide['context'] = GuideContext(record['sections'])
            guide_context = guide['context']
            candidates = guide_context.body_pointers(terms)
        else:
            # 排除仅有登记信息的对象。
            candidates = [p for p in review_reader.units(record, family, '')
                          if p.startswith(('/claims/', '/api_contracts/', '/mechanism_steps/', '/details/', '/sections/')) or p in ('/summary', '/native_fact', '/ai_coding_impact', '/common_ai_failure', '/recommended_reasoning')]
            candidates.sort(key=lambda p: -len(terms & tokens(json.dumps(at(record, p), ensure_ascii=False))))
        for pointer in candidates:
            value = self.read(identifier, pointer, maximum=maximum)
            if value.get('objects'):
                if guide_context is not None:
                    value['guide_context'] = guide_context.for_pointer(pointer)
                    value = fit_guide_reading(value, maximum)
                    if value is None:
                        continue
                return value
        return None

    def _call(self, name, args):
        spec = next((s for s in self.tools if s['name'] == name), None)
        if spec is None:
            raise KBError('INVALID_TOOL', 'Unknown tool')
        check_arguments(spec, args)
        if name == 'get_entry' and args.get('view') == 'evidence':
            review_reader.validate_evidence_selection(args.get('pointer'), args.get('cursor'))
            return self._pass_legacy(name, {'projection': 'reviewer'} | args)
        if args.get('projection') == 'coding' or args.get('mode') == 'coding' or name in ('resolve_evidence', 'validate_kb', 'get_klei_facts', 'get_tests', 'get_related'):
            return self._pass_legacy(name, args)
        if args.get('source_epoch'):
            # An explicit historical environment remains an evidence-bound
            # legacy request; never apply its cursor to current public data.
            return self._pass_legacy(name, args)
        if name in ('get_entry', 'read_public_entry'):
            return self.read(args['id'], args.get('pointer', ''), args.get('cursor', ''),
                             args.get('max_bytes', 24000), view='reviewer' if 'view' in args else None)
        if name == 'lookup_api':
            return self.lookup(args)
        if name in ('search_kb', 'search_catalog', 'get_context_bundle'):
            supported_filters = {'families', 'entry_types', 'statuses', 'knowledge_statuses', 'retrieval_statuses', 'coding_statuses', 'tags'}
            declared_filters = set(next(s for s in self.tools if s['name'] == 'search_kb')['inputSchema']['properties']) - {
                'query', 'top_k', 'mode', 'projection', 'view', 'scope_logic', 'source_epoch'}
            if any(args.get(key) for key in declared_filters - supported_filters):
                raise KBError('UNSUPPORTED_PUBLIC_FILTER', 'This filter requires an explicit source_epoch verified-service request')
            query = args.get('query', args.get('task_description', ''))
            limit = args.get('top_k', args.get('limit', 5))
            maximum = 64000
            if name == 'get_context_bundle':
                limit, maximum = {'compact': (5, 16000), 'normal': (8, 32000), 'deep': (12, 64000)}[args.get('budget', 'normal')]
            if not 1 <= limit <= 30:
                raise KBError('INVALID_ARGUMENT', 'top_k must be 1..30')
            claim = self.claim_ids.get(query.strip())
            if claim:
                rows = [self.registrations[claim[0]] | {'matched_pointer': claim[1]}]
            else:
                rows = self.ranker.rank(query)
            selected_filters = {k: v for k, v in args.items() if k in supported_filters and v}
            def matches(row):
                record = self.records[row['id']]
                fields = {'families': [row['family'], family_name(row['family'])],
                    'entry_types': [record.get('entry_type')], 'statuses': [record.get('status', row.get('status'))],
                    'tags': record.get('tags', [])}
                for key in ('knowledge_statuses', 'retrieval_statuses', 'coding_statuses'):
                    fields[key] = [record.get(key[:-2], row.get(key[:-2]))]
                checks = [bool(set(values) & set(fields[key])) for key, values in selected_filters.items()]
                return not checks or (any(checks) if args.get('scope_logic') == 'or' else all(checks))
            rows = [r for r in rows if matches(r)]
            if name == 'search_catalog':
                return self.boundary() | {'query': query, 'results': rows[:limit], 'total_matches': len(rows)}
            results = []
            terms = tokens(query)
            for row in rows[:limit]:
                identifier = row['id']
                delivered = (self.read(identifier, claim[1], maximum=maximum - 1500) if claim
                             else self._search_reading(row, terms, SEARCH_READING_TARGET))
                if delivered and not delivered.get('objects'):
                    delivered = None
                selected = {'entry': row, 'reading': delivered,
                    'gap': None if delivered else SEARCH_READING_GAP,
                    'followup': {'tool': 'get_entry', 'arguments': {'id': identifier, 'projection': 'reviewer', 'max_bytes': 64000}
                                 | ({'pointer': claim[1]} if claim else {})}}
                results.append(selected)
            payload = self.boundary() | {'query': query, 'results': results, 'total_matches': len(rows),
                'ranking': 'shared_field_weighted_bm25', 'projection': 'reviewer', 'max_bytes': maximum}
            for selected in reversed(results):
                overflow = review_reader.size(payload) - maximum
                if overflow <= 0:
                    break
                reading = selected['reading']
                if reading is None:
                    continue
                if 'guide_context' in reading:
                    fitted = fit_guide_reading(reading, review_reader.size(reading) - overflow)
                    if fitted is not None:
                        selected['reading'] = fitted
                        break
                selected['reading'] = None
                selected['gap'] = 'TOTAL_SEARCH_BUDGET_USE_FOLLOWUP'
            remaining = maximum - review_reader.size(payload)
            if remaining < 0:
                raise KBError('REQUEST_EXCEEDS_BUDGET', 'Search query and navigation exceed the total response byte budget')
            # 保留已经交付的正文，再按排名用剩余预算补读此前放不下的原对象。
            for selected in results:
                gap = selected['gap']
                if gap is None or claim:
                    continue
                # reading 的旧值与 gap 的新值都是 null，大小抵消。
                gap_bytes = review_reader.size(gap)
                available = remaining + gap_bytes
                if available < 1000 or (gap == SEARCH_READING_GAP and available <= SEARCH_READING_TARGET):
                    continue
                reading = self._search_reading(selected['entry'], terms, available)
                if reading is not None:
                    selected.update(reading=reading, gap=None)
                    remaining -= review_reader.size(reading) - gap_bytes
            return payload
        raise KBError('INVALID_TOOL', 'Unsupported public operation')

    def lookup(self, args):
        symbol = args['symbol'].strip()
        module = re.fullmatch(native_mechanism.MODULE, symbol)
        if module:
            symbol = 'require("' + module['module'] + '").' + module['member']
        if not IDENTITY.fullmatch(symbol) and not module:
            raise KBError('INVALID_ARGUMENT', 'Expected a declared bare or owner-qualified API identity')
        if args.get('source_file') is not None and not canonical_script_path(args['source_file']):
            raise KBError('INVALID_ARGUMENT', 'source_file must be an exact scripts/...lua relative identity')
        qualified = '.' in symbol or ':' in symbol
        hits = [r for r in self.api_rows if (r['symbol'] == symbol if qualified else re.split(r'[.:]', r['symbol'])[-1] == symbol)]
        for field in ('owner', 'source_file', 'identity_kind'):
            if args.get(field) is not None:
                hits = [r for r in hits if r[field] == args[field]]
        if args.get('family', 'all') != 'all':
            hits = [r for r in hits if r['family'] == args['family']]
        groups = {}
        for hit in hits:
            key = tuple(hit[k] for k in ('symbol', 'owner', 'source_file', 'visibility', 'identity_kind'))
            group = groups.setdefault(key, {k: hit[k] for k in ('symbol', 'owner', 'source_file', 'visibility', 'identity_kind')} | {'records': []})
            pointer = hit['pointer']
            if pointer.startswith('/api_contracts/'):
                kind = 'BEHAVIOR_CONTRACT'
            elif pointer.startswith('/scope/source_locators/') or LEGACY_SOURCE_LOCATOR.fullmatch(pointer):
                kind = 'SOURCE_LOCATOR'
            else:
                kind = 'REGISTERED_IDENTITY'
            group['records'].append(hit | {'followup': {'kind': kind, 'tool': 'get_entry',
                'arguments': {'id': hit['id'], 'pointer': pointer, 'projection': 'reviewer',
                              'max_bytes': args.get('max_bytes', 24000)}}})
        limit = args.get('top_k', 5)
        payload = self.boundary() | {'symbol': symbol, 'qualified': qualified, 'total_groups': len(groups),
            'groups': list(groups.values())[:limit], 'total_matches': len(hits),
            'results': [r for group in list(groups.values())[:limit] for r in group['records']],
            'contract_status': 'NAVIGATION_ONLY_USE_FOLLOWUP'}
        maximum = args.get('max_bytes', 24000)
        # 文件局部函数和字段迁移只给出处，不能伪造成同名可调用 API。
        if not hits and args.get('family', 'all') == 'all' and not any(
                args.get(k) for k in ('source_file', 'identity_kind', 'owner')):
            moved = {
                'startfx': ('DoStartLocalFx', 'EXP-RENDER-INDIRECT-FX-001', '/api_contracts/1'),
                'inst._wormdigestionsound': ('inst.player_classified.wormdigestionsound',
                                            'NC-N002-FINAL-04', '/claims/17'),
            }.get(symbol)
            if moved:
                new, key, pointer = moved
                payload['migration'] = {'current_name': new, 'tool': 'get_entry',
                                        'arguments': {'id': key, 'pointer': pointer}}
        # Groups stay whole; never split same-identity records or visibility.
        while review_reader.size(payload) > maximum and payload['groups']:
            payload['groups'].pop()
            payload['results'] = [r for group in payload['groups'] for r in group['records']]
            payload['withheld_reason'] = 'WHOLE_IDENTITY_GROUP_EXCEEDS_BUDGET'
        if review_reader.size(payload) > maximum:
            payload.pop('symbol')
            payload['symbol_sha256'] = hashlib.sha256(symbol.encode('utf-8')).hexdigest()
            payload['withheld_reason'] = 'REQUEST_IDENTITY_EXCEEDS_BUDGET'
        return payload

    def close(self):
        if getattr(self, 'legacy', None) is not None:
            self.legacy.close()
        super().close()
