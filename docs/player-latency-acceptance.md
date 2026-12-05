# 客机延迟补偿的远端验收 · 黄杖施法挨打后还能走吗？

以原版 Wilson 持黄杖 `yellowstaff` 对陆地空点右键释放 `CASTSPELL` 为具名样例。施法前先用同一名角色跑动、转向、松键，再比较预测开关对动作起手、实际提交、打断和恢复的影响。黄杖的第 53 帧才提交，一次非末次成功生成一颗 `stafflight`，服务器扣 1 次使用次数。正常 Wilson 持有同一把杖时，该次有一个 `-TUNING.SANITY_MEDLARGE`（20）的理智变化。

这条链的 Lua 入口最初在 `762172` 核对，本页引用文件在 `763928` 逐字节相同。下面先列 763928 双端运行结果，后列扩展场景的复跑步骤和预期。[版本核验](version-763928.md) · [黄杖动作链](../references/chain-active-skill.md) · [测试证据等级](../references/testing-release.md)

## 763928 双端实测

2026-11-24，一个独立图形客户端加入同版本地回环专服，选用 Wilson 和一把 20 次的原版黄杖。隔离夹具为客机提供方向、地面光标和按下、松开的控制状态，调用原版动作拾取与 `PlayerController:OnControl`。预测预演、网络发送、服务器状态图和物品结算照常运行。两轮均先移动、转向，再执行正常施法、受击打断、移动恢复和施法重试。

| 预测设置 | 客机组件与专服原始字段 | 首次施法 | 第 53 帧前受击 | 恢复移动及重试 |
| --- | --- | --- | --- | --- |
| Predictive | 客机有 locomotor 和 SG，专服字段为 `true` | 杖少 1 次，新增 1 颗星 | 掉 5 血，进入 `hit`，起手 FX 和灯移除，耐久和星数均无变化 | 移动约 5.92 世界单位后停稳，重试再扣 1 次、生成 1 颗星 |
| None | 客机移除 locomotor 和 SG，这次专服字段为 `nil` | 杖少 1 次，新增 1 颗星 | 同样掉 5 血、清除特效，耐久和星数均无变化 | 移动约 5.92 世界单位后停稳，重试再扣 1 次、生成 1 颗星 |

打断后的采样里，两轮待执行动作都已清空，控制器都已恢复。开启预测的一轮，专服在 `funnyidle` 状态等待下一次输入。它带 `idle` 标签，同样能接续移动。专服的 `remote_predicting` 初始值为 `false`，远端切换时直接保存传入值。检查“已关”应按 Lua 假值判断，同时记录原始值。这能避免把已恢复控制的玩家误报为失败。见 `scripts/components/playercontroller.lua:93,5923–5938`、`scripts/stategraphs/SGwilson.lua:4421–4422`。

本轮能回答“打断后能否再走、再放一次会不会重复扣费”。恢复输入按预设延时送入，最早可走的精确帧数、物理键鼠手感、第二名观察玩家、指定往返延迟、重连重启和性能分位数仍需另测。

## 测试角色与环境

1. 新建无 Mod 的临时单分片地表专服，使用独立存储根和临时集群，保留当轮的专服日志。客户端用相同版本的独立图形端、独立私有配置和无 Mod 环境。A 端实际加入专服并选 Wilson。B 端为独立加入同一分片的观察玩家，站在能看到 A 与目标点的位置，不操作 A，也不施其他法术。
2. 单机可先用 `127.0.0.1` 回环专服和一个图形端完成 A 的预测开关、移动、施法和打断。两台机器时使用已授权的私有 LAN 专服地址和端口，观察端单独留录像与日志。主菜单本地控制台可输入 `c_connect("127.0.0.1", 11012)`，将地址和端口替换为实际分配值。在线服按游戏要求先认证。
3. 选白天开阔陆地，避开敌人、船、建物、可点目标和已有星体。清空鼠标所持活动物品，用键鼠。A 等出生无敌结束，保持健康且非幽灵。管理员提供一把原版满耐久黄杖，A 放到手部栏。独立专服控制台可用实际 A 的 `userid` 给物品。

   ```lua
   for _, p in ipairs(AllPlayers) do print(p.userid, p.prefab) end
   local p = assert(UserToPlayer("A的userid")); local item = assert(SpawnPrefab("yellowstaff")); p.components.inventory:GiveItem(item)
   ```

