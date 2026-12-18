# 公共知识读取

默认 `run_kb.py serve` 和 MCP 公共读取无需准备游戏源码。310 条登记知识按 `current/CATALOG.json` 定位。80 篇指南由 `SKILL.md` 的链接及指定案例索引登记，使用 `guide:相对路径`，仅有文件权限时直接打开对应的 Markdown。指定发行包时，先用该包 `status` 对照已连接 MCP 的发行身份。 [安装与发行身份核对](install-and-use.md)

```text
python -B -X utf8 run_kb.py find "夜视 耗燃料 帽子"
python -B -X utf8 run_kb.py review EXP-CRAFT-002-C02
python -B -X utf8 run_kb.py review --api startfx
python -B -X utf8 run_kb.py review EXP-CHAIN-GEAR-001 --pointer /claims/0
python -B -X utf8 run_kb.py review --api "Deployable:CanDeploy" --source-file scripts/components/deployable.lua
```

`find` 每行的 `file` 和 `pointer` 一起定位 包根下的当前 JSON。例如 `/entries/0` 指向该文件的首条登记。跟读整个条目时用 `review ID`，或原样执行 MCP `search_kb` 回执的 `results[].followup`。`review --pointer` 和 `get_entry` 要用记录内的指针，例如 `review EXP-CHAIN-SKILL-HUD-001 --pointer /claims/3`。

直接传入 884 条机制结论中的任一编号，会选中父记录的完整结论。`EXP-CRAFT-002-C02` 也可以写成 `EXP-CRAFT-002` 加 `/claims/1`。这两种写法选一种即可。`find` 命中编号时返回父记录和 `matched_pointer`。`related_ids` 给出当前指南里明确写出的条目关系，使用 `get_entry` 直接跳转。显式历史请求和兼容的双工具模式请用父记录 ID。

查不到旧名时请留意 `lookup_api` 的 `migration`。例如 `startfx` 指向本版本的局部函数 `DoStartLocalFx`，沿 `tool` 和 `arguments` 可以读到实际签名及调用条件。这个跳转不将旧名计为现存声明，也不会把局部函数当作公开接口。

`current/CATALOG.json` 的 `file` 相对包根，`pointer` 指向当前正文。`historical_record` 给出当初登记的原文位置。机制条目的 `evidence_refs` 在同一文件的 `sources` 中按旧记录文件名（去掉 `knowledge/`）和引用 ID 定位，其他条目可直接按 `sources` 键定位。`source_references` 是当前声明的 Lua 行段。`source_input_assessment` 反映另行准备的来源对历史登记的匹配状态，不代表当前游戏运行结果。

MCP 的默认投影为 `reviewer`。`search_kb(query=...)`、`get_context_bundle(task_description=...)` 按共享公共排名发现四族知识和任务指南，并在 `results[].reading.objects` 交付相关完整原子及其 Scope、更正、三轴状态和证据状态。`search_catalog` / CLI `find` 只提供导航，limit 默认 5、最大 30（显式旧 catalog 模式仍最大 20）。搜索总响应上限 64000 字节。搜索先在总预算内保留常规附读正文，再按排名用剩余空间为其他结果附上完整原对象。无法放入的正文记在 gap，并给出可执行 `followup`。首项正文留有实际决策缺口时，先看同一回执内其他相关 `reading.objects[].value` 和指南上下文，仍不足再按需要续读。

命中指南时，`reading.guide_context` 附上 Markdown 标题和段落用途。命中段落之外的验证说明可在 `verification_notes` 找到，每则给出原文指针，并在预算允许时附原句。看到 `quotes_omitted` 时，可以用该指针调用 `get_entry` 阅读检查条件或待验范围。引文反映指南作者记录的证据。标题隐含或一节混有多种机制时，应打开完整指南核对归属。

从 `v2026.11.24.3` 起，默认搜索从有正文的段落选择首个对象。命中标题可定位所属章节，读者能直接拿到相关处理步骤或实测条件。只有标题的指南保留导航和续读入口。使用显式 `get_entry` 读取原标题和既有段落指针时，仍返回原片段。

自 `v2026.11.24.4` 起，入口指定案例索引直接链接的同目录参考稿也参与登记。露露案例里的吃糖声音、同名状态重入等四篇可按日常问题搜索，也可用 `get_entry(id="guide:references/lulu-clocks-sound.md")` 直接读。指南继续保留原有的历史实测范围。

公共查询执行 families、entry_types、statuses、knowledge_statuses、retrieval_statuses、coding_statuses、tags 及其 scope_logic；其他旧过滤维度明确返回 `UNSUPPORTED_PUBLIC_FILTER`，可显式指定来源环境使用旧合同。mode 只改变旧路径任务优先级，不授予准入；显式 mode=coding 同样保留旧 Coding 路径。

`get_entry(id=...)` 和默认服务的 `read_public_entry` 使用相同公共读取器。正文在 `objects[].value`，每个对象含 `pointer`。显式传入 `view="decision"` 或 `view="reviewer"` 时，公共响应的实际 `view` 均为 `reviewer`。省略 view 时，用 `purpose="review"`、`projection="reviewer"` 和 `objects` 识别公共审阅。`pointer` 为记录内 JSON Pointer；claim/API/step 子字段自动回到完整 owner，基础族同时携带完整 `details` 适用条件和测试执行状态。`max_bytes` 范围 1000–64000，整个普通 UTF-8 JSON 响应计入预算。大记录按完整对象续读，原样执行 `continuation.tool/arguments`。游标绑定内容、上下文、对象身份与所选 pointer，不能跨条目、改选字段或复用过期内容。

