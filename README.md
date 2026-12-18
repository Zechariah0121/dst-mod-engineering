# DST Mod Engineering

`v2026.12.19.1` 是面向《饥荒联机版》（Don't Starve Together）Mod 开发者的社区版工程知识库。它帮助你和 AI 编程助手从玩家需求找到 Lua 接入点，核对原版机制，编写、排查和验证 Mod。[English](README.en.md)

本版面向冬季盛宴更新后的正式游戏版本 `768513 / Steam build 27462381`。较旧的游戏服务器应以其实际运行版本为准，既有测试结果仍适用各自的验证条件。[本版更新日志](docs/release-20261219.md) · [768513 适配记录](docs/version-768513.md) · [玩家端验收](docs/player-latency-acceptance.md)

当前共 **310 条登记知识：64 基础 + 13 Native AI + 110 Native Core + 123 机制研究**。默认检索直接发现并读取公共知识和任务指南；来源变化单独评估相关证据，作者可分别更新现版正文与历史依据。见[公共读取](docs/public-reader.md)、[证据快照](docs/evidence-snapshots.md)和[作者维护](docs/author-maintenance.md)。

本版提供 **80 篇可检索指南**，包括用原生选人、衣柜和制作栏给自己的角色、物品和装备换外观的专题，以及多人联机开发与验收的实用清单。[皮肤系统](references/mod-skin-system.md) · [多人联机开发清单](references/multiplayer-checklist.md)

## 下载与开始使用

