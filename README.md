# DST Mod Engineering

`v2026.12.05.8` 面向《饥荒联机版》Mod 开发，提供按任务检索的知识、原版核查路径、开发辅助脚本与 MCP。[English](README.en.md)

本版以 `765779 / Steam build 27075228` 为当前源码核验目标。严格来源准备回执为 `LOCAL_RUNTIME_PREPARED`，独立证据快照为 `PARTIAL`。765609 是此前观测的中间版本，人物预测与技能更新的游戏实测按各自验收范围使用。 [765779 适配记录](docs/version-765779.md) · [玩家端验收](docs/player-latency-acceptance.md) · [11 月 18 日发行历史](docs/local-release-20261118.md)

当前共 **310 条登记知识：64 基础 + 13 Native AI + 110 Native Core + 123 机制研究**。默认检索直接发现并读取公共知识和任务指南；来源变化单独评估相关证据，作者更正由统一维护入口生成候选。见[公共读取](docs/public-reader.md)、[证据快照](docs/evidence-snapshots.md)和[作者维护](docs/author-maintenance.md)。

发行包 `v2026.12.05.8` 附 77 篇可检索指南。main 的 `v2026.12.06.2` 源码包有 78 篇，新增用原生选人、衣柜和制作栏给自己的角色、物品和装备换外观的专题。[皮肤系统](references/mod-skin-system.md)

机制研究族包含 438 项 API 合同。首次开发可从玩家的操作和看到的结果进入，涉及同一件物品或某两个对象之间的关系时可以深入查身份与恢复。[从玩家看到的事找到代码](references/from-play-to-code.md) · [怎样认出同一个游戏对象](references/entity-identity.md)

做多人玩法时，看看操作者、旁观者与晚加入者各自需要什么。原版栅栏门和烹饪指南发现分别追到共享状态和私人结果。[共享状态与操作提示](references/shared-state-and-feedback.md)

多人共建、每人单独使用的功能，还要决定换一座建筑、换角色或重开世界时应当记住什么。原版传送门施工、寄居蟹隐士与蜂箱说明怎样找存档归属和实际交付结果。[共同进度与个人历史](references/shared-progress-and-player-history.md)

多人计时或限时效果要考虑暂停和关服，进房时能否看到规则还取决于实际接收它的界面。可对照原版涡流口、沃比背包和自写玩法。[游戏时钟与暂停](references/game-time-and-pause.md) · [初次入场及个人结果](references/local-hud-on-join.md)

吃糖最后一口的声音被满魔打断、消费回调中角色受击，见[动作时钟与吃糖声音](references/lulu-clocks-sound.md)。船载渔网已经捞到半满，客机仍显示空网，见[渔网满度与船上外观](references/trawlnet-fullness.md)。

附主动技能、耗能装备、部署收起、两态生物、有期限效果和技能资源 HUD 的最小示例。任务入口见[任务地图](references/task-map.md)，定时效果与 HUD 示例见[效果恢复与资源 HUD](docs/phase16-effect-and-resource.md)。

## 下载与开始使用

