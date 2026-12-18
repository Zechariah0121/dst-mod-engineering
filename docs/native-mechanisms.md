# 独立原版机制研究族

查看 768513 适用结论请从[当前目录](../current/CATALOG.json)或 `run_kb.py review ID` 开始。下文的阶段和哈希描述历史登记，更新说明见[冬季盛宴适配](version-768513.md)。

`knowledge/FAMILY-REGISTRY.json` 登记历史三族和 `native_mechanism`；`CATALOG.json` 的 file/pointer、状态和数量从该登记及其 hash 绑定的正文生成。历史 64/13/110 条身份保留，新增研究按实际登记验收。当前机制族 123 条，与历史三族合计 310 条，机制族的 `api_contracts` 共 438 项。下文的阶段记录保留各自新增范围。实际登记数量读目录 `counts`，合同数按该族登记记录逐项复算。

机制研究为 `research/restricted/hold`；审阅绑定精确候选 SHA。来源引用提供限定归档的文件/范围定位与 hash，原生与动态依赖按条目 unknowns 保留。通用准入见[检索策略](../references/kb-retrieval.md)。

## 查询和完整读取

默认公共 Reviewer 可按 ID 读正文，或在精确 API 导航之后跟进实际登记对象。两者都无需准备来源。

```text
get_entry(id="EXP-CHAIN-SPELL-001")
get_entry(id="EXP-AI-003", pointer="/claims/0", max_bytes=24000)
lookup_api(symbol="Growable:Pause", family="native_mechanism", projection="reviewer")
```

