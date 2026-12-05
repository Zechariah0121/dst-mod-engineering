# Skill 与知识库接入

`v2026.12.05.8` 的 Skill、文件阅读和 MCP 共用唯一 `knowledge/`，共 310 条登记记录和 77 篇可检索指南。Skill 按工程问题选专题，目录与服务负责定位知识。从完整功能找入口时，先读[开发任务地图](../references/task-map.md)中相应任务的已有合同、局部边界、项目依赖和下一步验证。

## 按文件读取

从 `knowledge/CATALOG.json` 找四族登记记录，再按 `file`（相对 knowledge 根）与 JSON `pointer` 读正文。指南按 Skill 专题表与工程案例索引打开 Markdown；其 `guide:` ID 由服务从入口登记。报告实际读取的 ID 或指南路径及证据范围。

也可在包根使用简短命令，先找记录，再读具体正文或合同原子。

```text
python -B -X utf8 run_kb.py find "装备 耗能" --limit 5
python -B -X utf8 run_kb.py review EXP-GEAR-001
python -B -X utf8 run_kb.py review EXP-GEAR-001 --pointer /api_contracts/2 --max-bytes 24000
```

指定包时，从其根目录或通过 `run_kb.py` 的绝对路径执行。这些命令读取包内材料，无需游戏源码。若回执给出 `continuation`，使用其中的 ID、cursor、max_bytes、非空 pointer 和显式 view。

| 知识范围 | 文件入口 |
|---|---|
| 64 条基础 | `knowledge/data/entries.json` |
| 13 条 Native AI | `knowledge/data/native001/canonical-native001-ai-knowledge.json` |
| 110 条 Native Core | `knowledge/data/nativecore/native-core.json` |
| 123 条机制研究 | 由 `knowledge/FAMILY-REGISTRY.json` 的 native_mechanism 登记定位 |

正文的类型、Scope、版本、更正与状态和事实一起读取。Coding 投影、Reviewer 研究及预算统一按[检索策略](../references/kb-retrieval.md)执行，文件读取采用同一准入规则。

机制研究族共有 438 项 `api_contracts`。这一数量按登记记录内的合同项计数，全库 API 盘点和源码覆盖率仍需独立确定。

## 通过 MCP 读取

接入客户端后核对实际发行身份。指定包的身份与连接不符或回执缺少身份时，直接运行该包。 [安装说明](install-and-use.md)默认 `auto` 无需源码，提供 11 个工具，统一自然问题、ID、API 和指南导航；显式 `catalog` 保留旧 `search_catalog` / `read_public_entry` 两工具。`full` 启动仍要求完整来源准备，但默认发现和正文也走公共入口。来源准备属于显式维护，不能作为普通查库的前置步骤。

默认公共入口支持统一审阅。按 ID 调用 `get_entry(id=..., projection="reviewer", purpose="review")`，按 API 调用 `lookup_api(symbol=..., projection="reviewer", family="all")`，查看 `results[].followup.kind`，再执行 `results[].followup` 给出的工具与参数。源码定位对象需与相应 claim 或源码调用方一起判断行为。调用方无需先选择知识族或查底层登记文件。默认 `projection` 为 reviewer；显式 `projection="coding"`、source_epoch 或证据展开仍沿用原来源与准入守卫，HOLD 不因公开可读而解除。

```text
python -B -X utf8 run_kb.py review EXP-FISH-001
python -B -X utf8 run_kb.py review --api "Moisture:ForceDry" --max-bytes 24000
python -B -X utf8 run_kb.py review EXP-FISH-001 --pointer /api_contracts/2 --max-bytes 64000
```

读 `objects[].value`、`complete`、`whole_value_delivered`、`source_input_assessment` 和可能的 `withheld_reason`。公共正文及 Scope 共用响应预算。MCP 原样执行 `continuation.tool/arguments`。CLI 可用下面的调用复现低预算续读。

```text
python -B -X utf8 run_kb.py review EXP-FISH-001 --max-bytes 3500
python -B -X utf8 run_kb.py review EXP-FISH-001 --cursor "<回执游标>" --max-bytes 64000
```

第二条的预算取回执实际 `max_bytes`，回执有非空 pointer 或显式 view 时同样传其原值。可以直接用 pointer 选择完整 owner。达到 64000 字节仍无法交付时，转为文件阅读。 [四族完整对象审阅](../references/kb-retrieval.md#四族完整对象审阅)

`find`、`review ID`、`review --api` 和兼容的 `read ID` 均可读取公共知识。正文变更或错用游标会报错。765779 来源输入产生的独立快照为 `PARTIAL`。逐条检查状态与受影响 ID 见[证据快照](evidence-snapshots.md)和 [765779 适配记录](version-765779.md)。已有完整缓存按自己的来源身份使用，未核对项保留未知。知识目录自带的 `knowledge/README.md` 保留早期 762172 导出说明，当前数量与目标版本以本页及发行清单为准。

源码身份、逐引用匹配和缺口处理集中见[源码维护](source-compatibility.md)。普通使用只读知识；维护正文须有明确任务授权。

## 工程参考

[复杂 Mod 架构](../references/complex-mod-architecture.md)连接模块职责，[动作接入](../references/action-lifecycle-architecture.md)贯穿输入到退出；[工程案例索引](../references/lulu-case-index.md)提供条件化反例与验证线索，LULU 编号属于文稿导航，不传给 MCP。

[阶段 8](phase8-lifecycle-persistence.md)介绍事件、任务和恢复，[阶段 9](phase9-action-closure.md)介绍实体移除与动作执行；[阶段 10](phase10-recovery-delivery.md)补充重复恢复和测试清理；[阶段 11](phase11-native-expansion.md)扩展五类常用原版机制；[阶段 12](phase12-practical-native.md)补充 UI、生物 AI、农作与船体开发；[阶段 13](phase13-practical-expansion.md)扩展装备、投射物、建筑、巢穴、世界事件与海钓，并补充渐进读取、效果恢复和优化指南；[阶段 14](phase14-usage-retrieval.md)整理任务地图、简短读取入口与检索开销。

[统一读取与四条有限功能链](phase15-unified-chains.md)介绍 ID/API 审阅入口、完整对象续读，以及主动技能、装备效果、可部署建筑和阶段生物的具名有限链。
