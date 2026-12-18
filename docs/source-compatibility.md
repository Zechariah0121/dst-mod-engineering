# 源码更新与局部复核

默认检索和阅读使用 **768513 冬季盛宴**的维护正文。123 条机制研究在当前版有 1,626 处 Lua 定位。追溯历史证据时才选 `source_epoch=759671`。这是归档服务的身份，归档内的记录仍各有原始范围和版本，其中 23 条为 759671、14 条为 760944、7 条为 761239、79 条为 762172。准备一次本机来源不会改写正文或历史版本。

仅需核对当前正文时，在解压根目录运行 `python -B -X utf8 scripts/check_current_sources.py --zip "<scripts.zip绝对路径>"`。它读取四族正文，逐文件检查行号和摘要，不解压游戏文件或写入缓存。原包版本不同会明确报错。摘要匹配只代表输入文件和引用范围一致。

## 本机手动来源维护

普通查库和公共阅读无需准备来源。核对任务目标版本的定义和调用方时，可用 `scripts/dst_zip_tool.py --zip "<scripts.zip绝对路径>" grep` 与 `show` 直接只读归档。旧服使用实际部署版本的归档。任务授权维护来源证据或需要经来源校验的功能时，按需执行 `python -B -X utf8 prepare_sources.py --source "<scripts.zip绝对路径>"`。输入路径必须明确；准备后核对逐引用状态及实际来源，配置切换后重连。局部缺口不改写知识正文、历史Scope或准入。

## 本次目标与来源准备边界

| 身份 | 核验值 |
|---|---|
| 目标游戏版本 / Steam build | `768513 / 27462381` |
| 目标 `scripts.zip` SHA-256 | `8148f737cd9d55018de3008fba8fd1c27fd0337e8c152a7c945472e318805590` |
| Lua 文件盘点 | 4,120 个 Lua 文件，差异见 [768513 适配记录](version-768513.md) |
| 来源准备 | `LOCAL_RUNTIME_PREPARED`，服务环境 `source_epoch=759671`，独立证据快照 `PARTIAL` |
| 上一 Steam 输入 | [765779 / 27075228](version-765779.md)，4,098 个 Lua 文件 |
| 知识目录与准入 | 310 条登记知识，机制研究族 438 项 API 合同，123 条机制研究保持 `research/restricted/hold` |

只提供上表的一个 ZIP 即可完成严格准备。2,485 个来源槽中恢复了 2,343 个，剩下 142 个都是可选身份缓存。可用 `python -B -X utf8 run_kb.py status --mode full` 检查完整环境。独立快照的 `PARTIAL` 表示仍有部分旧引用无法直接匹配。使用者可按[安装说明](install-and-use.md)准备合法来源，其他 ZIP 可独立导航和评估。游戏运行证据按实际场景见[玩家端验收](player-latency-acceptance.md)。

### 为什么完整准备成功，旧引用仍有差异

768513 的 `components/health.lua` 改动了玩家专属的非致命伤害条件。14 个必需来源槽重复引用了这个文件的两个历史范围（1–108、565–649）。准备程序优先在你提供的所有来源中找原文。若找不到，只有整文件 SHA-256 与已登记的 768513 文件一致时，才在内存中逆向还原三处差异。还原后依次核对旧整文件摘要、行段长度与摘要、原 JSON 值摘要。任一校验失败都不能以还原结果建立完整环境。没有修改游戏目录或包内的证据。

用单一 768513 输入时，运行缓存的 `PREPARATION-RECEIPT.json` 将这 14 项列在 `historical_reconstructions`，输入摘要与旧文件摘要分列。它们计入历史载荷恢复，独立证据快照仍记为 `CHANGED_UNKNOWN`。另有一套针对登记机制研究的 1,603 处旧引用检查，57 处差异只描述历史范围与新输入的比对，当前正文按[本版定位](version-768513.md)阅读。

`v2026.11.24.2` 复核并登记 8 条着色器与间接 FX 研究。原候选的 46 处引用在 762172、763928 两版脚本中整文件及行段一致。补充的 33 处引用中，31 处同样一致，另两处位于有改动的皮肤表，所引内容相同，其中一处移动 10 行。对 40 份已登记机制文档重跑来源评估，上一版的 38 份逐引用状态均可复现。游戏内图像的证据与适用条件见[着色器客机对照](shader-client-cases.md)。