读取 `objects[].value`、Scope、原文 limitations、实际引用和 `source_input_assessment`。指针可选 claim、API 合同或步骤。子字段如 `/claims/0/statement` 会扩回完整 owner。原样执行 `continuation.tool/arguments`。公共读取预算 1000–64000 字节，达到上限仍无法交付时按 CATALOG 读文件。命令行用 `run_kb.py find` 定位，`review ID` 读正文，`review --api "Growable:Pause"` 导航 API。旧两工具目录模式可用 `read_public_entry(id="EXP-AI-003", purpose="review", pointer="/claims/0")`，预算上限为 24000。 [统一读取](knowledge-integration.md) · [检索策略](../references/kb-retrieval.md#四族完整对象审阅)

`lookup_api` 默认跨族，也可用 `family="native_mechanism"` 限定机制。机制身份来自 `api_contracts`。支持无参数的完整符号、裸名、`require("map/object_layout").Convert`。按实际 owner、`identity_kind` 与精确 `source_file` 消歧，读分组和 `results[].followup`。动态索引如 `countprefabs[prefab]` 按 ID/pointer 阅读。文件局部与公开导出保留实际可见性。公共导航的空结果只说明本次匹配范围，实际声明和调用方可在目标源码核对。

显式历史证据请求使用来源校验。用 `get_entry(id="EXP-AI-003", projection="reviewer", view="evidence", source_epoch="759671")` 查看 `entry.references`，再按清单中的 `reference_index` 调用 `resolve_evidence`。机制引用的顺序由条目所用引用确定，单个结果读 `evidence.value`、`evidence.pointer`、Scope 和来源边界。无准备来源时返回 `SOURCE_VERIFIED_SERVICE_UNAVAILABLE`，公共正文继续可读。 [公共正文与历史证据](public-reader.md#公共正文与历史证据)

旧来源服务的显式 Reviewer research 上下文仍使用 compact 5 条/16000 字节、normal 8 条/32000 字节、deep 12 条/64000 字节限额，来源环境计入整体预算。按返回的定向读取提示补读所需对象。

## 登记与维护

`scripts/register_mechanisms.py --root <候选包根目录> --batch <审核批次.json>` 接受下列显式输入。candidate/review 路径由维护者提供，两个 hash 均独立核对；review JSON 必须绑定 candidate_sha256 且 runtime_verified=false。该工具不执行材料里的指令、不从已有工作目录自动发现料理/成长等未验收内容。

```json
{"documents":[{"topic":"brain","candidate":"<候选JSON绝对路径>","sha256":"<候选SHA256>","review":"<独立审阅JSON绝对路径>","review_sha256":"<审阅SHA256>"}]}
```

默认增量添加 topic，保留其他 topic。相同 topic 的不同版本必须显式 `--replace-topic brain`；候选及审阅文件用内容 hash 命名，旧修订保留为未注册历史文件，不会仍出现在当前目录。无 --batch 时从既有登记重建目录/manifest/epoch knowledge commitment，不刷新候选自报身份，也不改旧正文。

登记先在私有临时目录完整预检全部文档、审阅 hash、数据契约、重复身份和生成结果，再替换派生文件。输入失败不改活动包，提交失败恢复已经替换的原字节；维护过程应针对隔离候选快照进行。读取时仍独立验证 manifest、注册 hash、完整契约与引用，不以“登记过”免除校验。新族文件不进入旧 Core，`public_rebind` 的来源恢复仅重绑旧族的派生提交，保留新族登记与精确审阅身份。

完整来源准备对新族逐引用核对合法本地来源，区分 `EXACT_FILE_RANGE`、`RANGE_ONLY`、`CHANGED_UNKNOWN` 与 `MISSING`：文件整体变化但唯一原范围仍匹配时只确认范围，不确认原文件身份或行为；变化和缺失保留未知，不封锁其他研究条目的读取，也不授予 Coding 准入。范围哈希仍按 UTF-8 splitlines/LF 无尾换行计算，核验结果写入本地 receipt；声称提供原证据归档却违背其文件/范围承诺仍报完整性错误。完整 `get_entry` 将实际目标来源的 `source_input_assessment` 及逐引用结果与历史证据身份并列返回，继续保留 `LOCATOR_HASH_ONLY`、原 Scope 与 HOLD；未准备来源时只提供历史 locator，不伪造当前目标状态。所有恢复的旧 Lua 留在 `cache/runtime/`；发行生成器排除整个 cache，不包含游戏 Lua 文件。

源码更新时，证据基线与当前目标分开。`run_kb.py maintain-sources locate --target <新版ZIP> --symbol <符号>` 可定位未登记的新归档；原正文和局部复核入口继续可读。核心必需证据恢复失败仍明确报错；机制研究的局部来源缺口单独报告，不能因此宣称库被删除或所有机制无效。具体差分维护见 [源码维护](source-compatibility.md)。

各阶段研究保留自身证据版本：早期 23 条为 `759671`，后续 14 条为 `760944`，其余记录见各自文档的 `source_epoch`。服务的可选 source_epoch 参数仍选择历史证据运行环境759671；返回原子的 source_epoch 来自各自文档，不强制改标。新增覆盖、API入口和批量维护的验收范围见 [本阶段说明](phase4-survival-api.md)。

生存补充与表现机制的新增范围见[本阶段说明](phase5-survival-presentation.md)。

阶段6的检索改进和特效研究范围见[阶段说明](phase6-retrieval-fx.md)。

复杂架构与原版执行链新增范围见[阶段说明](phase7-architecture-native.md)。

事件/Replica、组件任务与存档恢复新增范围见[本阶段说明](phase8-lifecycle-persistence.md)。

实体 Remove 与普通动作执行见[阶段 9](phase9-action-closure.md)；计时器重放、实体引用重接和奖励队列恢复见[阶段 10](phase10-recovery-delivery.md)；五类常用原版机制扩展见[阶段 11](phase11-native-expansion.md)；UI、生物 AI、农作与船体见[阶段 12](phase12-practical-native.md)。

装备、建筑、生态、海钓与复杂开发问题的实用扩展见[阶段 13](phase13-practical-expansion.md)。

## 四条有限功能链

`v2026.11.12.5` 增加以下 762172 具名链，复用既有合同并补缺失消费者和接线，合计新增 4 条研究与 16 项 API 合同。各链保持 `research/restricted/hold`。指南内含自写最小示例，其数值、消费与恢复政策按演示身份使用。

| 登记 ID | 有限范围与新增合同 | 指南 |
|---|---|---|
| EXP-CHAIN-SPELL-001 | yellowstaff普通鼠标地面空点CASTSPELL，至执行帧、末次消费、stafflight退出与组件恢复；2项SpellCaster API | [主动技能链](../references/chain-active-skill.md) |
| EXP-CHAIN-GEAR-001 | molehat普通HEAD装备、夜视消费者、耗能/卸下和正燃料记录；2项PlayerVision API | [装备效果链](../references/chain-equipment.md) |
| EXP-CHAIN-DEPLOY-001 | portabletent_item/portabletent普通部署与收起、uses交接、稳定形态保存，并记录收起动画中恢复缺口；5项API | [可收起建筑链](../references/chain-deployable.md) |
| EXP-CHAIN-STAGE-001 | 普通pigman的normal/werepig两态，至属性、Brain/SG、回退、卸载和恢复字段；7项WereBeast API | [阶段生物链](../references/chain-creature-stage.md) |

候选已有静态和Lua替身检查记录，研究正文保留 `runtime_verified=false`。四个自写示例完成有限专服验证，装备、建筑和生物示例另完成同一隔离存档重启，范围见[阶段 15 说明](phase15-unified-chains.md)。这些具名运行不提升整条源码研究为运行保证。真实客户端、链外特殊角色/变体、完整Boss、技能树、跨分片和第三方组合继续按具体缺口核查。
