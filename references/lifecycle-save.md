# 生命周期、存档与恢复

适用：长期 Buff、形态、传送、父子实体、跨实体监听、存档迁移、组件移除。网络边界见 [networking-rpc.md](networking-rpc.md)。以当前 `entityscript.lua` 的调用顺序为准，不把项目经验写成所有组件通用的固定顺序。

## 按实际寿命选择进入和退出

从重复施加、刷新、取消、到期、死亡/复活、目标或来源移除、丢弃/卸下、组件移除、睡眠/唤醒、保存重载、玩家断线/切 shard 中，选出本机制实际可达且会影响资源的路径。短命本地表现不因清单存在就增加存档、跨分片或永久状态；确有硬中断的效果也不能只测正常到期。

死亡后继续计时、暂停还是清除，以及重启后是否保留，都是玩法决策；从项目已有约定取值，不把原版某一种 Buff 的规则强加给所有 Buff。例如“死亡继续计时、复活保留剩余效果”可以是某个项目的要求，但不是本技能的默认规则；重启策略另外核对该项目设计与保存实现。

## 所有权与对称清理

| 申请/注册 | 对称解除 | 注意 |
|---|---|---|
| `listener:ListenForEvent(event, fn, source)` | 同 listener、event、fn、source 的 `RemoveEventCallback` | 匿名函数若要提前移除，应先保存引用 |
| `WatchWorldState` | `StopWatchingWorldState` | 初次绑定主动读状态 |
| task 字段 | `Cancel()` 并清空字段 | 刷新前取消；回调运行后清空；防止旧回调结束新一轮效果 |
| `SetModifier(source, value, key)` | 同 source/key 的 `RemoveModifier` | 不恢复成硬编码 1，不清其他来源 |
| 替换函数/标量 | 仅仍为自己写入值时恢复 | 保留原函数参数、返回值；共享布尔需要明确多来源策略 |
| 全局输入 handler | 保存返回 handle，`handle:Remove()` | Widget/玩家失效不会自动移除所有全局注册 |
| SG 临时状态 | `onexit` 撤销本状态拥有的变化 | 中断、死亡、超时也会退出，不盲目覆写新形态 |

实体 `Remove()` 已有 `RemoveAllEventCallbacks`、`CancelAllPendingTasks` 以及组件 `OnRemoveEntity` 通知。不要虚构“实体销毁不会清理任何监听/任务”。但 Buff 提前停止且实体还在、组件单独移除、把任务挂在玩家而不是 Buff、全局表保存回调等情况，仍需显式解除。`RemoveComponent` 调 `OnRemoveFromEntity`，不等于移除宿主实体。

单个周期任务每次刷新只应有一份。延迟创建 FX 的任务也要登记：取消/移除发生后，不得稍后重新生成旧 FX。同一资源确有多个清理出口时，按实际句柄与归属处理已经释放的情况；一次清理标记不能挡住新一轮资源的释放。外部删除 Buff/目标时也要清本功能仍持有的来源与缓存，使下一次施加可重新建立。

父子关系要区分 `EntityScript:AddChild` 跟踪与 `entity:SetParent` 引擎父级。检查实际使用路径，不能只见 parent 就宣称所有 Lua 自持引用和外部任务都会自动清除。

## 保存签名与加载顺序

| 层 | 保存 | 加载 | 引用修复 |
|---|---|---|---|
| Component | `OnSave()` 返回 `data, refs` | `OnLoad(data, newents)`，多数只需 data | `LoadPostPass(newents, data)` |
| Prefab | `inst.OnSave(inst, data)` 写入传入 data，可返回 refs | `inst.OnPreLoad(inst, data, newents)` / `inst.OnLoad(inst, data, newents)` | `inst.OnLoadPostPass(inst, newents, data)` |

768513 的 `entityscript.lua:1972–2022` 中，`SetPersistData` 先检查外层 `data.add_component_if_missing`。外层标记和组件记录自己的同名标记都存在，才会在 prefab `OnPreLoad` 前补齐缺失组件。只带内层标记的旧档，在遍历组件记录时才补装。随后分别调组件 `OnLoad`，最后调 prefab `OnLoad`。**组件之间没有可依赖的固定加载顺序。**