统一审阅响应继续并列历史来源身份、当前输入核验状态与未知。`get_entry(purpose="review", projection="reviewer")` 的 pointer/cursor 续读与 `lookup_api(family="all")` 的跨族导航沿用各来源规则，入口参数见[知识读取](knowledge-integration.md)。功能链的定义、消费者和退出/恢复范围见[既有四条功能链](phase15-unified-chains.md)及[效果恢复与资源 HUD](phase16-effect-and-resource.md)，逐引用匹配和完整对象交付各自保留其验证含义。

历史上的 760178 适配将 4 个重复的必需传送来源槽从 `scripts/componentutil.lua:1320–1408` 收窄到 `1325–1408`。范围来自可信 759671 完整旧源码，移除不属于该传送契约、在目标中已变化的注册函数；保留的 84 行在旧、新输入中逐字一致。必要范围及派生哈希重新绑定，原始历史证据仍按原身份和 `metadata_only` 保留；历史复核发现 760944 的 `componentutil.lua` 与 760178 整文件一致，当时沿用了该范围。该记录适用于列出的 84 行，其他消费者仍需按各自范围复核。具体对照见 [760944 适配记录](version-760944.md)。

核心必需载荷槽仍严格校验，无法恢复时不建立含未恢复 slots 的完整运行环境；可独立激活 `PARTIAL_EVIDENCE_PREPARED` 证据快照，保留旧完整缓存。默认发现和正文不受局部缺口阻断。快照按引用列状态及 affected_entry_ids，未实际检查覆盖的条目明确标 UNKNOWN；详情见[独立证据快照](evidence-snapshots.md)。逐引用状态包括：

| 逐引用状态 | 可以据此确认与保留的边界 |
|---|---|
| `EXACT_FILE_RANGE` | 被引用文件及范围哈希匹配；不要求无关文件或整个 ZIP 相同，不等于游戏行为验证 |
| `RANGE_ONLY` | 文件整体已变，但找到唯一相同范围，可包含行号迁移；原文件身份未验证，文件其他部分及依赖影响仍需复核 |
| `EXACT_FILE` | N001 仅文件哈希匹配，`range_verified=false`，不能当作范围或运行验证 |
| `UNKNOWN` | 缺少可执行检查、历史依赖 pointer 不可用或条目尚未核对；不得视为已验证 |
| `CHANGED_UNKNOWN` | 找不到唯一相同范围、输入限制或信息不足；原 Scope 保留，目标证据未知 |
| `MISSING` | 目标中没有该引用文件；保留来源缺口，可用独立导航继续定位 |

报告并列证据归档与实际输入身份，局部缺口只影响对应研究；准入规则见[检索策略](../references/kb-retrieval.md)。若输入声称为原证据归档却违背其文件/范围承诺，按完整性错误处理。

以下维护工具的 `source_status` 与上述准备回执状态分别使用各自枚举；它们用于不同输出，均不改变知识准入或原证据版本。

## 单一维护入口

```sh
python -B -X utf8 run_kb.py maintain-sources --help
python -B -X utf8 run_kb.py maintain-sources locate --target "<new scripts.zip>" --symbol "Brain:OnStart"
python -B -X utf8 run_kb.py maintain-sources assess --baseline "<evidence baseline scripts.zip>" --target "<new scripts.zip>" --candidate "<reviewed candidate.json>" --output "<new report.json>"
python -B -X utf8 run_kb.py maintain-sources assess-registered --knowledge-root knowledge --target "<new scripts.zip>" --baseline "<optional evidence baseline scripts.zip>" --output "<new report outside knowledge root.json>"
python -B -X utf8 run_kb.py maintain-sources assess-registered --knowledge-root knowledge --target "<new scripts.zip>" --matching-baseline "<evidence archive A.zip>" --matching-baseline "<evidence archive B.zip>" --output "<new report outside knowledge root.json>"
python -B -X utf8 run_kb.py maintain-sources legacy-inventory --knowledge-root knowledge --output "<new inventory.json>"
```