`lookup_api` 默认 `family=all`，按实际登记的声明身份匹配。支持完整 owner 身份和 `require("module").field`。裸名结果按 symbol、owner、精确 source_file、visibility、identity_kind 分组，各组保留记录级 followup。查询的 `source_file` 使用精确 `scripts/...lua` 相对路径。登记中的 `source_path` 也参与路径匹配，按 scripts 根登记的历史相对路径会归一为该身份。错误 owner 或文件返回空匹配。整个响应按 max_bytes 扣费，超预算只暂扣完整组。

执行 `results[].followup.tool/arguments`，根据 `results[].followup.kind` 判断所读对象。

| kind | 返回的对象 |
|---|---|
| `SOURCE_LOCATOR` | 源码位置及登记定位，例如 `Deployable:CanDeploy` 限定 `scripts/components/deployable.lua` 后可导航到 `DC-C01` 与 `DC-C02` 的定位对象。行为仍应读对应 claim 或目标源码调用方。 |
| `BEHAVIOR_CONTRACT` | 已登记的 `/api_contracts/N`，例如 `Fueled:TakeFuelItem` 可跟进到实际行为合同。按原 Scope 与 visibility 使用。 |
| `REGISTERED_IDENTITY` | 其他登记身份。按返回的实际 pointer 阅读对象并核对其角色。 |

公共文件仍核对 manifest 哈希；当前会话的文件变化、非法 pointer、错对象/过期 cursor 都报错。指南只能读实际登记的白名单文件，不能将任意路径作为 ID；其内容哈希也参与续读绑定。公共读取不会恢复私有源码槽，不授予 Coding 准入，不证明当前源码适用或游戏运行通过。

独立证据快照通过 `active_assessment(package_root)` 提供来源状态。每次阅读只附相关引用的 `reference_id/status` 摘要和 snapshot 身份。来源交付 archive_sha256、类型、输入序号，以及 observed_files 细表的数量/内容指纹、来源记录指纹和 snapshot 内 pointer；完整细表保留在已绑定快照，避免每个正文响应重复文件清单挤占预算。同一请求完整校验一次并冻结该快照，下个请求重新校验。未评估为 `NOT_ASSESSED`，损坏或包绑定失配为 `UNAVAILABLE` 且拒绝该证据展开。此时公共知识仍可读。公共正文的历史来源与独立当前检查分别呈现，不把历史运行缓存的 verified 状态贴到新来源。

## 公共正文与历史证据

公共审阅示例。读 `objects[].value` 及 `source_input_assessment`。没有独立评估时，来源状态为 `NOT_ASSESSED`。

```text
get_entry(id="DC-C01", pointer="/claims/1", max_bytes=24000)
```

任务需要历史证据且所需来源已经准备时，用证据视图查看清单。显式 `view="evidence"` 即选择该视图，即使同时传入 `purpose="review"`。清单响应含实际 `view="evidence"`、`source_environment`、`entry.references` 与 `entry.reference_count`。选择相关项的 `reference_index`，再传给 `resolve_evidence`。证据视图使用引用清单选取，公共正文的 pointer 和 cursor 用于正文分页。

```text
get_entry(id="DC-C01", projection="reviewer", view="evidence", source_epoch="759671")
resolve_evidence(id="DC-C01", projection="reviewer", source_epoch="759671", reference_index=22)
```

可用同包 CLI 打开相同证据清单。选好引用后用 MCP 的 `resolve_evidence` 或以 `run_kb.py call --tool resolve_evidence --arguments-file PATH` 传入同样的参数。

```text
python -B -X utf8 run_kb.py review DC-C01 --view evidence --source-epoch 759671 --max-bytes 64000
```

上例 Core 证据读 `value`、`artifact_path`、`pointer`。若返回 `bounded=true`，按 `child_keys` 和 `subpointer` 读取实际相关子节点。机制族的单引用正文在 `evidence.value`，对应定位在 `evidence.pointer`。两类请求在无准备来源的包上均返回 `SOURCE_VERIFIED_SERVICE_UNAVAILABLE`，公共正文可以继续读。服务的历史环境为 `759671`，各引用保留其原版本。本包核验的目标游戏版本和源码归档哈希见发行适配记录。[来源兼容与发行适配记录](source-compatibility.md)

显式 `projection="coding"` 通过旧来源完整性与准入适配。Core HOLD、研究限制、Native AI 十字段及最多五条规则保持原状。旧关系、测试、事实和维护工具仍通过来源校验服务。显式 `source_epoch` 进入旧证据环境。启动选项 `--mode full` 要求已准备的完整来源，连接后的默认查询走公共读取。`--mode catalog` 保留旧两工具目录协议。

实现复用 `PublicCatalog` 的公共清单校验/四族注册/排名，以及 `review_reader` 的完整 owner 与续读协议；未重写知识格式。旧 `Service` 的显式 Coding 逻辑保持独立，内部适配使用 `Server(config, public_default=False)`。

搜索索引在该进程第一次搜索时建立，后续查询共用。按 ID 或 API 读取可直接使用已经校验的目录和身份索引。
