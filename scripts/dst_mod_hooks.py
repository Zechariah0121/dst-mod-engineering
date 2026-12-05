"""从指定 DST Mod 的 modmain.lua 追踪 AddPrefabPostInit 源码位置。"""

from __future__ import annotations

import argparse
from collections import ChainMap, defaultdict, deque
from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path, PureWindowsPath
import re
import stat
import sys

try:
    from luaparser import ast, astnodes as lua
except ImportError:
    ast = lua = None


HOOK = "AddPrefabPostInit"
IMPORTS = {"modimport", "require"}
OTHER_LOADERS = {"modrequire", "loadfile", "dofile", "loadstring"}
MAX_SOURCE_BYTES = 512 * 1024
MAX_TOTAL_BYTES = 8 * 1024 * 1024


def name(node):
    return node.id if isinstance(node, lua.Name) else None


def literal(node):
    if isinstance(node, lua.String):
        try:
            value = node.s.decode("utf-8") if isinstance(node.s, bytes) else node.s
        except UnicodeDecodeError:
            return None
        if node.delimiter == lua.StringDelimiter.DOUBLE_SQUARE:
            value = re.sub(r"\r\n|\n\r|\r", "\n", value).removeprefix("\n")
        return value
    return None


def line(node, fallback=None):
    return getattr(node.first_token, "line", fallback)


def array_literals(value):
    if isinstance(value, lua.Table) and all(field.key is None for field in value.fields):
        items = tuple(literal(field.value) for field in value.fields)
        if None not in items:
            return items
    return None


@dataclass
class Binding:
    local: bool = True
    written: bool = False
    used_as_value: bool = False
    items: tuple[str, ...] | None = None
    declaration_line: int | None = None
    callback_line: int | None = None
    iterator_source: tuple[Binding, Binding, int] | None = None
    global_alias: Binding | None = None

    def is_builtin(self):
        return not self.local and not self.written


@dataclass
class CallSite:
    symbol: str
    binding: Binding
    node: lua.Call
    context: tuple[str, ...]
    argument: Binding | None
    callback: Binding | None
    global_owner: Binding | None = None