4. A 在 Options 中把 `Lag Compensation` 设为 `Predictive`（开）或 `None`（关），应用后回到游戏。等本地分支和专服状态到位再开始。A 的 **Local** 控制台和专服原生控制台分别执行下面各自的一行。关闭控制台再采样。开时记录客户端 locomotor、SG 存在且专服 `remote_predicting=true`。关时客户端这两个对象移除，专服字段在 Lua 条件中为假，保留实际打印的 `false` 或 `nil`。B 保持其个人设置固定。

   ```lua
   -- A 的 Local 控制台
   print(TheWorld.ismastersim, Profile:GetMovementPredictionEnabled(), ThePlayer.components.locomotor ~= nil, ThePlayer.sg and ThePlayer.sg.currentstate and ThePlayer.sg.currentstate.name, TheNet:GetAveragePing())
   -- 专服控制台
   local p = assert(UserToPlayer("A的userid")); print(p.components.playercontroller.remote_predicting, p.sg.currentstate.name)
   ```

   菜单应用和持久设置见 `scripts/screens/redux/optionsscreen.lua:763,947,2055–2065`、`scripts/strings.lua:11093–11095`。客机挂载/拆除及 RPC 见 `scripts/prefabs/player_common.lua:877–944`、`scripts/networkclientrpc.lua:954–963`、`scripts/components/playercontroller.lua:5923–5938`。直连见 `scripts/consolecommands.lua:474–483`。

## 同一条输入序列

每组都使用同一场地、角色、装备和画质，在空地用两个地面标记划定相同线路。先跑低 RTT 基线，再在同一私有测试链路上添加一档可测延迟，如双向各加 60 ms。记录实测 RTT 及已知的时延、抖动、丢包配置。每档下交替运行开、关，以免一边总遇上不同世界负载。施法类每轮另选附近没有星体的干净目标点，给相邻目标留 4 个世界单位以上。始终确认右键提示是施法。

| 操作 | A 端记录 | 专服与 B 端记录 |
|---|---|---|
| 跑动与停止 | 面向标记，按住一个方向约 1 秒，转至另一方向约 1 秒后松开。记录首个可见运动、转向、最后停点、回拉次数和幅度。 | 专服记录起止位置，B 录角色运动与收敛位置。另做一次靠近同一障碍的直行，保留真实位置纠正的画面。 |
| 正常提交 | 停稳，单次右击近处空地，不重复按键。录像标记按键、起手、星体/灯光出现、耐久刷新和再次移动。 | 第 53 帧之前耐久与星数无变化，完成后同一杖少 1 次、目标出现一颗星。独立理智变化取服务器事件或执行前后近距离采样，避免把环境/星体理智光环计作单次扣费。B 录实际施法与星体。 |
| 执行前打断 | 正常右键起手，由专服在 `castspell` 进入后约 0.25 个模拟秒触发一次受击。等受击动画结束，按方向键，再用另一干净点重试正常施法。 | 记录确在第 53 帧前触发、进入 `hit`、退出 FX 和灯的移除、无星、无耐久消耗，以及动作槽清理和 controller 恢复。B 录中断以及重试成功。受击未进入 `hit`、迟到或起手失败的轮次分别标记并重跑。 |
| 松键对照 | 单击右键后立即松开，保持其余输入空闲。 | 用服务器状态、星体与次数判断提交。右键松开只释放控制位，受击离开 SG 才是上行打断用例的实际触发。 |
| 重连与存档 | A 正常退出到主菜单并重新进入同一分片。也可令 B 在已生成星体之后才进入并走近目标。验证存档恢复时另跑保存后重启同一临时集群、用同一身份登录。 | 重连前后查询 A 的同一物品剩余次数、目标位置仍在寿命内的一颗星及其 `extinguish` 剩余时间。观察初次复制和预测设置恢复，确认登录/加载没有再次扣费或重放起手。保存重启独立登记。 |

普通预测预演和权威提交分别在 `scripts/stategraphs/SGwilson_client.lua:4045–4072`、`scripts/stategraphs/SGwilson.lua:16170–16287`。释放右键见 `scripts/components/playercontroller.lua:4981–5123`。受击来自 `scripts/components/combat.lua:570–574,715–720`，普通 `hit` 分支和清动作见 `scripts/stategraphs/SGwilson.lua:1877–1971,12715–12743`。次数、理智和独立星体定时器见 `scripts/prefabs/staff.lua:204–217`、`scripts/prefabs/staff_common.lua:788–805`、`scripts/prefabs/stafflight.lua:183–186`、`scripts/tuning.lua:208–209,2036`。基线保留至少 2 次使用次数，末次消耗删除物品并影响后置 owner 的读取，单独按原版动作链验收。[黄杖的末次结算与星体恢复](../references/chain-active-skill.md)

## 专服读数与可控打断

下面都在**专服原生控制台**执行。用实际 A `userid` 和目标点附近的世界 X/Z 替换示例值。若需要校准目标 X/Z，A 在本地控制台用 `print(TheInput:GetWorldPosition():Get())` 打印当时指针所指的世界位置，再关闭控制台并重新对准附近相同空点。单次星体查询放在操作完成后，避免高频扫描改变性能样本。

