"""Guide navigation context derived from the published Markdown."""
import hashlib
import json
import re
import stat
from pathlib import PurePosixPath

from .public_catalog import tokens
from .review_reader import size


_FENCE = re.compile(r' {0,3}(`{3,}|~{3,})(.*)')
_HEADING = re.compile(r' {0,3}(#{1,6})(?:[ \t]+(.*)|[ \t]*)$')
_RESULT_HEADING = re.compile(r'实测|运行结果|实机结果|(?:observed|measured|test) results', re.I)
_CHECK_HEADING = re.compile(r'验证|已验|待验|检查结果|validation|evidence|verification|verified', re.I)
_PLAN_HEADING = re.compile(r'验收|复跑|复现|测试角色与环境|操作步骤|输入序列|acceptance|test plan|procedure|reproduction', re.I)
_SCOPE_HEADING = re.compile(r'\bscope\b|证据范围|已知边界|验证范围|limitations', re.I)
_SHARED_VERIFICATION_HEADING = re.compile(
    r'(?:\d+\s+)?(?:(?:本机|隔离专服|双端|专服)\s*)?(?:验证|实测|运行结果|实机结果|检查|已验)'
    r'(?:与(?:复现|来源|待验|尚未验证|证据范围))?|'
    r'(?:原版来源和)?(?:已知边界|证据范围|验证范围)|'
    r'scope(?:\s*与读取顺序)?|(?:test|observed|measured) results|'
    r'verification|validation|evidence|limitations', re.I)
_LIMIT = re.compile(
    r'尚未|仍待|仍需另[行测]|待验|待实测|未运行|未实测|未验证|未测|未经|尚待|'
    r'\b(?:not (?:yet )?(?:tested|run|verified|measured)|untested|out of scope)\b', re.I)
_SCOPE = re.compile(r'仅限|范围[为限包括]|只覆盖|适用范围|\bscope[:：]', re.I)
_REPORTED = re.compile(
    r'实际通过|已通过|(?:专服|检查|验证|断言)通过|通过[了两三四\d]|已完成|'
    r'\b(?:passed|observed|measured|verified)\b', re.I)
_DATED_RUN = re.compile(r'^\d{4}-\d{2}-\d{2}.{0,100}(?:加入|运行|ran|joined)', re.I)
_TEST_CONDITION = re.compile(r'^(?:该|本次|测试|隔离夹具|夹具|替身)|^the (?:run|test|fixture)', re.I)
_SKILL_LINK = re.compile(r'\]\(((?:references|docs)/[^)#\s]+\.md)(?:#[^)]*)?\)')
_SIBLING_LINK = re.compile(r'(?<!!)\[[^\]\n]+\]\((?:\./)?([^/\\:#)\s]+\.md)(?:#[^)]*)?\)')
_INDEX_MARKER = '<!-- kb-guide-index -->'
_NON_LINK_MARKUP = re.compile(r'<!--.*?-->|(`+)[^\n]*?\1', re.S)


def guide_bytes(root, name):
    parts = PurePosixPath(name)
    if (not parts.parts or parts.is_absolute() or '..' in parts.parts or parts.as_posix() != name
            or '\\' in name or ':' in name):
        return None
    path = root
    try:
        for part in parts.parts:
            path = path / part
            info = path.lstat()
            if (stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0)
                    & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0)):
                return None
        if not path.resolve().is_relative_to(root) or not stat.S_ISREG(info.st_mode):
            return None
        return path.read_bytes()
    except (OSError, ValueError):
        return None


def _guide_file(root, name):
    raw = guide_bytes(root, name)
    if raw is None:
        return None
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeError:
        return None
    if any(line.strip() == '<!-- local-only -->' for line in text.splitlines()):
        return None
    return raw


def _authored_links(text, *, keep_index_marker=False):
    _, prose, _ = next(_markdown_sections((text,)))
    return _NON_LINK_MARKUP.sub(
        lambda match: _INDEX_MARKER if keep_index_marker and match[0] == _INDEX_MARKER
        else ' ' + '\n' * match[0].count('\n'), prose)