从本版发行页下载 `dst-mod-engineering.zip` 和 `SHA256SUMS.txt`，校验后完整解压。包内含 Skill、知识库、开发脚本、自写示例和只读 MCP。普通阅读和检索只需 Python 3.10+，无需安装游戏、额外 Python 依赖或准备来源缓存。[下载 v2026.12.19.1](https://github.com/Zechariah0121/dst-mod-engineering/releases/tag/v2026.12.19.1) · [安装、校验和排错](docs/install-and-use.md) · [随包材料范围](docs/public-limits.md)

选择适合你的使用方式。

| 方式 | 适合的场景 |
|---|---|
| [安装 Skill](docs/install-and-use.md#安装-skill) | Codex、Claude Code、Cursor、GitHub Copilot 等 Agent，开发时按任务查用专题 |
| [连接 MCP](docs/install-and-use.md#接入-mcp) | 让 Agent 直接查知识、条目 ID、API 和专题 |
| 命令行 | 自己查询，或让有终端权限的 AI 调用 |
| [网页聊天](references/web-chat.md) | 在 ChatGPT、Claude 等网页会话中读取技能或上传任务相关文件 |

### 第一次查询

在解压后的 `dst-mod-engineering/` 根目录执行：

```text
python -B -X utf8 run_kb.py status
python -B -X utf8 run_kb.py find "夜视 耗燃料 帽子"
python -B -X utf8 run_kb.py review EXP-CHAIN-GEAR-001 --pointer /claims/0
python -B -X utf8 run_kb.py review EXP-CRAFT-002-C02
python -B -X utf8 run_kb.py review --api "Deployable:CanDeploy"
```

装好 Skill 后可以直接提出任务，例如「我想做一顶消耗燃料的夜视帽，装备时开启、摘下或燃料耗尽时退出，帮我按原版机制检查，并给出多人联机验证步骤」。把实际 Mod 目录和游戏版本一同给 Agent。做联网玩法可从[多人联机开发清单](references/multiplayer-checklist.md)选择两端、断线、读档等检查场景。

若要连接 MCP，请执行 `python -B -X utf8 run_kb.py mcp-config`，按客户端格式接入打印的配置。MCP 提供公共发现、ID 阅读和 API 导航，选定包时核对实际连接的 `package_version`、`manifest_sha256`。仅能读文件时，从 `current/CATALOG.json` 查四族记录，从 Skill 专题表和工程案例索引打开指南。[详细接入步骤](docs/install-and-use.md) · [知识文件入口](docs/knowledge-integration.md) · [检索策略](references/kb-retrieval.md)

默认 `search_kb` 和 `get_context_bundle` 返回相关完整正文；`get_entry` 按 ID 阅读，机制研究中的结论编号（如 `EXP-CRAFT-002-C02`）也可直接读取；`lookup_api` 按声明身份导航。按同一回执中相关正文和指南上下文解决当前问题，信息不足时再定向续读。命令行也可用 `run_kb.py review --api "符号"` 导航。公共审阅保留各记录的 Coding 准入状态。 [公共读取](docs/public-reader.md)

需要确认当前游戏行为时，使用随包 `scripts/dst_zip_tool.py` 直接只读查询目标游戏或服务器的 `scripts.zip`。有明确来源维护任务时再执行 `prepare_sources.py`；完整历史证据服务另需 SQLite FTS5。[源码维护](docs/source-compatibility.md)

## 按任务进入

登记知识包含原版 API 合同。首次开发可从玩家的操作和看到的结果进入，涉及同一件物品或某两个对象之间的关系时可以深入查身份与恢复。[从玩家看到的事找到代码](references/from-play-to-code.md) · [怎样认出同一个游戏对象](references/entity-identity.md)

| 任务 | 入口 |
|---|---|
| 从完整功能出发，找已有合同、局部覆盖、项目依赖与待验项 | [开发任务地图](references/task-map.md) |
| 黄杖普通地面施法的输入、执行帧与星体退出 | [主动技能链](references/chain-active-skill.md) |
| Molehat 装备成员、夜视消费者、耗能与恢复 | [装备效果链](references/chain-equipment.md) |
| Portabletent 部署、收起与耐久交接 | [可收起建筑链](references/chain-deployable.md) |
| 普通猪人 normal/werepig 两态与恢复 | [阶段生物链](references/chain-creature-stage.md) |
| 有期限伤害倍率、同分片存档与到期撤销 | [有期限效果链](references/chain-timed-effect.md) |
| 背包动作、服务器扣费、资源同步与 HUD 重建 | [技能资源与 HUD](references/chain-skill-resource-hud.md) |
| 主机、远端客机、专服、晚加入、跨分片与存档 | [多人联机开发清单](references/multiplayer-checklist.md) |
| 角色、法术、装备、料理、UI 与资源 | [Skill 专题表](SKILL.md) |
| 模块职责、接口与失败恢复 | [复杂 Mod 架构](references/complex-mod-architecture.md) |
| 输入、预测、权威结算与取消退出 | [动作接入指南](references/action-lifecycle-architecture.md) |
| 人物预测标签、两端状态图与换图清理 | [人物预测与 SG](references/player-prediction-stategraphs.md) |
| 人物技能更新频率、执行端与任务开销 | [人物技能更新预算](references/player-skill-update-budget.md) |
| 客机预测开关、施法中断与性能取证 | [玩家端验收](docs/player-latency-acceptance.md) |
| 图像材质参数、粒子图集和透明瀑布的深度遮挡 | [着色器对照与证据范围](docs/shader-client-cases.md) |
| 冬季盛宴更新、当前正式版本源码核查与开发影响 | [768513 适配记录](docs/version-768513.md) |
| 765779 热修、765609 中间版本与逐引用复核 | [765779 适配记录](docs/version-765779.md) |
| 763928 源码差异、来源准备结果与逐引用复核 | [763928 适配记录](docs/version-763928.md) |
| 静态检查、隔离专服与交付 | [测试与交付](references/testing-release.md) |
| 网页附件与云端交接 | [网页指南](references/web-chat.md) |

### 实际案例与随包示例

| 玩家遇到的问题或开发需求 | 参考 |
|---|---|
| 栅栏门开关需要让晚加入者看到；烹饪发现只通知操作的人 | [共享状态与操作提示](references/shared-state-and-feedback.md) |
| 共建传送门、解锁寄居蟹隐士功能或领取蜂箱产物，怎样保存进度和每个人的历史 | [共同进度与个人历史](references/shared-progress-and-player-history.md) |
| 限时效果跨暂停和关服；晚进房间如何获知规则 | [游戏时钟与暂停](references/game-time-and-pause.md) · [初次入场及个人结果](references/local-hud-on-join.md) |
| 吃糖最后一口音效被满魔打断，消费回调中又发生受击 | [动作时钟与吃糖声音](references/lulu-clocks-sound.md) |
| 船载渔网已半满，客机为什么仍显示空网 | [渔网满度与船上外观](references/trawlnet-fullness.md) |
| 从可运行示例理解定时效果的恢复与 HUD 同步 | [效果恢复与资源 HUD](docs/phase16-effect-and-resource.md) |

更多原版专题入口见[完整 Skill 目录](SKILL.md)。历史发行记录见 [v2026.12.05.8](https://github.com/Zechariah0121/dst-mod-engineering/releases/tag/v2026.12.05.8) · [11 月 18 日发行历史](docs/local-release-20261118.md)。

研究记录保留各自 Scope 和 Coding HOLD，按[准入规则](references/kb-retrieval.md)使用。源码匹配状态、知识准入和静态、专服、真实客户端测试结果分别按证据范围理解。

项目自有材料使用[非商业 LICENSE](LICENSE)，商业用途需另获书面授权；第三方与有效历史 MIT 授权按各自条款处理。具体情形见[许可说明](docs/licensing.md)。