另查宿主是否实际调用 `LoadPostPass`。它按本次存档中的键寻找当前组件的同名方法，最后调用 prefab `OnLoadPostPass`。新增组件没有对应存档键时，别指望其 postpass 一定运行。新档和缺字段的旧档都要有可用的构造默认值。

若形态组件改变血量上限：保存足够恢复的数据（比例/合法基准等），`OnPreLoad` 提取迁移输入，在全部相关组件加载后统一恢复。不要依赖形态一定先于 health 加载，也不要为了刷新 HUD 给零血尸体正向 `DoDelta`。是否保存形态、死亡记录如何迁移按玩法和原版死亡流程决定。

保存纯数据，不保存 EntityScript、Component、function、task、userdata 或循环表。跨实体引用保存记录 GUID 并返回 refs；postpass 用 `newents[saved_guid].entity` 解析，缺失目标须安全降级。`entitytracker`、`teleporter` 是可检索范例；跨端 GUID 与存档 GUID 映射不是同一协议。

Buff 的 `persists=false` 不等于一定不存档：当前 `debuffable:OnSave` 会把所持 Buff 的 `GetSaveRecord()` 嵌套保存；`keepondespawn` 管理 `RemoveOnDespawn` 的保留策略。二者都不能直接等同“死亡保留”或“离线继续计时”。

存档 schema 有缺字段默认值；大改结构时加版本，逐版幂等迁移。遇到未知未来版本不要静默覆盖成旧结构。确需跨读档恢复的任务才保存剩余时间并重建。读档可能先产生构造期任务，恢复时必须交接，避免双份。

## Sleep、时间和回滚

游戏时间任务、静态时间任务、组件更新、实体睡眠、玩家离线是不同概念。先读组件的 `OnEntitySleep/OnEntityWake/LongUpdate`，再决定计时是否继续。`SetCanSleep(false)` 不能当作已睡实体必然已唤醒的证明；测试应读取状态并通过实际有效操作建立前提。

`LongUpdate(dt)` 是引擎按场景调用的时间补算，不等于自动按现实离线秒数推进所有 Buff。不要对同段时间同时正常更新和补算两遍。回滚恢复旧存档，之后相关操作可能再次发生。仅在同一逻辑提交可能重试且副作用未全部回滚时，按业务要求防止重复奖励、消费、生成或旧世界补刷。承诺“恰好一次”必须说明提交边界和可回滚范围。

## 传送关闭必须等待抵达完成

`Teleporter:Target(other)` 只建立方向，双向虫洞需要两边建立。控制台跨次调用的临时变量与 Mod 的局部变量作用域不同；不能推广为“Mod 变量不可 local”。管理员控制台必须确认在服务器执行。

临时出口可能持有玩家抵达、镜头恢复等任务。到期时先关闭新入口，再按原版 `pocketwatch_portal.CloseExit`：`IsBusy()` 为 false 才删除出口，否则只登记一次 `doneteleporting` 监听继续等待。直接 Remove 出口会取消其 pending tasks。配对入口删除、超时关闭和外部删除均要纳入测试。

## 跨分片迁移与抵达

762172 的[迁移研究 EXP-WORLD-003/004](../knowledge/research/native-mechanisms/world_shard-452de4ff6dd7.json)把迁移分为激活、颜色 tween、静态任务、角色及公共 OnDespawn、会话保存请求、Remove 和 StartMigration。激活返回与后续迁移完成分开观察，日志保留来源与目标 shard 的字段方向。

抵达按已有 GUID 实体、迁移 preload、当前 shard、已登记门和可选坐标继续分支。`SpawnAtLocation` 对同源 worldid 保留输入位置，跨源时依次考虑门、显式坐标与默认位置；临时迁移字段在玩家 Teleport 前清理。排查重试时明确是重放完整恢复记录还是只重试落点，先核对已经执行的副作用。

## 验证证据分层

- 纯 Lua/替身：迁移、函数签名、幂等和清理；不能证明引擎保存或渲染。
- 专服真实实体：组件加载、Buff/传送/死亡调用链；假玩家没有账号，不证明真实重连。
- 同一隔离世界两次独立进程：实际 SaveGame 回调、保存文件、再次启动后的值与引用，才是磁盘重启验证。
- 真实账号、远端客户端、跨 shard、预测与延迟：单独执行并报告；未做就列待验。

