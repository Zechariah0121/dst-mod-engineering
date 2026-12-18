# 768513 冬季盛宴的 Mod 适配

从 [765779](version-765779.md) 升级时，先在 Mod 里搜 `fx_spawned`、`SetStep`、`SetIsObstacle`、`MakeHauntable` 和 `itemboxpreviewer`。这些地方容易出现加载正常、运行结果却变了的情况。整段替换生命、背包或动作函数的 Mod 还要检查新加的前置判断。

本次对比使用 Windows 客户端 322330 的两个原版脚本归档。768513 对应 Steam build **27462381**、depot 322331 清单 `7592236402366721238`。归档共有 4,134 个文件，其中 4,120 个 Lua。与 765779 逐项比较，314 个 Lua 有修改、新增 23 个、删除 1 个，另改动 11 个 PO 和 1 个 POT。参见[科雷更新公告](https://kleiforums.com/game-updates/dst/768513-r2862/)和[归档摘要与准备方法](source-compatibility.md)。

## 旧 Mod 的高风险调用

下表路径相对 768513 归档的 `scripts/`。可用随包工具查看所列行段。使用旧服时，把归档换成服务器实际部署的版本，按符号重新定位。

| 搜索词 | 变化和建议 | 768513 定位 |
| --- | --- | --- |
| `SetStep(step, doer, true)` | 第三个参数已不参与判断。注册了 `oncyclefn` 就会回调。读档恢复档位时，检查回调是否重复扣费、播放音效或再次设置档位。 | `components/cyclable.lua:40–46` |
| `SetIsObstacle(false)` | 现在是无参调用，会开启障碍模式、关闭水花并调整监听。原本想保持普通漂浮的物件应跳过这次调用。 | `components/floater.lua:65–71` |
| `MakeHauntable` | 基础函数及 Launch、Work、Freeze 等多个助手只接收 `inst`。旧调用传入的概率、冷却等额外实参会被忽略。逐个查具体助手，`MakeHauntableLaunchOrChangePrefab` 仍接收多项参数。 | `standardcomponents.lua:1086–1129,1204–1237` |
| `Health:DoDelta` | 只有 `inst.isplayer` 成立时，构造函数才默认设置三项非致命伤害字段。结算先判断 `nonlethal_pct` 是否存在，再检查旧血量比例、冷热或饥饿原因及对应开关。满足条件直接返回 0，发生在重定向、无敌和减伤之前。非玩家实体不能直接拿该字段比较数值。 | `components/health.lua:98–102,614–631` |
| `TakeActiveItemFrom`、`IsBlockingAllActions` | 从槽位取一半、指定数量或全部时先检查背包可见性。卸下装备的一处分支以及物品格检查、丢弃路径新增动作阻断检查。自定义快捷键要分别验证正常、背包隐藏、禁止动作三种状态。 | `components/inventory.lua:2160–2206,2354–2361,2430–2447` |
| `UNWRAP` | 新增 `invalid_hold_action` 标记。解包文案先取 `target`，再回退到 `invobject`，带 `winter_stocking` 标签会选用专属文案。覆盖动作时保留这两处逻辑。 | `actions.lua:478,4375–4382` |
| `fx_spawned` | 旧版 `prefabs/fx.lua` 的事件已移除。由该文件登记的效果可复用代理，非专服端延后启动本地表现。主模拟端安排代理回收，本地动画另有回收回调。不要靠旧事件或代理被移除来结算伤害、释放技能锁。 | `prefabs/fx.lua:82–151,170–196,232–254` |
| `itemboxpreviewer` | 旧 `screens/redux/itemboxpreviewer.lua` 已删除。移除直接依赖，给可选预览功能留缺失时的返回路径，复测离线界面和衣柜返回。 | 对比两版归档成员 |

例如，复核生命结算时先看初始化，再看提前返回的位置。

```sh
python -B -X utf8 scripts/dst_zip_tool.py --zip "<scripts.zip>" show scripts/components/health.lua --start 98 --count 5
python -B -X utf8 scripts/dst_zip_tool.py --zip "<scripts.zip>" show scripts/components/health.lua --start 614 --count 18
```

## 节日物件和世界状态

**活动开关。** `constants.lua:858` 的默认活动从 `NONE` 变为 `WINTERS_FEAST`。世界主活动可被覆写，额外活动也能独立启用。按当前世界判断时使用 `IsSpecialEventActive(SPECIAL_EVENTS.WINTERS_FEAST)`。查 `constants.lua:1095–1097` 和 `simutil.lua:624–659`，把配方科技变化和已有物件如何运作分开验证。

**蜡烛存档。** `prefabs/wintersfeastcandle.lua:624–656` 分别保存活动状态、节日欢愉和待发礼物。加载时先从计数器读已燃烧夜数，再恢复状态与待发礼物。恢复 `SetHasCheer(true)` 可能触发夜晚检查。扩展奖励时应先恢复待发清单，再让事件继续，测试结算前后重载是否重复发放。

**滑冰装备。** `prefabs/hats.lua:6767–6784` 先解除旧穿戴者的组件与监听，再给玩家接入 `iceskater`。`components/iceskater.lua:110–141` 还会在有海洋的世界中调整并恢复边界碰撞，同时处理状态机暂存的碰撞掩码。另一个装备也想控制滑冰时，要约定由谁负责移除组件，并测试换装、停步、上船和死亡。

**背包保鲜。** `components/perishable.lua:60–177` 把倍率计算拆到 `CalcModifier_Internal`。装备热源要满足 `equippedheataffectsinventory` 等条件才会参与。排查保鲜倍率时固定环境温度，分别测试普通食物、冻品、保鲜容器和冷热装备，避免把已由原版处理的同一加成再算一遍。

**行为树。** `behaviours/follow.lua:27–31,148–170` 支持把 `canrun` 写成以跟随者为参数的函数。`behaviours/chaseandattack.lua:88` 也会计算 `walk` 的函数值，随后取反传入移动调用。将旧布尔选项换成回调时注意两处参数表达的方向相反。

## 当前正文与历史快照

默认搜索和条目阅读使用 **768513 当前正文**。123 条机制研究的 1,603 处旧引用重新定位后，三处特效范围各拆成两段。另补入 20 处调用方与相关分支，合计 **1,626 处当前 Lua 定位**。普通阅读不需要准备原版来源。

需要追溯旧依据时使用 `source_epoch=759671`。将单个 768513 归档交给 `prepare_sources.py`，完整环境返回 `LOCAL_RUNTIME_PREPARED`。独立快照为 `PARTIAL`。在历史机制研究的 **1,603 个旧引用**中，919 个文件与范围都相同，627 个只匹配范围，57 个无法直接匹配，缺文件 0 个。这 57 个是旧范围对新版输入的比较结果。另有 14 个历史载荷槽涉及上表的生命组件，处理方式见[还原条件和来源校验](source-compatibility.md#为什么完整准备成功旧引用仍有差异)。

以上依据是原版 Lua、归档对比和离线准备结果。客户端画面、跨端同步与存档恢复需要按 Mod 的实际场景验证。