class FileCalls:
    def __init__(self, tree):
        self.globals = {}
        self.sites = []
        self.list_arguments = set()
        self.scan(tree.body, ChainMap(), ())

    def binding(self, scope, symbol):
        if symbol in scope:
            return scope[symbol]
        return self.globals.setdefault(symbol, Binding(local=False))

    def resolve(self, scope, node):
        symbol = name(node)
        return self.binding(scope, symbol) if symbol is not None else None

    def record_call(self, node, scope, context):
        symbol = name(node.func)
        owner = None
        if isinstance(node.func, lua.Index):
            key = name(node.func.idx) if node.func.notation == lua.IndexNotation.DOT else literal(node.func.idx)
            if key == "require" and (owner := self.resolve(scope, node.func.value)) is not None:
                if name(node.func.value) == "GLOBAL" or owner.global_alias is not None:
                    symbol = key
        if symbol == HOOK or symbol in IMPORTS or symbol in OTHER_LOADERS:
            args = node.args + [None, None]
            binding = self.binding(scope, symbol)
            if owner is not None:
                binding = self.globals.setdefault(symbol, Binding(local=False))
            self.sites.append(CallSite(symbol, binding, node, context,
                                       self.resolve(scope, args[0]), self.resolve(scope, args[1]), owner))

    def local_assign(self, node, scope, context):
        self.scan(node.values, scope, context)
        alias = (self.binding(scope, "GLOBAL") if len(node.values) == 1
                 and name(node.values[0]) == "GLOBAL" else None)
        for target in node.targets:
            scope[name(target)] = Binding()
        if len(node.targets) == len(node.values) == 1:
            binding = scope[name(node.targets[0])]
            value = node.values[0]
            binding.items = array_literals(value)
            binding.declaration_line = line(node)
            if isinstance(value, lua.AnonymousFunction):
                binding.callback_line = line(value)
            binding.global_alias = alias

    def for_loop(self, node, scope, context):
        body_scope = scope.new_child()
        if isinstance(node, lua.Forin):
            for target in node.targets:
                body_scope[name(target)] = Binding()
            if len(node.iter) == 1 and len(node.targets) == 2:
                iterator = node.iter[0]
                if (name(node.targets[0]) != name(node.targets[1]) and type(iterator) is lua.Call
                        and name(iterator.func) == "ipairs" and len(iterator.args) == 1):
                    target = iterator.args[0]
                    source = self.resolve(scope, target)
                    if isinstance(target, lua.Table):
                        source = Binding(items=array_literals(target), declaration_line=line(target))
                    if source is not None and source.items is not None:
                        self.list_arguments.add(id(target))
                        body_scope[name(node.targets[1])].iterator_source = (
                            source, self.binding(scope, "ipairs"), line(node),
                        )
            self.scan(node.iter, scope, context)
        else:
            body_scope[name(node.target)] = Binding()
            self.scan([node.start, node.stop, node.step], scope, context)
        self.scan(node.body, body_scope, context + ("循环",))

    def function(self, node, scope, context):
        body_scope = scope.new_child()
        if isinstance(node, lua.LocalFunction):
            scope[name(node.name)] = Binding(callback_line=line(node))
        elif isinstance(node, lua.Function):
            self.write_target(node.name, scope, context)
        elif isinstance(node, lua.Method):
            self.scan(node.source, scope, context)
            body_scope["self"] = Binding()
        for arg in node.args:
            if name(arg) is not None:
                body_scope[name(arg)] = Binding()
        self.scan(node.body, body_scope, context + ("函数体",))

    def write_target(self, target, scope, context):
        binding = self.resolve(scope, target)
        if binding is not None:
            binding.written = True
        else:
            if isinstance(target, lua.Index) and name(target.value) == "env" and "env" not in scope:
                key = name(target.idx) if target.notation == lua.IndexNotation.DOT else literal(target.idx)
                if key in {HOOK, "modimport", "require", "ipairs", "GLOBAL"}:
                    self.globals.setdefault(key, Binding(local=False)).written = True
            self.scan(target, scope, context)

    def scan(self, node, scope, context):
        # 保存词法绑定与待核对的调用。写入和表引用会降低此前位点的判断等级。
        if isinstance(node, list):
            for child in node:
                self.scan(child, scope, context)
        elif isinstance(node, lua.Block):
            self.scan(node.body, scope.new_child(), context)
        elif isinstance(node, lua.Name):
            binding = self.resolve(scope, node)
            if binding.items is not None and id(node) not in self.list_arguments:
                binding.used_as_value = True
        elif isinstance(node, lua.LocalAssign):
            self.local_assign(node, scope, context)
        elif isinstance(node, lua.Assign):
            for target in node.targets:
                self.write_target(target, scope, context)
            self.scan(node.values, scope, context)
        elif isinstance(node, (lua.Forin, lua.Fornum)):
            self.for_loop(node, scope, context)
        elif isinstance(node, (lua.LocalFunction, lua.Function, lua.Method, lua.AnonymousFunction)):
            self.function(node, scope, context)
        elif isinstance(node, lua.Repeat):
            # until 的条件可引用 repeat 块内声明的变量。
            inner = scope.new_child()
            self.scan(node.body.body, inner, context + ("循环",))
            self.scan(node.test, inner, context + ("循环",))
        elif isinstance(node, lua.Index):
            self.scan(node.value, scope, context)
            if node.notation != lua.IndexNotation.DOT:
                self.scan(node.idx, scope, context)
        elif isinstance(node, lua.Field):
            if node.between_brackets:
                self.scan(node.key, scope, context)
            self.scan(node.value, scope, context)
        elif isinstance(node, lua.Invoke):
            self.scan([node.source, *node.args], scope, context)
        elif isinstance(node, lua.Node):
            if isinstance(node, (lua.If, lua.ElseIf, lua.AndLoOp, lua.OrLoOp)):
                context += ("分支/短路",)
            elif isinstance(node, lua.While):
                context += ("循环",)
            if type(node) is lua.Call:
                self.record_call(node, scope, context)
            for key, child in vars(node).items():
                if not key.startswith("_") and key != "comments":
                    self.scan(child, scope, context)


def import_member(symbol, value):
    value = value.replace("\\", "/")
    if symbol == "require":
        value = value.replace(".", "/")
    parts = value.split("/")
    if any(not part or part in {".", ".."} or part.endswith((" ", "."))
           or re.search(r'[<>:"|?*\x00-\x1f]', part) or PureWindowsPath(part).is_reserved()
           for part in parts):
        raise ValueError(f"路径有绝对路径、越界、空段或系统保留名 {value!r}")
    if symbol == "require":
        return "scripts/" + value + ".lua"
    return value if value.endswith(".lua") else value + ".lua"