```lua
local p = assert(UserToPlayer("A的userid")); local s = p.components.inventory:GetEquippedItem(EQUIPSLOTS.HANDS); local uses = s and s.components.finiteuses; print(p.prefab, s and s.prefab, uses and uses:GetUses(), p.components.sanity.current, p.sg.currentstate.name, p:GetBufferedAction())
local x, z = 10, 20; for _, e in ipairs(TheSim:FindEntities(x, 0, z, 2, {"heatstar"})) do if e.prefab == "stafflight" then print(e.prefab, e.GUID, e.components.timer:GetTimeLeft("extinguish")) end end
```

隔离服可以用这段服务器命令预置一次受击。把整段作为一条控制台命令，替换 A 的 ID。成功命中 `castspell` 后即解绑。15 个模拟秒后还未起手也会解绑。该探针使用原版受击与状态处理，产生 5 点测试伤害，限临时存档。实际右键输入仍由 A 完成。

```lua
local p = assert(UserToPlayer("A的userid")); local f; local expire; f = function(inst, data) local a = inst:GetBufferedAction(); if data.statename == "castspell" and a and a.action == ACTIONS.CASTSPELL and not a.target and a.invobject and a.invobject.prefab == "yellowstaff" then inst:RemoveEventCallback("newstate", f); expire:Cancel(); inst:DoTaskInTime(.25, function(actor) if actor.sg.currentstate.name == "castspell" and actor.sg:GetTimeInState() < 53 * FRAMES then print("yellowstaff-hit", GetTime(), actor.sg:GetTimeInState()); actor.components.combat:GetAttacked(nil, 5) end end) end end; expire = p:DoTaskInTime(15, function(inst) inst:RemoveEventCallback("newstate", f) end); p:ListenForEvent("newstate", f)
```

`newstate` 在状态 `onenter` 完成后推送。要精确验证瞬时 FX/灯释放，可在同一回调中保存 `inst.sg.statemem.stafffx`、`inst.sg.statemem.stafflight`，在受击后的专服采样中分别查询 `IsValid()`。客户端录像记录灯何时消失，专服状态读数核对权威退出和动作槽。以上只用了控制台、一次性监听及任务，整轮结束后关闭临时服即可。保存恢复组可在专服以 `c_shutdown()` 保存并关闭，重启同一临时存储根。对比关闭前与重登后的 `extinguish` 读数，再另起新成功施法以验证控制器恢复。源码见 `scripts/stategraph.lua:580–599`、`scripts/consolecommands.lua:167–197`、`scripts/components/timer.lua:95–106,122–142`。

## 延迟与性能证据

- 给每轮一个编号。保存版本与 Mod 清单、链路与延迟条件、预测开关、服务器读数、A/B 各自的录像和日志。至少保留一轮完整成功、一次第 53 帧前中断和一次重试。原始时间分别标成 A 端、B 端或服务器时钟。恒定帧率录像按帧差换算毫秒，其他录像使用帧时间戳。跨端相减须先校时或用共同标记对齐。`GetTime()` 是游戏侧时点，精确事件排序用同一端时钟。
- 记 A 端输入→首个可见反馈、输入→星体可见，分别记 B 端首次看到起手与结果。移动取启动/转向的画面帧、纠正次数、位移和最终收敛位置。同一事件在 A 与 B 的表示可处于不同网络阶段。
- 稳定采样时可在 A 的试跑前后读 `TheNet:GetAveragePing()`，保留原始值并记录是否有效。原版 HUD ping widget 也读此值，负值在显示时归零。需要测本轮 UDP 的包数/秒和字节数/秒时，在私有测试链路上按本轮双向地址与端口过滤，记录采集窗口与样本数。包数量不能推出某段 Lua 的 RPC 次数。要分析 RPC 时，应按消息类型单独计数，或另开受控插桩轮。源码见 `scripts/widgets/ping.lua:22–35`。[网络与 RPC](../references/networking-rpc.md)
- 同时记录 A 端帧时间及尖峰、专服 tick 耗时与实际更新次数。先采同场景无动作基线，再用相同路线、固定输入次数与时长做预测开关对照。记录分辨率、帧率限制、角色数、镜头和录屏开销。帧时间采正在使用的帧呈现工具原始数据，专服采游戏 profiler 或已经校准的服务器观测。面向 Mod 优化时再按热点补更新次数、范围查询扫描量、临时分配或网络字段变化次数，控制台调试输出与正式性能采样分轮。
- 定量比较可从每条件 10 次动作与固定时长跑动开始，以 p50/p95 和异常样本数记录，样本少时保留原始样本、范围和条件。需要定位跨端问题时，先用阶段证据判断瓶颈，再在同一复现场景下采 profiler。`scripts/update.lua:39–76,226–294` 提供 RPC queue、组件更新、SG、Brain 等 Lua profile 区域。没有相应采集就把该项记为未测。[性能验证](../references/testing-release.md#架构简化与性能优化)

最小运行切片是一台专服、一个真实图形端、回环链路、Predictive 启用和停用各一轮跑动加右键，随后一次服务端可控受击和成功重试。观察客户端、带实测 RTT 的高延迟、保存并重启及性能数据均需有相应独立证据才可登记为已验证。
