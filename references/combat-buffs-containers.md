# 战斗、Buff、容器与冷却

适用：范围攻击、位面伤害、击退、附加属性、料理 Buff、物品冷却和自定义容器。数值与玩法先按项目约定；本篇提供机制选择和核验路径，不替项目决定倍率/半径/死亡政策。

## 范围伤害和位面伤害

### 生命变化为什么提前返回

768513 的 `components/health.lua:98–103,614–629` 只在构造时 `inst.isplayer` 为真时读取三项非致死配置。普通生物默认没有这些值。调用 `DoDelta` 时，须已有阈值、变化前生命比例不高于它，且 `cold` / `hot` 或 `hunger` 与对应开关匹配，才会在重定向前返回 0。这个判断没有检查增减方向，也不会把一次跨过阈值的伤害截到阈值。给自定义生物做保命效果，分别试阈值上方的一次重击、阈值上的持续伤害及治疗，记录实际生命差。

### 范围攻击和目标筛选

原版已有 `combat:DoAreaAttack(target, range, weapon, validfn, stimuli, excludetags, onlyontarget)`。它排除普通范围分支中的主目标和攻击者，检查目标、发 `onareaattackother`、通过 `CalcDamage` 同时取得普通及特殊伤害。756039 的该链调用公共 `GetAttacked`；759671 和 768513 的普通查询与 `onlyontarget` 分支调用 `GetAttacked_Internal(..., true)`。现成路径符合需求时优先复用；自定义形状须保留完整结算链。

教程火腿棒例子直接替换 `weapon.onattack`、硬编码满新鲜伤害且遗漏特殊伤害；不能当可直接复用模板。叠加效果应保存原回调并按正确签名调用，检查空 target、目标有效性和组件。`IsValidTarget` 也不自动表达设计上的“不伤盟友/随从/同类”；将 PvP、阵营、随从、主目标重复伤害明确列入筛选。

自定义攻击不要为省事直接 `health:DoDelta(-damage)` 绕过护甲、位面防御、受击事件、仇恨和击杀归属。`planardamage` 提供基础值和来源倍率/加值，不提供 `DoDelta`；设置 weapon/projectile 的 planardamage，由 `SpDamageUtil` 与 combat 结算。已有 projectile/aoeweapon 命中流程后又手动伤害可能重复扣血。

`damagetypebonus:AddBonus(tag, source, multiplier, key)` 的参数是乘数：1 无增伤，2 才表示增加 100%。目标 tag 须查 prefab 的真实标签，不把显示阵营名或另一个 Mod 的 tag 当原版通用规范。位面伤害仍会经过位面防御，不能描述成无条件真实伤害。

冲刺优先查当前 `prefabs/spear_wathgrithr.lua`、`components/aoeweapon_lunge.lua` 及基类。reticule 的回调配置位置按原版 `aoetargeting.reticule` 核对；`aoespell` 回调顺序为 item、doer、pos。命中回调只补额外行为，不未经核对再次结算完整伤害。

## 护甲、抵挡与反伤的结算阶段

以下按 762172 的[战斗研究](../knowledge/research/native-mechanisms/combat_damage-f97f4c349c5f.json)定位完整合同与来源。

| 问题 | 需要追踪的原版行为 | 研究 ID |
|---|---|---|
| 多件护甲如何分摊 | 普通吸收取最高率，耐久按各护甲吸收率权重分摊；特殊防御按剩余容量逐轮分配。耐久处理早于 Health 的无敌检查与生命提交 | EXP-COMBAT-001 |
| 抵挡与短护盾窗口 | Resistance 的匹配、动态谓词和抵挡副作用分开；骨甲业务回调清除后，短护盾窗口仍可抵挡并发事件 | EXP-COMBAT-002 |
| 反伤数值与通知 | `0` 可保留零普通反伤，`nil/false` 采用默认量；特殊伤害表可与来源记录共享，通知读取尾部阶段的状态 | EXP-COMBAT-003 |
| 条件减伤登记与撤销 | 同一函数重登记移到末尾，撤销最后一项仍留下非 nil 空表；条件表非 nil 时，当前普通伤害在条件阶段和后继表达式各乘一次本体类型抗性，未创建表时只在后继乘一次 | EXP-COMBAT-004 |