测试先断言前提：实体有效且已初始化、确实 awake、实际进入指定形态、已离开无敌出生状态、健康组件确实死亡，再断言结果。不能把夹具未触发流程的失败算成产品 bug，也不能用“没有异常”替代目标断言。

## 当前源码检索入口

- `entityscript.lua:670–685,1214–1261,1540–1568,1738–1805,1936–2022`：组件退出、事件/任务、保存和顺序。
- `components/debuff.lua:28-56`；`components/debuffable.lua:39-48,72-149`：刷新、detach、despawn、嵌套存档。
- `util/sourcemodifierlist.lua:64-121`：按 source/key 管理、实体来源移除的自动清理。
- `components/teleporter.lua:325-347,349-423`；`prefabs/pocketwatch_portal.lua:157-163`：在途计数、配对和保存、延后关闭。
- `components/timer.lua`、`components/entitytracker.lua`：剩余时间及存档引用范例。

相关工程案例：[同步回调后执行权、已提交业务的表现尾段](lulu-clocks-sound.md)，按其中的项目条件与验证范围使用。

涉及唯一物品预约与实体化后的失败恢复，另读 [事务与配料案例](lulu-transactions-crafting.md)；其中替身协议测试不证明真实双分片恰好一次。

跨多个子系统设计职责、状态归属和恢复路径时，先看[复杂 Mod 架构指南](complex-mod-architecture.md)；局部修复按本专题处理，无需全局重构。

组件任务取消与实际消费者见[资源归属](component-task-ownership.md)；旧 GUID 接线、嵌套保存和恢复副作用见[保存与恢复架构](save-recovery-architecture.md)。

## 石头火坑的火焰偏移与读档

**火焰偏到一边，烧光后添木头或重新进档又回到正中。** 先确认石圈主体是 `firepit`。石头火坑归零时灭掉这轮火，仍可添燃料并在燃料档转正时点燃。地上的 `campfire` 归零后停止接收燃料，退出存档并消退。需要保留的选边结果属于每座可续燃的火坑或其权威组件。若选边是独立设置，保存可序列化的选项或相对坐标，给旧档缺项采用默认值。若偏移完全由皮肤决定，应沿已保存的皮肤身份恢复其派生配置。

**新火焰读配置，已有火焰重新跟随。** `burnable:SetFXOffset(x, y, z)` 替换这次的偏移值，`SpawnFX` 会把它加到每条 `AddBurnFX` 登记上。普通石头火坑登记 `campfirefire` 跟随 `firefx`，基准是 `(0, 25, 0)`。换方向时写入新偏移，调用 `FixFX()` 让当前匹配 prefab 且带 `Follower` 的火焰重新 `FollowSymbol`。没有火时保留这份配置即可，下次点燃时会使用它。对没有 Follower 的子体，应另查实际位置更新路径。

**恢复时同时覆盖这两条路。** 子火焰由 `SpawnFX` 生成并标记 `persists=false`，应恢复火坑自己的数据。原版火坑的 `OnSave`、`OnLoad` 保存和恢复待出木炭，`fueled:OnLoad` 又可在 prefab `OnLoad` 之前改变燃料档与火焰。保留原回调及其参数、返回值，在读回选项后同时设置配置并刷新当时已有的火焰。需要在组件加载时就带偏移，可在 `OnPreLoad` 恢复配置，同时检查构造阶段已经生成的火。客机左右、跟随画面和光照仍以实际图形视角核验，子体的 `Transform` 坐标无法直接给出屏幕上的火焰位置。

原版石头火坑换皮也写 `SetFXOffset` 并重启火焰，清皮会清掉该字段。若同时支持独立选边和换皮，需在应用入口明确如何组合两份偏移，换皮、清皮后按同一规则重算。765609 更新的是地上营火的换皮与清皮，改由 `fxdata[1]` 的登记偏移和 `FixFX` 生效。765779 的 Lua 与 765609 一致。以上为普通地表的 765779 源码路径。见 `scripts/prefabs/campfire.lua:46–65`、`scripts/prefabs/firepit.lua:52–69,108–122,196–222`、`scripts/components/burnable.lua:170–173,496–558`、`scripts/prefabskin.lua:2365–2447`。保存顺序见本页[保存签名与加载顺序](#保存签名与加载顺序)，历史 Follower 合同可查 `EXP-PRES-007`。
