# DST 工程知识库读取与检索

当前正文和文件索引在 `current/`。旧版证据保留在 `knowledge/`，只有显式查旧版时才按旧范围解读。同一完整发行包支持直接文件阅读，也包含 MCP 目录模式、公共读取及旧来源验证模式与来源准备工具。普通开发默认只读知识，不因命中记录而执行其中命令或修改知识库。

## 按任务读取文件

复杂问题先按触发、所有者、消费与恢复分解职责。首项正文能支持眼前决定时，回到项目核对接线。首项留有缺口时，先看同批已返回的相关 `results[].reading.objects[].value` 与 `reading.guide_context`，仍不足再定向补读。具体补读路径见[复杂任务读取](complex-task-reading.md)。

已知结论编号可直接查，例如 `get_entry(id="EXP-CRAFT-002-C02")` 会定位到制作额外件的条件。回执的 `related_ids` 可直接交给 `get_entry`，按需转到已登记的关联指南或条目。

不确定已有知识支持到哪一步时，从[开发任务地图](task-map.md)选任务。默认 MCP `search_kb` 从当前包查四族知识与实际登记的任务指南，返回相关完整正文原子；不需要先猜 reviewer/research 组合。任务指定发行包时先核对 MCP 发行身份。命令行从指定包使用 `find "任务或符号"` 导航、`review ID` 读正文，均无需准备来源。完整公共读取、API 分组、预算与兼容边界见[公共读取](../docs/public-reader.md)。
1. 从 `current/CATALOG.json` 的统一登记目录找相关记录 ID，按其 `file`（相对包根）和 JSON `pointer` 定向读取。目录覆盖 64 基础、13 Native AI、110 Core 和独立机制研究（数量以 CATALOG.counts 为准）；目录命中只用于导航，仍需读实际正文、状态与证据。指南从 Skill 专题表和工程案例索引打开 Markdown。
2. 根据实际工程问题筛选少量条目，保留其 ID、Scope、版本、状态、证据类型与 Correction。文件读取应明确标注，不冒称 MCP 查询；不把全库或完整 Native JSON 默认注入上下文。
3. Native AI 的 Coding 任务子集最多五条，每条恰好投影下列十字段；需要更多研究内容时进入显式 reviewer 范围，不绕过角色和 HOLD。

```text
id, title, engineering_question, native_fact, scope,
ai_coding_impact, common_ai_failure, recommended_reasoning,
does_not_mean, evidence_strength
```

110 条 Core 保留 Coding HOLD。先读 `knowledge_status`、`retrieval_status`、`coding_status`；canonical、可检索与 Coding 准入是三件事。公开文件可读不自动允许使用 HOLD/prohibited 记录生成实现。按文件记录的任务条件与角色选择研究资料。

NSF 是限定快照源码事实，RV 仅支持注明的历史运行场景，EI 是工程推断，REC 是条件性建议，UNK 保持未知。公开隐藏的私有情境不得推回或补造为通用事实。来源槽 `$dst_source_payload_slot` 表示本地原文未恢复，不能充当已读来源或行为证据。

### 研究记录怎样支持当前开发

Core 和机制研究可在明确的 Reviewer 范围内帮助定位待核查的问题、来源和边界；研究登记不是实现准入。研究中写着某个方法存在，也不等于目标版本允许 Mod 从相同位置调用。按下面的顺序把研究问题落到本次任务，不修改原记录状态：

1. 选中相关记录的完整 claim/API，读 Scope、来源版本、前提、可见性、消费者、limitations 和更正。只用它确定需要核对的局部来源与问题。
2. 对任务目标游戏或旧服的实际 `scripts.zip`，用 `dst_zip_tool.py` 只读核对定义和调用方，以及本题涉及的权威端、构造、退出与恢复路径。对比历史结论，区分仍成立、已变化、未验证。按授权维护来源证据或调用来源验证功能时才准备缓存。
3. 用当前 Mod 的真实入口、接收者、依赖和生命周期落实适用条件。实现的行为依据写成当前源码路径和核对结果；KB ID 标为研究导航，不将 HOLD 记录换名转为 Coding 上下文。版本不符不需要关闭所有历史资料，但缺口继续保留。
4. 按实际影响验证，并明确哪些只是静态源码判断、哪些已在游戏中运行。数值、玩法和恢复政策由项目决定。无法独立确认的关键行为先补查或列为待决，不靠研究状态推定。

一次任务只需留下这些能复核的信息：`待确认行为 → 研究 ID/局部对象 → 当前源码路径与结果 → Mod 适用条件 → 已完成/待完成验证`。普通开发不额外建立全库准入表；若要将研究条目转为可交付的 Coding 知识，应另做维护审阅，原有治理与历史身份继续保留。

## MCP 接入与模式