排错时分别记录输入伤害、护甲耐久、生命变化和回调阶段。条件伤害表的未创建、有条件、撤销后空表三个状态应分别核对。

## 击退、睡眠与飞行不是单行开关

`target:PushEvent("knockback", {knocker=source, radius=..., strengthmult=...})` 需要目标状态机支持。radius 参与按距离计算推力，不是会搜索所有目标的 AOE 半径；不要照抄 200。保留攻击原回调，按服务端与目标类型添加，验重型、骑乘、平台、死亡和碰撞。

`heavybody` 的行为取决于对应状态机，不能承诺完全免疫。仅屏蔽 `yawn` 不会覆盖直接 `grogginess:AddGrogginess`、`knockedout` 和其他睡眠路径。当前 grogginess 有按来源免疫接口，优先查 `AddImmunitySource/RemoveImmunitySource`；仍需定义要免疫的是昏睡、哈欠、减速还是所有睡眠。不要为“霸体”全局吞掉角色所有 SG 事件。

教程飞行只提供旧实现思路：强行改 y 速度、清碰撞、把 drownable.enabled 写 false，缺保存/死亡/取消/睡眠清理，延迟云可能在落地后生成，客户端预测也未证明。保留作审查反例；新机制先查原版可比形态、状态/碰撞/骑乘与溺水接口，明确跨地形能力，完整列出退出恢复及网络策略后再实现。纯视觉悬浮通常用动画/FX，不必改变玩法物理。

## 附近玩家触发的悬浮

天体宝球 `moonrockseed` 的动画/光效可作视觉参考，但 `prototyper` 承担科技站选择；即使 trees 为空也可能占据玩家当前科技站位置，不适合为了纯装饰随意添加。`builder:EvaluateTechTrees` 只查当前研究距离，旧文“全图最近”是错误表述。

纯靠近/远离效果先查 `playerprox` 的 AnyPlayer 模式和 `SetDist(near, far)`，利用迟滞避免边缘抖动；有复杂目标筛选再做受控周期查询，避免每件物品每帧扫描。捡起/落地事件按真实 inventoryitem 推送名核对，`ondropped` 不是被捡起。光效淡入淡出任务仅在过渡时运行，达目标即停；视觉状态按客户端可见性设计。

## 可刷新的 Buff

优先使用 `debuffable:AddDebuff(name, prefab, data)` + Buff prefab 的 `debuff`/`timer`。同 name 再施加调用 Extend，附加/延期/解除分别为 `SetAttachedFn/SetExtendedFn/SetDetachedFn`。普通食物 Buff 可以非网络服务端 prefab；需要客户端夜视/滤镜/标志时，另设计复制状态或网络表现实体，不能只设置服务器 playervision。

每个 Buff 写清：来源标识、应用和移除、重复是叠层还是刷新、到期、死亡、despawn、重启、外部删除。原版 foodbuffs 默认监听 death 停止，仅是其规则。用户要求死亡继续计时就调整本机制所有出口，不能只删除一个地方又在 ghost 回调重置。

用来源列表维护属性，例子（运行于已验证 target 的服务端）：

```lua
-- source 是本 Buff 实体，key 为本机制私有键；MULT 由设计提供。
target.components.combat.externaldamagemultipliers:SetModifier(source, MULT, "my_buff")
-- 正常解除及必要的异常出口：
target.components.combat.externaldamagemultipliers:RemoveModifier(source, "my_buff")
```

实体 source 在其移除时有 SourceModifierList 自动清理，但提前解除仍应主动移除；字符串 source 没有实体 onremove 自动清理。速度用 `SetExternalSpeedMultiplier/RemoveExternalSpeedMultiplier`。不把当前值除回倍率、直接改回 1 或清空整个列表。

夜视用 `playervision:PushForcedNightVision(source, ...)/PopForcedNightVision(source)`；在本地玩家建立和网络目标可用后施加，目标改变时先撤旧来源，实例被外部删除时也清理。显示保护 goggles 等不同系统可能是共享标量，不能用单个布尔擅自覆盖其他 Mod；能力已是多来源 API 时直接复用。