从本版发行页下载 `dst-mod-engineering.zip` 和 `SHA256SUMS.txt`，校验后完整解压。包内含 Skill、知识库、开发脚本、自写示例和只读 MCP。[下载 v2026.12.05.8](https://github.com/Zechariah0121/dst-mod-engineering/releases/tag/v2026.12.05.8) · [安装说明](docs/install-and-use.md) · [随包材料范围](docs/public-limits.md)

1. 将直接包含 `SKILL.md` 的完整目录放入 Agent 支持的技能位置，见[安装说明](docs/install-and-use.md)。
2. 调用 `dst-mod-engineering`，提供任务和 Mod 目录；需要核对行为时，定位并只读查阅目标游戏的实际源码；从 [Skill 专题表](SKILL.md) 选择入口。
3. 使用 Python 3.10+ 从包根生成默认公共 MCP 配置，无需先准备来源：

```text
python -B -X utf8 run_kb.py mcp-config
```

按客户端格式接入打印的配置，核对连接身份与一次任务查询。指定包时，对照 `RELEASE-MANIFEST.json` 和实际 MCP 的 `package_version`、`manifest_sha256`。连接身份缺失或不符时，从完整解压的指定包运行命令。公共阅读无需游戏源码。核对当前游戏行为时，以目标版本的 `scripts.zip` 用随包工具只读定位。按授权维护来源证据时再运行 `prepare_sources.py`，完整旧来源服务另需 SQLite FTS5。 [安装说明](docs/install-and-use.md) · [源码维护](docs/source-compatibility.md)

命令行用 `run_kb.py find` 定位、`run_kb.py review ID` 阅读，按回执用 `review ID --cursor` 续读。仅能读文件时，从 `knowledge/CATALOG.json` 找四族记录，从 Skill 专题表和工程案例索引打开指南。 [知识文件入口](docs/knowledge-integration.md) · [检索策略](references/kb-retrieval.md)

默认 `search_kb` 和 `get_context_bundle` 返回相关完整正文；`get_entry` 按 ID 阅读，`lookup_api` 按声明身份导航。按同一回执中相关正文和指南上下文解决当前问题，信息不足时再定向续读。命令行也可用 `run_kb.py review --api "符号"` 导航。公共审阅保留各记录的 Coding 准入状态。 [公共读取](docs/public-reader.md)

## 按任务进入

| 任务 | 入口 |
|---|---|
| 从完整功能出发，找已有合同、局部覆盖、项目依赖与待验项 | [开发任务地图](references/task-map.md) |
| 黄杖普通地面施法的输入、执行帧与星体退出 | [主动技能链](references/chain-active-skill.md) |
| Molehat 装备成员、夜视消费者、耗能与恢复 | [装备效果链](references/chain-equipment.md) |
| Portabletent 部署、收起与耐久交接 | [可收起建筑链](references/chain-deployable.md) |
| 普通猪人 normal/werepig 两态与恢复 | [阶段生物链](references/chain-creature-stage.md) |
| 有期限伤害倍率、同分片存档与到期撤销 | [有期限效果链](references/chain-timed-effect.md) |
| 背包动作、服务器扣费、资源同步与 HUD 重建 | [技能资源与 HUD](references/chain-skill-resource-hud.md) |
| 角色、法术、装备、料理、UI 与资源 | [Skill 专题表](SKILL.md) |
| 模块职责、接口与失败恢复 | [复杂 Mod 架构](references/complex-mod-architecture.md) |
| 输入、预测、权威结算与取消退出 | [动作接入指南](references/action-lifecycle-architecture.md) |
| 人物预测标签、两端状态图与换图清理 | [人物预测与 SG](references/player-prediction-stategraphs.md) |
| 人物技能更新频率、执行端与任务开销 | [人物技能更新预算](references/player-skill-update-budget.md) |
| 客机预测开关、施法中断与性能取证 | [玩家端验收](docs/player-latency-acceptance.md) |
| 图像材质参数、粒子图集和透明瀑布的深度遮挡 | [着色器对照与证据范围](docs/shader-client-cases.md) |
| 765779 热修、765609 中间版本与逐引用复核 | [765779 适配记录](docs/version-765779.md) |
| 763928 源码差异、来源准备结果与逐引用复核 | [763928 适配记录](docs/version-763928.md) |
| 静态检查、隔离专服与交付 | [测试与交付](references/testing-release.md) |
| 网页附件与云端交接 | [网页指南](references/web-chat.md) |

研究记录保留各自 Scope 和 Coding HOLD，按[准入规则](references/kb-retrieval.md)使用。源码匹配状态与知识准入分别保留，文本重建不等于语义审批。

项目自有材料使用[非商业 LICENSE](LICENSE)，商业用途需另获书面授权；第三方与有效历史 MIT 授权按各自条款处理。具体情形见[许可说明](docs/licensing.md)。