`--target` 必须明确指定；没有 epoch 白名单，不扫描其他游戏目录。`--target-label` 只记录用户标签，不是版本证明。`locate` 为屏蔽注释和字符串后的符号导航，不推导声明可见性、函数范围或调用图。可加 `--source-file scripts/brain.lua` 消歧。

候选引用中的 `symbols` 也可以是带参数的调用描述。评估会保留这些提示，但只用严格 Lua 标识符做词法定位；非标识符提示不影响文件与范围哈希判断，也不会被猜测改写为另一符号。

缺少旧源码时省略 `--baseline`：目标文件及范围与既有哈希完全相同，仍可确认该来源身份；已变化文件无法比较则报告 `unknown/missing_matching_old_source`。这时依然可以定位新版源码和阅读原版本知识。`--output` 只创建新文件，拒绝覆盖已有文件。工具不提取、输出或上传原版 Lua。

### 按登记批量评估

`assess-registered` 只读取 `FAMILY-REGISTRY.json` 中 `native_mechanism` 的候选，
不扫描候选目录，也不把未登记文件加入结果。它核对包清单对 registry、CATALOG、
候选、review 及 review dependencies 的 SHA-256 承诺，检查候选格式、entry 顺序及
record hash，并要求 CATALOG 的机制研究条目与登记闭合。路径必须留在明确的 knowledge
根目录内；登记损坏、漏项或 hash 不符会使本次评估失败，不生成部分报告。
这些检查证明输入相对本地清单自洽，不是外部签名或新来源版本证明。

输出是 `dst-registered-source-compatibility/1` JSON sidecar，包含逐候选、逐引用、
claim / API contract / mechanism step 结果、`topic_summary` 与 `difference_summary`；
保留原 Scope、unknowns、limitations、review 身份与三轴状态。登记 topic 短名与候选的
`authored_topic` 描述分别保留。

- `--baseline` 使用单份 ZIP，候选归档 SHA-256 不匹配时，其引用为
  `unknown/provided_baseline_archive_does_not_match_candidate`。归档差异写入 `archive_delta`。
- `--matching-baseline` 可重复，与 `--baseline` 互斥。工具按候选已登记的 `archive_sha256`
  选择 ZIP，再核验其中的文件和范围承诺。`matched_baseline_sha256` 记录每个候选匹配的归档，
  未匹配时为 null，此时按省略基线的规则核对目标文件和范围。
  `archive_deltas` 以每份输入 ZIP 的 SHA-256 为键，记录各自相对同一目标的 `baseline` 和 `delta`。
  此模式下原单份 ZIP 字段 `baseline` 和 `archive_delta` 为 null。

归档差异列出 `scripts/` 下所有新增、删除和变化文件，包含 `.pot` 等非 Lua 成员。
`lua_count` 只统计 Lua 文件。差异报告仅含定位与哈希，不含源码正文。

`--output` 必填且必须在 knowledge 根目录外；完整评估及序列化成功后，工具在输出目录
暂存并以不覆盖的原子硬链接发布新文件。文件系统不支持硬链接、发布失败或目标已存在时
报错并清理暂存文件，不回退为部分写入。此命令不准备或安装来源、不改旧知识及 Scope，
也不限制目标 ZIP 的版本。匹配字节不消除动态/native/未枚举依赖的 unknown，
也不解除 Coding HOLD 或代表游戏行为验证。

## 报告的含义

| source_status | 含义与维护动作 |
|---|---|
| `byte_identical` | 原引用文件和范围哈希完全相同，可沿用该来源身份；不等于整包或行为兼容 |
| `relocation_required` | 同文件发现唯一相同范围，但行号移动；提供候选新坐标，人工复核后另外记录，不自动改证据 |
| `review_required` | 引用内容变化，或原范围未变但文件其他部分变化；复核相关声明、消费者和依赖 |
| `missing` | 原引用路径在目标 ZIP 缺失；另用符号导航寻找新位置 |
| `unknown` | 缺匹配旧基线、引用不一致、匹配不唯一或信息不足；明确保留未知 |