计时器存在不代表效果仍存在：外部移除网络 Buff 后，宿主残留 task/引用可能使再次施加只刷新到期而不重新应用。用幂等 Ensure/Apply 路径同时核查实体、来源与任务，或在其 onremove 清空缓存。重连/初次复制不能仅等 dirty。

## 冷却组件

使用游戏自带 `rechargeable`，不携带教程的同名旧组件覆盖原版。`Discharge(seconds)` 开始充能，`IsCharged()` 校验当前状态；需要时用 `SetOnChargedFn/SetOnDischargedFn` 配合 aoetargeting 显示。

背包进度显示不是禁止使用。服务端行为执行前必须检查 charged。失败/中断是否消费、何时放电按项目政策和实际同步回调边界确定。包装 spellcaster/spellfn 保留全部参数与返回值，并按实际结果执行既定消费与冷却规则。组件原有 OnSave/OnLoad 保存剩余进度，旧档、读档重复初始化和特殊冷却检查按本次改动选择。

## 容器

**取出失败先分清库存归属。** 768513 的 `components/inventory.lua:2160–2216,2518–2538` 对从个人库存取半格、指定数量、整格和装备槽取到手上检查 `self.isvisible`。装备槽这条路还要求无活动物品并通过动作阻断检查。它们与箱子自己的 `container` 操作有不同入口。也别用“能打开容器”推断所有动作都可用，[全动作阻断期间仍有一个即时翻找分支](ui-actions-controls.md#动作被整体阻断时还剩哪些入口)。

在双方加载的代码中注册私有 `containers.params[widget_name]`，复用合适的原版 UI，明确 numslots/slotpos、type、itemtestfn。服务端添加 container、`WidgetSetup`；客户端确保 Replica 使用相同配置，先查看 `container_replica` 是否按 prefab 自动初始化，只有名称不同/特殊生命周期时按原版 OnEntityReplicated 模式补一次，不能一概要求重复设置。

`openlimit` 控制**同一容器实例同时有多少打开者**，不是全世界同类型只能打开几个。Widget 的 pos 是 UI 布局参数，不是容器实体世界坐标。参数在 require 后追加时，确认 MAXITEMSLOTS 对该容器槽数足够；不缩小其他 Mod 已扩大的值。

权限在服务端检查，itemtestfn 应兼容实际调用方数据；防自嵌套/循环嵌套并确认装备容器、打包容器和物品归还路径。给宠物加容器不能只监听 death：召回、收起、变身、despawn、移除、断线、重启分别决定掉落/转移/保存，防物品丢失或复制。不要擅改原版同名 params 影响其他实体。

`stackable.maxsize` 是主组件属性（有 setter），不是主组件 `SetMaxSize` 方法。当前 Replica 的最大堆叠档位表与数量编码是两个限制：档位使用 TUNING 五项，实际数量用两个 6-bit 字段，不能把最大默认档位 120 说成网络数量上限。任意 maxsize 仍可能因档位查不到而崩。不要将“全局占用 code=5”作为安全通用补丁，其他 Mod 可能使用同一编码；优先使用原版档位，自定义协议需双方一致及组合兼容验证。

### 袋子换人拿，拖放提示怎样跟上实际规则

希望特定角色拿着袋子时能多放一种食物，就让两端的 `itemtestfn` 保留原准入，再用同一个物品条件判断新增种类。每次判断重读袋子的当前持有者。本轮核对的 Iluneth 0.9.45 开发副本在服务端通过 `inventoryitem:GetGrandOwner()` 判断最终持有者是否为活着的露露。远端拖放则用 `ThePlayer` 和 `bag.replica.inventoryitem:IsGrandOwner(ThePlayer)` 检查本机玩家的持有关系，复用原版库存的复制状态。规则挂在此袋的容器 Replica，已有 Replica 时即可装入，并在原 `OnEntityReplicated` 正常返回后再试，按具体 Replica 防止重复包装。服务器收请求后用 `IsOpenedBy` 核对发送者，再按此刻的持有者和格位重查。地上的糖袋可以有打开者，此时并没有持有者。非房主客机经原版物品格验证，威尔逊放姜饼被拒，换露露拿同一袋后可以放入。露露重连后第一次开窗能看到此前的食物，再放冬季食物也成功。

DST 763928 原版 `candybag` 有 14 格，收万圣节糖、万圣节装饰和 `trinket_` 开头的玩具。Iluneth 0.9.45 保留同一个 prefab、布局和原规则，只给满足角色条件的持有者增加 `wintersfeastfood`。这套条件针对放入容器。袋内吃糖另查食物类型、角色能否吃和当前用途。水果蛋糕 `winter_food4` 能存进袋，但露露的袋内吃糖逻辑会跳过它。

### 包里旧食物要留着，新放进去的按现任持有者判断

交接袋子时保留已经在槽里的食物，普通放入、加到旧堆或取出再放回仍走当前 `CanTakeItemInSlot`；槽里已有同类食物不会授予加堆权限。读档是另一条实际入口。763928 的 `Container:OnLoad` 按保存记录恢复子物品，再用 `GiveItem` 放回原槽，因此仍会检查 `itemtestfn`，而这时袋子的持有关系可能还没恢复。Iluneth 0.9.45 仅在调用原 `OnLoad` 的范围内允许回填旧冬季食物，正常返回或报错都撤销临时放行。恢复后每次新增仍按当时持有者检查。763928 隔离专服实测同一只袋交给威尔逊后，旧冬食仍能取出，新增、加堆和取出再放回都拒绝。地上的袋与威尔逊身上的袋在新进程读回同一份磁盘存档后都恢复了旧槽和数量，之后仍按当前持有者接纳新物品。

763928 的读取入口为 `containers.lua:1741-1764`、`components/container.lua:447-451,979-1005,1120-1144,1254-1274`、`components/container_replica.lua:340-374` 、`components/inventoryitem_replica.lua:210-216`、`widgets/invslot.lua:100-119` 和 `networkclientrpc.lua:553-589`。Iluneth 0.9.45 的实现见 `scripts/iluneth/magic/candybag.lua` 的 `ConfigureClientContainer`、`OnBagPostInit`、`IsCandy`。Replica 初始化时序另见 [LULU-05](lulu-entry-ui-network.md)。

### 两人同时打开公用箱，怎样让指定角色放、两人都能取

营地里玩家建在地上的公用食材箱，由两名不同角色同时打开。两人照常取出已有物品，指定角色可以把额外食物放进空格或加进同种堆。服务端按本次放入者判定权限。普通鼠标换格，放入空格走 `PutOneOfActiveItemInSlot` 或 `PutAllOfActiveItemInSlot`，加进已有同种堆走 `AddOneOfActiveItemToSlot` 或 `AddAllOfActiveItemToSlot`。原版 RPC 验证发送者 `IsOpenedBy` 后把他作为 `opener` 传入这些方法，主机可直达同一组件入口。首次 `itemtestfn(self, item, slot)` 只有三个参数。若规则依赖人，就在本箱实例的方法入口暂存 `opener`，使原版首检和后续检查都能读到他。退出后恢复原上下文，拆堆、入格和拒收继续走原版。若保留鼠标换物，给两个交换入口接同样的上下文。

763928 无 Mod 专服用两个测试角色一起打开原版冰箱，验证了整堆放空格和加堆。两人都在 `openlist`，冰箱的物品归属与容器 owner 均空。首次检查时 `currentuser` 还没写；空格后续经过 `GiveItem` 再检查时它已有本次人，入箱物品已离手。加堆则直接调用 `Stackable:Put`，只拦 `GiveItem` 会漏掉它。`openlist` 用来查谁有箱子的打开权限。操作者来自这次操作的入口；建箱人、第一名打开者、箱或物品的 owner 都容易指错。

公用食材箱小样以原版盐盒规则为底，允许威尔逊另外放蝴蝶翅膀。两端共用普通物品规则，远端用 `ThePlayer` 在本箱 Replica 预检，再由服务器按实际操作者结算。快捷转移会在目标初检前设置 `currentuser`，沿该原生上下文判断。取出照常，读档只在本箱原版 `OnLoad` 回填已有槽时放行。非房主图形客机先后操作威尔逊和温蒂，另一名测试角色也在开着同一箱。原版格子操作验证了单份和整堆放空格、加同种堆。温蒂被拒后手持物和原堆保持原样，仍能取出已有翅膀。隔离专服另验证了快捷转移和保存重开后的取用。便携袋按当前持有者准入，两者的存量恢复可参照[袋里旧食物的读档处理](#包里旧食物要留着新放进去的按现任持有者判断)。

763928 源码入口见 `widgets/invslot.lua:104-189`、`networkclientrpc.lua:553-590,649-724`、`components/container.lua:617-634,1094-1144,1230-1330,1345-1356` 及 `components/inventory.lua:2513-2687`。

### 背包右键打开小货仓，原来的解绑移到窗内按钮

以普通鼠标右键、无活动物品或强制修饰键、自己的物品格和普通 Wilson 状态图为例。双方在共同加载的 Mod 入口注册以 prefab 名为键的 `containers.params`，服务端加 `container` 并调用 `WidgetSetup`。服务端设置会传给自己的 Replica，远端 Replica 构造时按 prefab 名读取本地同名布局。候选所需的标签和 Replica 状态应在远端可读。
- **动作怎么选。** 格子提示和点击分别查询 `GetInventoryActions(item)`，都取按优先级降序排过的首项。原版 `INVENTORY.container` 用 Replica 判断可打开，物品未拿在鼠标上且符合窗口条件时提供 `RUMMAGE`（优先级 −1）。普通牛铃启用 `SetInventoryDisable(true)`，已绑定时由 `INVENTORY.useabletargeteditem` 提供 `STOPUSINGITEM`（+1）。货牌小样只对自己的牛铃副本调用 `SetInventoryDisable(false)`，移除旧解绑候选所需的标签，沿用独立的 `USEITEM` 入口给皮弗娄牛绑定。远端用 `UseItemFromInvTile` 路径发所选动作，服务端先用 `CanAccessItem` 确认可访问，再重收候选并核对动作 code 和 mod 名。
- **什么时候会掉到地上。** `RUMMAGE` 会先对同一打开者执行关闭，再在打开分支检查限制、容量和物品的最终持有者。持有中的容器设置 `droponopen`，或具有 `quagmire_stewer`，会进入尝试落地的分支。带 `portablestorage` 的容器若由玩家或当前操作者正在骑的坐骑持有，可跳过该分支。原版钓具箱同时设置 `droponopen` 和 `portablestorage`。从物品格触发时，双方 Wilson 状态图还用 `portablestorage` 进入口袋翻找状态，服务端以 `keep_pocket_rummage` 参与自动关窗。货牌小样在客机和服务器构造货牌时都添加 `portablestorage`。角色状态图自行处理 `keep_pocket_rummage`。
- **按钮怎么结算。** `ContainerWidget` 调用本地的 `buttoninfo.fn(container, doer)`。参考原版打包纸容器，远端分支在 Replica 可用且不忙时发送 `RPC.DoWidgetButtonAction`，主机本地分支可直接走同一权威逻辑。763928 的旧动作编号和 mod 名仅为兼容保留，服务端用 RPC 发送者核对目标实例的 `container:IsOpenedBy(player)`，再调用服务端 Widget 的 `fn(target, player)`。配置了 `validfn` 时，调用前还会用它复查。窗口打开或物品进出时才重新计算本地按钮的启用状态。货牌小样采用常驻按钮，由权威按钮分支再查 `IsOpenedBy(doer)` 和实际持有者，并按当时 `HasBeefalo()` 的结果执行 `StopUsingItem()` 或给出未绑牛的提示。

- **怎样让已领走的货留在玩家手里。** 如果格子里已经是要交付的实物，可沿用原版整格转移。服务端的 `Container:MoveItemFromAllOfSlot(slot, destination, opener)` 会检查打开者是否打开目标容器或库存、目标能否接收，再尝试把原物送过去。目标拒收时，未取出的物品仍在原格；若已经取出、目标的 `GiveItem` 返回失败，原版会尝试将余下物品放回源槽。普通整格转移与鼠标拿起、消耗两份材料制作新产物是不同的操作。存档时 `Container:OnSave` 遍历当时槽内有效且可保存的物品。763928 货牌小样的双专服回读中，取出的三块石头与空牌分别保存在原版箱的两个槽内；洞穴换进程后仍是这个结果。满库存退回这一分支仅核过源码。

上述动作和权限依据 763928 Lua 源码及货牌小样接线，空牌与石头的回读另有本地双专服实测。检索入口为 `widgets/itemtile.lua:513`、`components/playeractionpicker.lua:78-106,257-277`、`componentactions.lua:1900-1913,2606-2621,3072-3091`、`actions.lua:1057-1156`、`prefabs/tacklecontainer.lua:93-109`、`components/container.lua:617-634,727-738,979-1005,1059-1084,1332-1411`、`containers.lua:478-488`、`widgets/containerwidget.lua:64-94,239-248,282-295` 及 `networkclientrpc.lua:527-544`。

## Mod 兼容检测

按用户指定的稳定 Mod ID 精确比较适当的启用列表/当前 ModManager 状态；显示名可能变化，本地目录与 workshop ID 也不同。教程 `string.match(name)` 同时匹配目录和显示名会出现 Lua 模式注入/子串误判，不能用作能力判定。优先检查所需 API 能力，只有具体已知冲突才按 ID 走适配；检查时机要在目标 Mod 完成加载之后。

## 当前源码检索入口与验证

- `components/combat.lua:CalcDamage/DoAreaAttack/GetAttacked`；`components/aoeweapon_base.lua:OnHit`；`components/weapon.lua:GetDamage`；`components/spdamageutil.lua`。
- `components/planardamage.lua`；`components/damagetypebonus.lua:AddBonus/GetBonus`：数值语义。
- `stategraphs/SGwilson.lua:knockback/knockedout/yawn`；`components/grogginess.lua:AddGrogginess/AddImmunitySource/RemoveImmunitySource`。
- `prefabs/foodbuffs.lua:150-208`；`components/debuffable.lua:95-149`；`util/sourcemodifierlist.lua:64-121`；`components/playervision.lua:226-261`。
- `components/rechargeable.lua:108-174`；`components/container.lua:86-96,728-736`；`components/container_replica.lua`；`containers.lua:widgetsetup`。
- `components/stackable_replica.lua:1-9,24-35,47-63,98-111`；`modindex.lua:GetModsToLoad/IsModEnabled`；`mods.lua:GetEnabledModNames`。
- `prefabs/moonrockseed.lua`；`components/builder.lua:235-301`；`components/playerprox.lua:44-59,165-180`：科技选择与纯邻近触发。

按本次机制改动选择场景。伤害检查普通/位面/护甲/PvP、主目标不重复、范围边缘和叠加来源，Buff 检查重复/到期/移除/死亡/读档，容器检查多人打开、转移、召回与磁盘重启中的相关路径。涉及网络展示、真实玩家输入和第三方 Mod 组合时另做客户端验收。

## 759671：受击入口、返回与 Hook 覆盖

核验源为 public/759671/build26148036。`components/combat.lua:570–572` 的公共 `GetAttacked` 调用 `GetAttacked_Internal(..., nil)`，没有 `return`，因此正常返回 nil；内部方法 `:574–738` 仍返回 `not blocked`，已死亡目标早退 true。两者都不能作为实际扣血成功的布尔证明。不要把所有直接伤害机械改为 `Internal(..., true)`。

759671 的 `DoAttack` 直接结算、反伤、重定向接收者与 `DoAreaAttack` 直接调用 Internal。仅包装公共方法会漏这些路径；要覆盖此收口时按当前定义保留全部参数/返回、其他 Mod 的包装及清理，只包一个收口避免双处理。`attacked/onhitother/blocked/killed` 载荷的 `from_doattack` 是调用路径标记；重定向和反伤也会传 true，不等同近战、玩家攻击或有效伤害。事件载荷与函数回调参数不能混用。

标准 `projectile:Hit` 经 `DoAttack` 进入内部链，且759671在 DoAttack 移除投射物后会跳过后续 onhit；`complexprojectile:Hit` 基类只取消并调用 prefab 的 onhitfn，实际伤害要查具体回调。不能说所有投射物都走同一路径。结算、buff触发、耐久与事件收益均需按具体调用者复核；详见 [版本核验范围](../docs/public-limits.md)。

SGwilson 的 `nointerrupt`、`canelectrocute`、`superheavyarmor` 及各分支条件影响759671受击/击退；事件被发出不证明状态机接受它。这些是源码边界，仍需针对实际目标做游戏验证。