def registered_guide_files(root):
    skill = (root / 'SKILL.md').read_bytes()
    skill_text = skill.decode('utf-8-sig')
    guides = {}
    for name in sorted(set(_SKILL_LINK.findall(skill_text))):
        raw = _guide_file(root, name)
        if raw is not None:
            guides[name] = raw

    prose = _authored_links(skill_text, keep_index_marker=True)
    index_names = {name for line in prose.splitlines() if _INDEX_MARKER in line
                   for name in _SKILL_LINK.findall(line) if name.startswith('references/')}
    if not index_names:
        return guides

    # 发行清单存在时，索引授权与二级原文都须匹配该发行的已发布字节。
    manifest_name = 'RELEASE-MANIFEST.json'
    published_files = None
    try:
        (root / manifest_name).lstat()
        manifest = json.loads(guide_bytes(root, manifest_name))
        if manifest['schema'] != 'dst-complete-release/1' or not isinstance(manifest['files'], dict):
            return guides
        published_files = manifest['files']
    except FileNotFoundError:
        pass
    except (OSError, ValueError, KeyError, TypeError):
        return guides

    def published(name, raw):
        if published_files is None:
            return True
        entry = published_files.get(name)
        return (isinstance(entry, dict) and entry.get('bytes') == len(raw)
                and entry.get('sha256') == hashlib.sha256(raw).hexdigest())

    if not published('SKILL.md', skill):
        return guides
    for index in sorted(index_names & guides.keys()):
        if not published(index, guides[index]):
            continue
        prose = _authored_links(guides[index].decode('utf-8-sig'))
        for sibling in sorted(set(_SIBLING_LINK.findall(prose))):
            # 只读取显式登记的索引同目录成员，正文中的交叉引用不会递归扩展权限。
            name = (PurePosixPath(index).parent / sibling).as_posix()
            if name not in guides:
                raw = _guide_file(root, name)
                if raw is not None and published(name, raw):
                    guides[name] = raw
    return guides


def _markdown_sections(sections):
    # 保留原有段落切分与指针。围栏状态须跨过空行及段落边界。
    stack = []
    fence = ''
    for paragraph in sections:
        headings = tuple(stack)
        prose = []
        body = []
        for line in paragraph.splitlines():
            marker = _FENCE.fullmatch(line)
            if fence:
                if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                    fence = ''
                elif line.strip():
                    body.append(line)
                continue
            if marker and (marker[1][0] == '~' or '`' not in marker[2]):
                fence = marker[1]
                continue
            heading = _HEADING.fullmatch(line)
            if heading:
                depth = len(heading[1])
                while stack and stack[-1][0] >= depth:
                    stack.pop()
                stack.append((depth, line.strip()))
                if not body:
                    headings = tuple(stack)
            elif line.strip():
                prose.append(line.strip())
                body.append(line)
        yield tuple(title for _, title in headings), '\n'.join(prose), '\n'.join(body)


def _topic_headings(headings):
    return headings[1:] if headings and headings[0].split(maxsplit=1)[0] == '#' else headings


def _section_role(headings):
    # 第一层通常是文档标题。更具体的子标题可覆盖外层的验收或验证角色。
    for heading in reversed(_topic_headings(headings)):
        if _RESULT_HEADING.search(heading) and not _LIMIT.search(heading):
            return 'reported_results'
        for pattern, role in ((_SCOPE_HEADING, 'scope'), (_CHECK_HEADING, 'validation'),
                              (_PLAN_HEADING, 'acceptance_procedure')):
            if pattern.search(heading):
                return role
    return 'guide_text'


def _sentences(prose):
    return [part.strip() for part in re.split(r'\n|(?<=[。！？])|(?<=\.) (?=[A-Z])', prose) if part.strip()]