结果按 claim、API contract 和 mechanism step 分别列出状态，并生成 `local_review_checklist`。定义未变而已登记消费者变化，会进入局部复核。`dependency_status` 始终保留动态、native 及未枚举消费者为 `unknown`；工具不建立完整行为兼容证明。只增加无关文件不会让所有旧知识失效。

候选采用 `dst-mechanism-research/1`，来源引用 ID 在单个候选内解析。先使用相应 intake 工具核验证据与候选格式。可选依赖元数据不要求旧候选返工：

```json
{
  "compatibility": {
    "dependency_coverage": "enumerated_static",
    "dependency_refs": [{"ref": "consumer-ref-id", "role": "调用方", "claim_ids": ["claim-id"]}],
    "unknowns": ["动态调用与 native 行为未建立依赖闭包"]
  }
}
```

`ref` 必须指向本候选的 `source_references`；`claim_ids` 如填写，只能为本 entry 的真实 claim ID。不写 `claim_ids` 时关联整个 entry 的源码单元，空列表时不关联任何 claim。`dependency_coverage` 仅允许 `unknown` / `enumerated_static`，不填默认未知；它不授予动态闭包完成状态。`unknowns` 是字符串列表。

## 读取旧知识与准备完整模式

`--mode full` 启动仍严格要求核心必需载荷、公开数据与身份 guards 全部通过；其默认自然发现和正文与 `auto` 一样走 11 工具公共入口。`--mode auto` 无需来源准备；`--mode catalog` 保留旧两工具。公共知识清单、文件身份与 cursor 仍严格核验；显式 Coding、epoch 和证据展开继续检查各自来源缓存，损坏或失配不能作为已验证证据交付。

已有完整缓存不会因为游戏目录 ZIP 被官方更新就自动失效。启动校验的是缓存及包内承诺文件。重新核查游戏更新时，应明确提供新的归档。其他新 ZIP 仍可先使用公开审阅与独立源码导航。某一核心必需范围不能恢复时，`prepare_sources.py` 可激活 partial 证据快照，不切换旧完整 runtime，不篡改旧范围或旧版本。快照的全局状态不能替代逐条核对状态。

维护命令退出 0 表示评估完成。历史三族共 187 条记录，legacy-inventory 盘点其来源：Legacy locator、Native AI research refs 和 Core typed artifact refs 分别绑定原 Scope，不统一改标。


## 旧三族的逐原子维护

`legacy-inventory` 只盘点目录。`legacy-assess` 从 Legacy、Native AI、Native Core 的
原记录、typed 引用及原始 Scope 定位生成独立 sidecar；新研究族另用 `assess`。

```powershell
python -B -X utf8 run_kb.py maintain-sources legacy-assess --knowledge-root knowledge --target "<明确的新 scripts.zip>" --baseline "<可选的旧 scripts.zip>" --output "<新 sidecar.json.gz>"
```

`--baseline` 可重复，也可省略。`--target` 省略时仅派生关联。输出必须是新文件，
`.gz` 为压缩 JSON。无需先准备完整服务；统一入口使用随包 helper，不依赖客户端 cwd。
可把 `--knowledge-root` 显式指向已准备 runtime 的 knowledge，以比较恢复后的引用；
不要把公开模板的 slot 当成已恢复源码。报告保留输入文档、record、atom、Scope 和引用指纹，
不改正文、三轴状态或客户端配置，也不包含完整游戏 Lua。

旧文件/行段字节承诺缺失、没有匹配旧归档、历史 metadata_only、来源冲突、动态/native
依赖都保留未知或历史身份。源码名称、当前行号、相同字节不自动构成当前行为证据。
Scope 字段定位可追溯，但不证明语义穷尽。`same` 只表示列出的来源身份匹配，
不表示新版本游戏行为兼容，也不授予 Coding 准入。官方更新不关闭其他条目的阅读或新 ZIP 导航。

历史来源变化见 [761239](version-761239.md)、[762172](version-762172.md)、[763928](version-763928.md) 和 [765779](version-765779.md)。当前输入见 [768513 冬季盛宴](version-768513.md)。