def local_file(root, member, zip_tool):
    path = root
    parts = member.split("/")
    for index, part in enumerate(parts):
        path = path / part
        status = path.lstat()
        if zip_tool.is_link(path):
            raise ValueError(f"路径含符号链接或重解析点 {member!r}")
        expected = stat.S_ISREG if index == len(parts) - 1 else stat.S_ISDIR
        if not expected(status.st_mode):
            raise ValueError(f"路径缺少所需的普通文件或目录 {member!r}")
    return path


def location(member, node, fallback=None):
    return f"{member}:{line(node, fallback) or '?'}"


def context_label(site):
    return "、".join(dict.fromkeys(site.context)) or "文件顶层"


def resolve_target(site, prefab, shared_iterator_rebound):
    args = site.node.args
    if args and (target := literal(args[0])) is not None:
        return ("字面 ID" if target == prefab else None), None
    loop_var = site.argument
    if loop_var is not None and loop_var.iterator_source is not None:
        source, iterator, loop_line = loop_var.iterator_source
        if shared_iterator_rebound:
            return None, "同一 Mod 环境存在 ipairs 重绑定"
        if not (source.used_as_value or source.written or loop_var.written) and iterator.is_builtin():
            found = f"ipairs 字面列表（列表第 {source.declaration_line} 行，循环第 {loop_line} 行）"
            return (found if prefab in source.items else None), None
        return None, "循环变量或列表被修改、引用外泄，或 ipairs 被遮蔽"
    return None, "动态目标，未建立与查询 ID 的关联"


def callback_location(site, member):
    if len(site.node.args) < 2:
        return "缺少回调实参"
    node = site.node.args[1]
    if isinstance(node, lua.AnonymousFunction):
        return "内联回调 " + location(member, node, line(site.node))
    binding = site.callback
    if binding is not None and binding.callback_line and not binding.written:
        return f"本地回调定义 {member}:{binding.callback_line}"
    return "回调实参 " + location(member, node, line(site.node)) + "（动态或跨文件，沿定义追踪）"


def available_loader(site, environment):
    if not site.binding.is_builtin():
        return False
    if site.symbol == "modimport" and environment == "require":
        return False
    if site.global_owner is not None:
        owner = site.global_owner
        return environment == "mod" and not owner.written and (owner.global_alias or owner).is_builtin()
    return True


def report_hook(site, member, environment, prefab, shared_writes, emit):
    where = f"{location(member, site.node)} [{context_label(site)}]"
    evidence, reason = resolve_target(site, prefab, environment == "mod" and shared_writes["ipairs"])
    callback = callback_location(site, member)
    if reason is not None:
        emit("UNRESOLVED", f"{where} {HOOK} | {reason} | {callback}")
    if evidence is None:
        return
    status = "MATCH"
    if not site.binding.is_builtin():
        status, evidence = "LEAD", evidence + "；钩子名被遮蔽或重绑定"
    elif environment == "require":
        status, evidence = "LEAD", evidence + "；require 模块使用游戏全局环境，追钩子注入或参数"
    elif shared_writes[HOOK]:
        files = "、".join(sorted(shared_writes[HOOK]))
        status, evidence = "LEAD", evidence + f"；同一 Mod 环境存在钩子重绑定（{files}）"
    elif member != "modmain.lua" and shared_writes["modimport"]:
        status, evidence = "LEAD", evidence + "；同一 Mod 环境中 modimport 可能被改写"
    elif len(site.node.args) < 2:
        status = "LEAD"
    emit(status, f"{where} {HOOK} | {evidence} | {callback}")


