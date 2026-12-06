---
name: dst-mod-engineering
description: 开发、设计、审查与验证《饥荒联机版》DST Mod；按任务检索工程知识库并核对当前源码，处理角色、法术、联机、存档、资源、崩溃、兼容与案例研究。不用于普通游戏攻略或角色强度讨论。
---

# DST 模组工程

`v2026.12.06.2` 源码包提供 310 条登记知识（64 基础 + 13 Native AI + 110 Core + 123 机制研究）、78 篇可检索指南和 438 项机制 API 合同。新增的皮肤专题附自有角色、普通物品和装备的可运行示例。[安装](docs/install-and-use.md) · [公共读取](docs/public-reader.md) · [765779 源码适配](docs/version-765779.md) · [English](README.en.md)

第一次做饥荒 Mod，或只知道玩家想看见什么时，可以从[玩家行为、游戏对象与代码](references/from-play-to-code.md)入手。[物品和关联怎样认回来](references/entity-identity.md)解释客机重见物品、世界重开，以及背包装着道具带伙伴下洞、只把道具投进海上大漩涡时各自会保留什么。

只知道中文显示名、英文名或物品代号时，可用 `python -B -X utf8 scripts/dst_zip_tool.py --zip "<scripts.zip>" name "晾肉架"` 找到对应游戏版本的命名来源。用 `--mod-root "<Mod 目录>"` 加入项目实际涉及的 Mod。再用玩家能做的操作核对具体对象、定义和改动者。已确定 prefab ID 时，可用 `python -B -X utf8 scripts/dst_mod_hooks.py --mod-root "<Mod 目录>" <prefab ID>` 定位候选 `AddPrefabPostInit`、导入和回调，再核对实际启用配置与运行结果。[查物品 ID、同名来源和房间里实际生效的名字](references/object-name-sources.md)。判断同房玩家看到的名字为何不同，先记物品、界面、观察者语言和实际启用配置。

玩家触发一个变化时，附近的人、后来加入的人和操作者自己可能需要不同的信息。[谁看见当前状态，谁收到一次提示](references/shared-state-and-feedback.md)用原版栅栏门与烹饪发现解释这几种结果，也追到原版控制和 Mod 快捷键同时响应的原因。

多人分头做一件事，完成后各自还可使用或领取时，先问进度属于哪一处、谁要看见，以及游戏应在什么时候把某个人记为已经使用。可以对照原版施工、漂流瓶和蜂箱的三种做法。[共同进度和每位玩家的历史](references/shared-progress-and-player-history.md)

玩家提到“过了几秒”“明天还能查到”时，先约定暂停和离开期间该怎么算，再确定由哪一端读数、存什么。刚进房的人要知道规则，或要查看自己刚做的事时，再追到他实际看到的控件。[游戏时钟与暂停](references/game-time-and-pause.md) · [进房提示与本人的界面](references/local-hud-on-join.md)

## 工作顺序