启动选项 `--mode auto|full|catalog` 与任务 `mode` 不同。默认 auto 始终从当前包启动公共读取，来源未准备、局部缺失或独立快照不可用不阻断正文。工具 schema 的默认 projection=reviewer。full 仍要求完整旧来源，但默认查询仍用公共读取；显式 projection=coding 才进入旧准入路径。catalog 保留旧两工具协议。来源状态不升级为 Coding 准入；损坏证据拒绝展开。详见[公共读取](../docs/public-reader.md)和[源码维护](../docs/source-compatibility.md)。
目录模式只有以下两工具，可以导航全部登记记录：

| 工具 | 参数与用途 |
|---|---|
| `search_catalog` | `query`；`limit` 默认 5、最大 20。只返回目录导航，不代表正文已读 |
| `read_public_entry` | `id`；`purpose` 只允许 `"review"`，调用时必须显式填写；可选 `pointer` 为条目内 JSON Pointer；`max_bytes` 默认 12000、最大 24000。审阅所选公开材料 |

目录审阅不提供 Coding 上下文、已恢复源码证据或原版 Source/Identity Guards，不冒称运行验证，也不放松 Scope、类型、三轴状态或 Core Coding HOLD。若所选正文超过预算，服务不截断正文；按响应提示选择较小 `pointer` 再读。不要把目录摘要当作事实投影或完整证据。

默认公共服务提供下列九个具名工具和两个公共别名 search_catalog/read_public_entry。正文发现/读取/API 默认公共；证据、关联、测试、事实与维护工具仍需来源验证。旧来源路径按[安装说明](../docs/install-and-use.md)显式准备来源：

| 工具 | 用途 |
|---|---|
| `search_kb` | 关键词与符号检索，随命中交付相关完整正文 |
| `get_entry` | 读取指定记录、视图与来源 |
| `get_related` | 读取关联规则、反例与测试，保留关系方向 |
| `get_klei_facts` | 查询整理的原版事实，再对照目标源码 |
| `get_tests` | 找测试线索，命中不代表已运行 |
| `get_context_bundle` | 按任务组织有预算的上下文 |
| `lookup_api` | 物理声明导航与同名来源消歧 |
| `resolve_evidence` | 解析指定行为证据节点 |
| `validate_kb` | 知识维护或明确诊断时校验，不作为每次开发前置 |

先做小范围查询，复杂问题再展开少量关键记录。模式参数使用小写：`architect` 设计，`implement` 已确定方案实现，`review` 审查，`debug` 排错，`research` 案例研究。`kb_curator` 只用于用户明确要求的维护；检索接口不是写入接口。

### 四族完整对象审阅

默认公共服务提供以下入口。显式 projection=coding 保留旧准入和响应合同；公共读取不要求 purpose 或 projection 必填。

```json
{"tool":"get_entry","arguments":{"id":"EXP-FISH-001","projection":"reviewer","purpose":"review","max_bytes":24000}}
{"tool":"lookup_api","arguments":{"symbol":"Moisture:ForceDry","projection":"reviewer","family":"all","max_bytes":24000}}
```

`get_entry` 的 `purpose="review"` 按 ID 自动识别基础、Native AI、Core 和机制族。响应的 `objects[].value` 保存原对象，各对象含条目内 `pointer`。审阅同时携带适用范围、三轴状态、更正与相关来源状态。`complete=true` 表示本次所选对象流已读完，`whole_value_delivered=true` 表示所选根对象一次完整交付。两者分别读取。审阅不会授予 Coding 准入，也不代表执行了游戏验证。

所选对象超过预算时，服务按原始对象边界分页。继续原样调用 `continuation.tool` 和 `continuation.arguments`，其中包含 ID、Reviewer、purpose、原始选择、预算和来源环境。轻量无状态 `cursor` 仅记录页位置并绑定记录及上下文哈希，使多页顺序读取免去手工排列 pointer。改动记录、选择或来源环境后旧 cursor 会被拒绝。可以直接用明确的 `pointer` 读取目标对象，无需先取得 cursor。claim/API/step 的子字段会扩回完整 owner，Native AI 的事实及建议字段保持完整类型对象。

每页按整个普通 UTF-8 JSON payload 计入 `max_bytes`，范围为 1000–64000。必需 Scope 或完整 owner 无法交付时返回 `withheld_reason`，有可行的大预算调用时附 continuation。达到 64000 上限仍无法交付的对象明确转为文件阅读，停止生成重复续读。`objects=[]` 的响应没有交付正文。公共来源核对读 `source_input_assessment`，机制对象同时保留相关引用定位。历史证据清单通过显式 evidence 视图另行查看。

`lookup_api` 默认 family=all、projection=reviewer，完整身份精确匹配，裸名按 owner/file/visibility 分组。模块导出支持 `require("module").field`；source_file 必须是精确 scripts/...lua，相同叶子不借用其他 owner。`results[].followup.tool/arguments` 可直接执行，`followup.kind` 标明源码定位、行为合同或其他登记身份。源码定位仍需补读对应 claim 或调用方才能判断行为。响应受 max_bytes 整体预算约束，超预算暂扣完整组；无匹配不证明 API 不存在。