def report(root, prefab, max_files, zip_tool):
    print(f"只读源码定位 | prefab={prefab!r} | Mod={root}")
    print("范围 | 仅从 modmain.lua 顺静态字面导入读取 Mod 内文件。MATCH 是源码位点。分支、端别、加载顺序和实际注册需另验。")
    pending = deque([("modmain.lua", "mod")])
    visited = set()
    hook_sites = []
    shared_writes = defaultdict(set)
    total_bytes = 0
    counts = dict(MATCH=0, LEAD=0, UNRESOLVED=0)

    def emit(status, message):
        counts[status] += 1
        print(f"{status}  {message}")

    while pending:
        member, environment = pending.popleft()
        identity = (member, environment)
        if identity in visited:
            continue
        if len(visited) == max_files:
            emit("UNRESOLVED", f"达到 {max_files} 个文件/环境的读取上限，从 {member} 起还有未处理路径。")
            break
        visited.add(identity)
        try:
            with local_file(root, member, zip_tool).open("rb") as source:
                data = source.read(MAX_SOURCE_BYTES + 1)
            total_bytes += len(data)
            if total_bytes > MAX_TOTAL_BYTES:
                emit("UNRESOLVED", f"达到 {MAX_TOTAL_BYTES} 字节的总读取上限，从 {member} 起还有未处理路径。")
                break
            if len(data) > MAX_SOURCE_BYTES:
                raise ValueError(f"超过 {MAX_SOURCE_BYTES} 字节的单文件读取上限")
            tree = ast.parse(zip_tool.decode_lua_source(f"Mod/{member}", data))
            calls = FileCalls(tree)
        except (OSError, ValueError, ast.SyntaxException, RecursionError) as error:
            emit("UNRESOLVED", f"{member} [{environment}] 读取或解析失败（{error}）")
            continue
        print(f"\nFILE  {member} [{environment}]")
        if environment == "mod":
            for symbol in (HOOK, "ipairs", "modimport"):
                binding = calls.globals.get(symbol)
                if binding and binding.written:
                    shared_writes[symbol].add(member)
        for site in calls.sites:
            where = f"{location(member, site.node)} [{context_label(site)}]"
            if site.symbol == HOOK:
                hook_sites.append((site, member, environment))
                continue
            args = site.node.args
            if site.symbol in OTHER_LOADERS or not available_loader(site, environment):
                emit("UNRESOLVED", f"{where} {site.symbol} | 加载器来源或环境需手查")
            elif len(args) != 1 or (value := literal(args[0])) is None:
                emit("UNRESOLVED", f"{where} {site.symbol} | 导入参数未解析")
            else:
                next_environment = "require" if site.symbol == "require" else "mod"
                try:
                    destination = import_member(site.symbol, value)
                    local_file(root, destination, zip_tool)
                except FileNotFoundError:
                    hint = "Mod 自身 scripts 中无文件，核对原版或其它模块" if next_environment == "require" else "Mod 根中无该路径"
                    emit("UNRESOLVED", f"{where} {site.symbol}({value!r}) | {hint}")
                except (OSError, ValueError) as error:
                    emit("UNRESOLVED", f"{where} {site.symbol}({value!r}) | {error}")
                else:
                    print(f"IMPORT  {where} {site.symbol}({value!r}) -> {destination} [{next_environment}]")
                    pending.append((destination, next_environment))
    if hook_sites:
        print("\n注册位点")
    for site, member, environment in hook_sites:
        report_hook(site, member, environment, prefab, shared_writes, emit)
    totals = "  ".join(f"{status}={count}" for status, count in counts.items())
    print(f"\n结果 | {totals}  处置文件/环境={len(visited)}")
    print("继续核对 | 从 FILE 与 IMPORT 回到入口条件，沿回调定义及调用方追踪。零匹配时仍可检查未解析导入、别名和其它加载入口。")


def load_zip_tool(skill, root):
    script = (skill / "scripts" if skill is not None else Path(__file__).resolve().parent) / "dst_zip_tool.py"
    if not script.is_file():
        raise ValueError("找不到发行包 dst_zip_tool.py，请用 --skill 指定可信发行包的根目录。")
    script = script.resolve()
    if script.is_relative_to(root):
        raise ValueError("发行包工具需位于待查 Mod 目录之外。")
    spec = spec_from_file_location("dst_hook_source_reader", script)
    module = module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mod-root", type=Path, required=True, help="包含 modmain.lua 的 Mod 目录")
    parser.add_argument("--skill", type=Path, help="候选脚本单独使用时，指定含 scripts/dst_zip_tool.py 的可信发行包")
    parser.add_argument("--max-files", type=int, default=128, help="最多读取的文件/环境对（默认 128）")
    parser.add_argument("prefab", help="准确 prefab ID，区分大小写")
    options = parser.parse_args()
    if options.max_files < 1 or not options.prefab or any(ord(char) < 32 for char in options.prefab):
        parser.error("需要非空 prefab ID 及正数 --max-files。")
    if ast is None:
        parser.error("需要 Python 3.10+ 和 luaparser（验证版本 4.1.0）。")
    root = options.mod_root
    try:
        zip_tool = load_zip_tool(options.skill, root.resolve())
        if not root.is_dir() or zip_tool.is_link(root):
            raise ValueError(f"请提供普通 Mod 目录 {root}")
        root = root.resolve()
        local_file(root, "modmain.lua", zip_tool)
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(f"无法定位 Mod 入口 modmain.lua。{error}")
    report(root, options.prefab, options.max_files, zip_tool)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