1. 确认任务、实际 Mod 副本、源码版本和触发环境；接手项目先读入口、配置与交接说明。
2. 按问题查库；多组件任务按状态归属、消费和恢复分开补读完整合同，再核对当前原版的定义、调用方、端别、初始化、退出和保存。源码用于确认实际行为与接入合同；符合需求的机制直接复用，自有实现按当前需求简化，独立判断其结构与写法是否值得沿用。给玩家的操作计数时，可以[从目标实际使用的组件找到成功结算处](references/environment-tools.md#怎样查清一次玩家操作何时算成功)。
3. 先建立“需求 → Mod 实现 → 原版契约 → 验证方法”，优先用现有入口、直接调用和局部函数完成。新增抽象或防护需对应当前依赖、合法缺省或可达时序。玩法数值、效果与补偿取舍按项目约定；已有授权的必要步骤继续执行。
4. 改动涉及玩家动作时，按项目的实际入口加载 Mod，走通玩家第一次正常使用，确认动作能选中且结果生效。回调报错时，先找到定义它的文件，再按[加载入口](references/core-lua-hooks.md#加载环境决定可见变量)核对可见名称。覆盖本次涉及的取消、移除、死亡、重连和读档路径，保留协作者改动。验证后交付文件、依据、实际结果和待验项。

## 查库与来源

**读公共知识。** 任务指定知识包、附件或发行版本时，使用该包的 `SKILL.md` 和 `RELEASE-MANIFEST.json`。从指定包执行 `run_kb.py status`，将 `package_version` 和 `manifest_sha256` 与同一已连接 MCP 上 `search_catalog(query="", limit=1)` 的回执对照。旧连接可能没有这两个字段。身份缺失或不符时，直接使用指定包的命令或文件。任务针对旧服时，用该服实际的 `scripts.zip` 核对行为，按记录 Scope 与原证据版本判断适用性。若任务也指定配套旧知识包，从完整解压的旧包根执行，或用其 `run_kb.py` 绝对路径，无需切换全局安装。

- MCP 用 `search_kb(query=...)` 或 `get_context_bundle(task_description=...)`，读与当前判断有关的 `results[].reading.objects[].value` 和指南上下文。首项够用就回到项目。首项留有缺口时，先看同一回执内其他相关正文，再按需使用其 `followup`、`get_entry(id=..., pointer=...)` 或完整指南。用 `lookup_api(symbol=...)` 定位声明，继续执行 `results[].followup`，再读对应 claim、合同或源码消费者。
- CLI 定位用 `python -B -X utf8 run_kb.py find "任务或符号"`，正文用 `python -B -X utf8 run_kb.py review ID`。按声明身份导航也可用 `run_kb.py review --api "符号"`。需要续读时，把 `continuation.arguments` 的 ID、游标、预算及回执所含的非空 pointer、显式 view 和 source_epoch 传给 `review ID --cursor "<回执游标>" --max-bytes <回执预算>`。MCP 则原样调用 `continuation.tool/arguments`。仅有文件时，四族记录从 `knowledge/CATALOG.json` 的 file/pointer 读取，指南从下方专题表和工程案例索引打开。公共审阅保留 Scope、类型、版本、更正及三轴状态。Native AI Coding 使用十字段、每任务最多五条，Core 保持 Coding HOLD，机制研究保持 research/restricted/hold。 [检索策略](references/kb-retrieval.md) · [公共读取](docs/public-reader.md)

**核对目标源码。** 从包根对任务实际的 `scripts.zip` 运行 `python -B -X utf8 scripts/dst_zip_tool.py --zip "<scripts.zip绝对路径>" grep "符号"`，再用 `show` 查定义、调用方和相关端别。这些读取无需准备来源。本版核验目标为 765779，任务指定的实际游戏版本优先。 [环境与工具](references/environment-tools.md) · [765779 源码适配](docs/version-765779.md)

**维护来源证据。** 任务明确授权维护来源或调用需要来源校验的功能时，按需执行 `python -B -X utf8 prepare_sources.py --source "<scripts.zip绝对路径>"`。历史证据服务环境为 `source_epoch=759671`，各记录保留自己的来源版本。当前证据按相关引用读取匹配、变化、缺失和未评估状态。知识更正由维护入口生成候选，语义审批和游戏验证分别取证。 [源码维护](docs/source-compatibility.md) · [独立证据快照](docs/evidence-snapshots.md) · [作者维护入口](docs/author-maintenance.md)

## 按问题读取

首次接入或技能未识别时读 [Agent 接入](references/agent-setup.md)；缺少素材工具时读 [工具安装与首次验证](references/tool-bootstrap.md)，选择适合平台和当前产物的最小方案。

网页附件与云端协作见 [网页使用指南](references/web-chat.md)。

| 当前任务 | 参考文件 |
|---|---|
| 常见开发任务已有依据、局部缺口与项目所需信息 | [task-map.md](references/task-map.md) |
| 原版唤星者魔杖（黄杖）的地面施法、执行帧、末次消费与星体退出 | [chain-active-skill.md](references/chain-active-skill.md) |
| Molehat 装备标签、夜视消费者、耗能与正燃料恢复 | [chain-equipment.md](references/chain-equipment.md) |
| Portabletent 部署/收起、耐久交接与稳定形态保存 | [chain-deployable.md](references/chain-deployable.md) |
| 普通猪人两态、Brain/SG消费者、回退与恢复边界 | [chain-creature-stage.md](references/chain-creature-stage.md) |
| 有期限伤害倍率、同分片目标重连与剩余时间恢复 | [chain-timed-effect.md](references/chain-timed-effect.md) |
| 背包动作、服务器扣费、资源同步和 HUD 重建 | [chain-skill-resource-hud.md](references/chain-skill-resource-hud.md) |
| 跨组件问题、首读与条件化补读、预算不足后的读取 | [complex-task-reading.md](references/complex-task-reading.md) |
| 登记知识文件读取、MCP 检索、准入与证据 | [kb-retrieval.md](references/kb-retrieval.md) |
| 网页 AI、技能 ZIP、普通附件、云端检查与本机交接 | [web-chat.md](references/web-chat.md) |
| Claude Code / Cursor / Copilot / Codex 接入、显式读取、能力限制 | [agent-setup.md](references/agent-setup.md) |
| 缺少动画工具、下载来源、安装授权、首次编译验证 | [tool-bootstrap.md](references/tool-bootstrap.md) |
| 首次定位游戏、当前源码、Python、工具版本 | [environment-tools.md](references/environment-tools.md) |
| 入口封装、架构简化、复杂 Mod 分层、状态归属与失败恢复 | [complex-mod-architecture.md](references/complex-mod-architecture.md) |
| 可取消交互的输入、预测、权威结算与表现退出 | [action-lifecycle-architecture.md](references/action-lifecycle-architecture.md) |
| 事件订阅身份、解绑、Replica 构造/附着/移除 | [event-replica-lifecycle.md](references/event-replica-lifecycle.md) |
| 组件安装/卸载、更新登记、定时任务与资源归属 | [component-task-ownership.md](references/component-task-ownership.md) |
| GUID 引用、嵌套保存、postpass、读档副作用与任务恢复 | [save-recovery-architecture.md](references/save-recovery-architecture.md) |
| modmain/prefab 环境、Class、Hook、配置、加载错误 | [core-lua-hooks.md](references/core-lua-hooks.md) |
| Entity、Prefab、组件初始化、原版组件复用 | [entities-components.md](references/entities-components.md) |
| 角色、自定义生物、Brain、Stategraph、移速、跟随与骑乘 | [characters-brains-stategraphs.md](references/characters-brains-stategraphs.md) |
| 人物延迟补偿、预测标签、客户端与服务端状态图 | [人物延迟补偿](references/player-prediction-stategraphs.md) |
| 人物技能每帧更新、范围轮询、服务端与本地表现 | [人物技能更新频率](references/player-skill-update-budget.md) |
| 人物动作开关预测、玩家端输入与专服验收 | [玩家端验收](docs/player-latency-acceptance.md) |
| 765779 热修、765609 中间版本及逐引用复核 | [765779 适配记录](docs/version-765779.md) |
| 763928 源码差异、来源准备与历史引用 | [763928 适配记录](docs/version-763928.md) |
| 生物索敌、追击、逃跑、回到领地与入巢 | [creature-ai-practical.md](references/creature-ai-practical.md) |
| 巢穴种群、生成补员、回巢与个体身份 | [nests-population.md](references/nests-population.md) |
| 新增法术、魔力/能量条、睡眠恢复与完整接入流程 | [spells-and-custom-stats.md](references/spells-and-custom-stats.md) |
| netvar、Replica、RPC、Shard RPC、客户端与服务端 | [networking-rpc.md](references/networking-rpc.md) |
| 地面和洞穴共享进度、地表关服后洞穴重新取值 | [地表与洞穴的共享进度](references/surface-and-cave-state.md) |
| 有期限目标效果、Timer/Tracker 与来源 modifier 恢复 | [timed-effect-recovery.md](references/timed-effect-recovery.md) |
| 定时效果、死亡复活、事件解绑、存档与迁移 | [lifecycle-save.md](references/lifecycle-save.md) |
| HUD、Widget、输入、Action、施法与预测 | [ui-actions-controls.md](references/ui-actions-controls.md) |
| 自定义弹窗、焦点、按键消费与本地 HUD 挂载 | [ui-screen-input.md](references/ui-screen-input.md) |
| 伤害、Buff、容器、冷却、范围查询 | [combat-buffs-containers.md](references/combat-buffs-containers.md) |
| 物品转移与堆叠、装备、投掷、维修、制作采集、锅料理、树木种植 | [items-food-plants.md](references/items-food-plants.md) |
| 给建筑投料、装满时留住手上的东西、加工和收成品 | [原版堆肥桶的做法](references/processing-and-collection.md) |
| 晾肉架的成品数量和读档 | [普通三格晾肉架](references/drying-rack.md) |
| 装备耐久、持续耗能、补燃料与材料修理 | [gear-fuel-repair.md](references/gear-fuel-repair.md) |
| 远程武器、投射物、坐标抛射与范围命中 | [projectiles-hits.md](references/projectiles-hits.md) |
| 建筑预览、套件部署、锤击拆除与累计施工 | [placement-buildings.md](references/placement-buildings.md) |
| 新增独立锅料理、调味变体、图标与台词接入 | [cooker-dishes.md](references/cooker-dishes.md) |
| 农田水肥、照料、阶段压力、种子与作物收获 | [farming-crops.md](references/farming-crops.md) |
| 船上装置、平台归属、推力、帆与制动 | [boats-platforms.md](references/boats-platforms.md) |
| 第三方 Mod《云霄国度》的船载拖网（渔网）半满、全满时的客机外观 | [船载渔网满度与客机显示](references/trawlnet-fullness.md) |
| 《云霄国度》拖网在背包或船具栏的容量条、并堆、物品格重建后的初值 | [渔网物品格与容量条](references/trawlnet-inventory-hud.md) |
| 世界阶段事件、袭击波、预警与暂停恢复 | [world-events-spawning.md](references/world-events-spawning.md) |
| 海钓钓具、新鱼、收获形态与鱼群生成 | [ocean-fishing.md](references/ocean-fishing.md) |
| 地图生成、布局、地皮、空间判定 | [worldgen-spatial.md](references/worldgen-spatial.md) |
| TEX/XML、SCML、bank/build/symbol、编译资源 | [assets-animation.md](references/assets-animation.md) |
| 角色换皮/拆件、手持装备、书籍外观与接入检查 | [character-and-equipment-art.md](references/character-and-equipment-art.md) |
| 皮肤系统、Mod 角色选人和衣柜换装、物品与装备制作选皮、清洁扫把、外观存档 | [给自己的角色、物品和装备做皮肤](references/mod-skin-system.md) |
| GIF/WebP 帧序列、旋转法阵、锚点与动画编译 | [animation-recipes.md](references/animation-recipes.md) |
| DST Mod Tool 项目/脚本接口/预览 | [dst-mod-tool.md](references/dst-mod-tool.md) |
| 音效、FMOD 与粒子 | [audio-particles.md](references/audio-particles.md) |
| UI 图像参数、粒子图集选帧、透明瀑布遮挡后景 | [shader-client-cases.md](docs/shader-client-cases.md) |
| 重复查询、轮询任务、组件计数与缓存失效的实际优化 | [practical-optimization.md](references/practical-optimization.md) |
| 排错、全面审查、性能、自动化测试、同步和交付 | [testing-release.md](references/testing-release.md) |
| 资料来历、旧规则纠错与可信度 | [sources-and-corrections.md](references/sources-and-corrections.md) |

涉及回调重入、动作时钟、消费后的声音收尾、唯一物品事务、配料域或 UI 重建时，按 [工程案例索引](references/lulu-case-index.md) 选择相关专题。按案例说明的项目条件和证据范围使用。 <!-- kb-guide-index -->

## 实施要点

- **实现复杂度**：一次性注册先用直接登记；返回接口、跨环境复用按真实消费者选择。简化时追到最终执行点，删除无用转发、状态及旧路径；判断是否保留按[真实边界](references/core-lua-hooks.md#判断写在真实边界)核对。结构收益与性能收益按[优化验收](references/testing-release.md#架构简化与性能优化)分别验证。
- **端别与状态**：权威状态由服务器决定，客户端输入、预测和显示沿实际链路接入；分别核对 Component、Replica 与本地玩家上下文。
- **资源归属**：任务、监听、修改器、Widget 和子实体各有所有者与退出入口；恢复共享字段前确认仍由本功能持有。
- **资产接线**：分别核对文件、prefab、bank、build、symbol 与动画名，按实际资产类型检查依赖。
- **验证与部署**：按[测试与交付](references/testing-release.md)选择检查，分别报告静态、专服和客户端结果；同步前比较目标副本与已有修改。

## 辅助脚本

命令与参数见[测试与交付](references/testing-release.md)，环境定位见[环境与工具](references/environment-tools.md)。

- `scripts/dst_zip_tool.py`：查游戏或指定 Mod 的显示名与命名出处，读取 ZIP 的 info/list/grep/show 与单文件导出。
- `scripts/check_api.py`：Lua 语法和部分 Component/Replica 直接调用的声明检查；DECLARED 后仍需核对合同，NEEDS_REVIEW 项继续追源。
- `scripts/dst_modtest.py`：Windows 隔离单分片专服，独立副本、存档、运行 ID 与证据清单；所有断言结束后调用 `TEST.Done()`。

## 使用许可

项目自有材料按[非商业 LICENSE](LICENSE)使用，具体情形见[许可说明](docs/licensing.md)。任务明确涉及收费接单、付费 Mod/服务或售卖材料时，先确认已有权利人书面授权；用途未说明时不推定为商业用途。第三方与有效历史授权按各自条款处理。
