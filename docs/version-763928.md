# 763928 热修来源适配

2026-11-24 核验 Steam `public` 分支的 DST **763928 / Steam build 26797476**。以本机 `version.txt`、Steam 应用 `322330` 的 appmanifest 和实际归档对应核验。`scripts.zip` SHA-256 为 `bce7b98c9221a4a32e8039f310c2763aff994ed35a7cfeea1ae71ea69ab0c0f1`。[Klei 更新公告](https://kleiforums.com/game-updates/dst/763928-r2850/) · [Steam 公告](https://steamcommunity.com/games/322330/announcements/detail/710040868515480785)

## 两处 Lua 修复

相对 762172，按未压缩成员逐文件计算 SHA-256。两版均有 4,109 个文件成员，其中 4,089 个字节相同、20 个变化，新增或删除均为 0。4,095 个 Lua 文件中有 8 个变化，包括下列两处行为修复、5 个皮肤数据文件和 `versioning_prefabs.lua` 的版本字段。其余 12 个是翻译表及模板。公告中的 Homestyle Hearth 火坑皮肤在归档中登记为 `firepit_baker`。

- **月亮变异首领与 Wagstaff。** 主模拟的 `TriggerWagstaffAppearance` 在 `Transform:SetPosition` 后重新检查 `self.wagstaff`，引用仍存在才转向首领并安排对白。看不见的区域中，Wagstaff 可在这次调用期间进入休眠。奖励分支可完成任务、重置管理器引用并用奖励 prefab 替换 Wagstaff。复用这个场景的实现时，把定位前的检查和定位后的引用读取分开。见 `scripts/components/lunarriftmutationsmanager.lua:29–39,75–113,123–129`、`scripts/prefabs/wagstaff_npc.lua:979–987,1048–1068`。
- **WX-78 状态栏电路。** `UpgradeModulesDisplay` 在电路掉落及池中槽位腾挪时取消对应芯片的 `MoveTo`，收起的完成回调使用启动时保存的位置。`Widget:CancelMoveTo()` 无参调用会清掉位置动画和完成回调。复用池化 UI 时，把动画取消纳入清槽与复用流程；延迟回调使用它自己的坐标快照。补丁位于状态栏电路 widget。独立检查面板的实现文件字节相同。见 `scripts/widgets/upgrademodulesdisplay.lua:410–439,496–529,581–603`、`scripts/widgets/secondarystatusdisplays.lua:3–16,65–89,149–160`、`scripts/widgets/widget.lua:173–184`、`scripts/components/uianim.lua:95–116`。

两版归档还分别在 Lua 5.1 执行了相同的八个场景。762172 的 Wagstaff 同步休眠、WX-78 关闭时拔芯片、关闭时重排、关闭回调中的坐标扰动共触发四个预期错误。763928 这四项全部通过，两版的四个普通对照也均通过。测试实际执行原版 Lua 管理器、prefab 回调及 UI 动画组件，原生休眠通知和动画时钟由夹具提供。

## 登记知识与准备回执

| 核对范围 | 逐项核验结果 |
| --- | --- |
| Legacy、Native AI、Native Core | 187 条、1,390 个原子、2,319 个去重引用。公开清单和已准备清单各自用同一批历史归档比较两版，引用及原子结果均一致。旧 `changed`、`unknown` 及历史来源标记仍按原报告解释。 |
| 机制研究 | 38 个候选、115 条、1,524 个引用。三归档评估的 1,467 个精确、1 个需迁移、2 个需复核和 54 个未知逐引用一致。未知来自缺少匹配的 759671 归档。 |
| 单 ZIP 准备 | 恢复 2,485 个槽中的 2,403 个，必需缺口为 0，可选身份缓存缺口为 82。机制回执为精确 1,467、仅范围相同 54、变化或未知 3、缺失 0。整包静态验证通过，证据快照为 `PARTIAL`。 |

适配按具体来源定位及槽位承诺判定。服务证据环境仍为 `source_epoch=759671`，知识各条保留原证据版本与适用范围，机制研究的准入与 Core Coding HOLD 沿用原记录。[源码维护](source-compatibility.md) · [独立证据快照](evidence-snapshots.md)

## 人物指南适用范围

[人物预测](../references/player-prediction-stategraphs.md)、[技能更新频率](../references/player-skill-update-budget.md)和[人物远端验收](player-latency-acceptance.md)明示引用的 Lua 文件共有 32 个不同路径。逐文件比较 762172 与 763928，三篇分别核对 12、16、17 个文件，全部字节相同，现有行号和 Lua 说明可用于 763928。指南所载测试结果仍按各自的版本、参与端和场景解读。热修的适用说明来自静态 Lua 核验，原生引擎、图形客户端表现和联机时序需要各自的运行证据。