def _reported_check(sentences, role):
    for index, sentence in enumerate(sentences):
        observed = _REPORTED.search(sentence) or role == 'reported_results' and _DATED_RUN.search(sentence)
        if observed and not _LIMIT.search(sentence):
            following = sentences[index + 1:index + 2]
            # 夹具、端别等限制若紧接着运行结果，应一并引用。
            return [sentence] + [part for part in following if _TEST_CONDITION.search(part)]
    return []


def _shared_verification_heading(heading):
    title = re.sub(r'\s+#+$', '', heading.lstrip('#').strip())
    return _SHARED_VERIFICATION_HEADING.fullmatch(title) is not None


def fit_guide_context(context, maximum):
    if size(context) <= maximum:
        return context
    original_notes = context['verification_notes']
    notes = [{key: value for key, value in note.items() if key != 'quotes'} | {'quotes_omitted': True}
             for note in original_notes]
    compact = context | {'verification_notes': notes}
    if size(compact) > maximum:
        return None
    for index, note in enumerate(original_notes):
        reference = notes[index]
        notes[index] = note
        if size(compact) > maximum:
            notes[index] = reference
            # 放不下明确的待验说明时，同时保留其余证据的指针，避免只引用通过结论。
            if note['kind'] == 'verification_limit':
                break
    return compact


class GuideContext:
    def __init__(self, sections):
        self.sections = []
        self.body_candidates = []
        for index, (headings, prose, body) in enumerate(_markdown_sections(sections)):
            role = _section_role(headings)
            sentences = _sentences(prose)
            limit = next((text for text in sentences if _LIMIT.search(text)), None)
            report = _reported_check(sentences, role) if role in ('reported_results', 'validation') else []
            scope = next((text for text in sentences if _SCOPE.search(text)), None) if role == 'scope' else None
            self.sections.append((headings, role, limit, report, scope))
            body_terms = tokens(body)
            if body_terms:
                self.body_candidates.append((index, body_terms, tokens(' '.join(_topic_headings(headings)))))

    def body_pointers(self, terms):
        # 标题词用于找同一分支的正文。文档总标题不为任何具体分支加分。
        ranked = []
        for index, body_terms, heading_terms in self.body_candidates:
            body_matches = terms & body_terms
            heading_matches = terms & heading_terms
            ranked.append((-len(body_matches | heading_matches), -len(heading_matches), -len(body_matches), index))
        ranked.sort()
        if not ranked:
            return []
        best_relevance, best_heading_match, _, _ = ranked[0]
        # 替代段落也应有匹配。标题参与首选定位时，保留具备标题匹配的分支。
        return [f'/sections/{index}' for relevance, heading_match, _, index in ranked
                if (not best_relevance or relevance < 0) and (not best_heading_match or heading_match < 0)]

    def for_pointer(self, pointer):
        index = int(pointer.removeprefix('/sections/'))
        headings, role, _, _, _ = self.sections[index]

        def common_depth(other_headings):
            common = 0
            for left, right in zip(headings, other_headings):
                if left != right:
                    break
                common += 1
            return common

        # 跨分支只读取共用验证标题。带机制或场景名称的验证由各自分支持有。
        nearby = []
        for source, section in enumerate(self.sections):
            source_headings = section[0]
            common = common_depth(source_headings)
            if common == len(source_headings) or (
                    len(source_headings) == common + 1 and _shared_verification_heading(source_headings[-1])):
                nearby.append((-common, abs(index - source), source, section))
        nearby.sort()
        notes = []
        for kind, field in (('verification_limit', 2), ('reported_check', 3), ('scope', 4)):
            for _, _, source, section in nearby:
                excerpt = section[field]
                if not excerpt:
                    continue
                if source != index:
                    # 指针仍指向未经截断的原文。引用整句并独立注明验证段落的标题。
                    note = {'kind': kind, 'pointer': f'/sections/{source}',
                            'quotes': excerpt if isinstance(excerpt, list) else [excerpt]}
                    if section[0] != headings and section[0]:
                        note['heading'] = section[0][-1]
                    notes.append(note)
                break
        return {'headings': list(headings), 'section_role': role, 'verification_notes': notes}