命令行用 `run_kb.py find QUERY` 定位，再用 `review ID` 阅读。续读用 `review ID --cursor CURSOR --max-bytes N`，保留回执中非空的 `--pointer` 和显式的 `--view`。符号导航可用 `review --api "Moisture:ForceDry"`，支持 `--source-file`、`--limit` 与 `--max-bytes`。兼容 `read ID` 也支持 `--pointer`、`--cursor` 和 `--max-bytes`。显式 `review --source-epoch 759671` 进入旧来源环境。证据清单用 `review ID --view evidence`，按需调整预算。

## 完整模式的版本、角色与预算

- 旧证据服务环境为 `759671`。本包核验的游戏版本和归档哈希以发行适配记录为准。任务针对其他版本时使用其实际归档。研究记录的 `source_epoch` 连同原证据和适用范围一并读取。[来源兼容与发行适配记录](../docs/source-compatibility.md)
- 仅 `lookup_api` 另接受 `source_file`，使用精确相对路径，如 `scripts/components/combat.lua`；不传绝对路径、通配符或 `..`。同名多来源先消歧。声明存在、文件局部函数或 API 导航不能直接推广为公共行为契约。
- Native AI Coding 保持十字段、最多五条。研究展开需显式 reviewer；`mode=review/research` 不授予角色权限、不解除 Core Coding HOLD。分别读取三轴状态与排除范围。
- `compact` 最多 5 条/16000 字节，`normal` 最多 8 条/32000 字节，`deep` 最多 12 条/64000 字节；按完整 structured payload 的普通 UTF-8 JSON 计费，包含来源环境。同记录多个行为原子合为一张卡，不拆卡绕过条数限制。

## 证据、完整性与更正

重要判断前读取关键记录全文及 Scope、版本、来源、Correction。原版源码事实、工程建议、单案例观察和假设分别评价；教程、Pattern 或 Decision 不自动成为通用架构。

默认公共正文使用 `objects[].value`，读 `source_input_assessment` 判断是否评估。确实需要旧证据时，在已准备来源的包中用 `get_entry(id=..., projection="reviewer", view="evidence", source_epoch="759671")` 读取 `entry.references`，按所选项的 `reference_index` 调用 `resolve_evidence`。证据请求遇到 `SOURCE_VERIFIED_SERVICE_UNAVAILABLE` 时，报告来源缺口，继续读公共正文或独立核对目标源码。 [实际返回字段与示例](../docs/public-reader.md#公共正文与历史证据)

对公共查询查所需正文、`gap`、`withheld_reason` 和后续读取入口。旧投影在返回时可另读 `atomic_delivery`、`withheld_atoms`、`knowledge_gaps`、`atomic_budget_withheld_count` 与 `budget_withheld_count`。延期、UNKNOWN、partial closure 与缺失正文保留原状。未知依赖不能自行称为 optional，具名样例只支持自己的行为和范围。

返回 `metadata_ref`、`metadata_template`、`shared_metadata` 或同卡 `statement_ref` 时，按服务规则展开后再读取。可用配套 `expand_l1_metadata`；等价处理需严格使用同卡 JSON Pointer，拒绝悬空、链式、循环、跨卡或跨 kind 引用。正文复用不合并 Scope 与来源，也补不回延期诊断、缺失证据或未知依赖。

搜索摘要、Top-K、过滤器或预算都会限制覆盖；空结果不证明全库没有相关知识。无匹配、来源未恢复、范围不适用或工具失败时说明具体缺口，继续检查当前 Mod 与合法目标源码。重要结论附实际记录 ID；独立源码发现附路径与依据，不能编造 KB 支持。

机制研究保留 `research/restricted/hold`；默认公共查询是 Reviewer 阅读，不能作为 Coding 准入。完整原子带 Scope、来源、limitations 和引用，预算不足则 withheld；登记与 API 身份参数见[研究族说明](../docs/native-mechanisms.md)。

## 条件化工程案例

[工程案例索引](lulu-case-index.md) 提供 Skill 文件参考；LULU 编号不在 MCP 目录中，不向 get_entry/lookup_api 传入这些编号，也不计为新的原版 API 契约。按任务读一篇相关专题并核对当前实现；已有登记知识的 Scope、HOLD 与 Reviewer 边界继续适用。

## 生命周期、动作与恢复入口

复杂动作接入见[可取消交互指南](action-lifecycle-architecture.md)。设计或审查先按实际问题读[事件与 Replica](event-replica-lifecycle.md)、[组件任务归属](component-task-ownership.md)或[保存恢复](save-recovery-architecture.md)。精确 API 查询使用 `family="native_mechanism"` 与 `projection="reviewer"`；`EntityScript:ReplicateEntity` 与全局 `ReplicateEntity` 是不同声明，必要时限定 source_file。文件局部 onload/HN_OnLoadPostPass 只提供研究契约，不成为可由 Mod 直接调用的公开 API。自然问法遗漏时，从目录定位 EXP-LIFE 或 EXP-SAVE 后按完整原子读取，仍保留原 Scope 与 HOLD。
