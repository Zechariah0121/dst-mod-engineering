# 人物延迟补偿与两端状态图

适用于沿用原版 `wilson` / `wilson_client` 的普通人形玩家，重点是自定义 Action、服务器打断和远端移动取消。行号对应本机 Steam DST `762172` 的 `data/databundles/scripts.zip`，SHA-256 为 `733a0f7f97ace5a76aa5acee95405a6ec01697d93d844eeb4ecce7c001306980`，以下路径均相对于包内 `scripts/`。证据为 Lua 静态核对，原生预测与回滚细节、网络时序以及实际客户端表现需各自取证。相关 Core 条目为 `NC-N003-INT-04`、`NC-N003-INT-05`、`NC-N003-INT-08`、`NC-N003-INT-09`，沿用各条的历史 Scope 和 Coding HOLD。

## 玩家打开或关闭 Lag Compensation 时

- **服务器权威端**在角色构造时装配 `embarker`、`locomotor` 和 `SGwilson`。远端设置通过 `SetMovementPredictionEnabled` RPC 交给服务器 Controller。每次接受设置会更新 `remote_predicting`、停止并清理 locomotor、调整平台跳跃及重置远端控制。开关值改变时才增删 `newstate` 监听，发布当前状态或将 `currentstate` 清零。见 `prefabs/player_common.lua:2611–2615,2678–2682,2882–2885`、`networkclientrpc.lua:954–963`、`components/playercontroller.lua:5912–5941`。
- **拥有该人物的远端客户端**选择 Predictive 后，在 `USE_MOVEMENT_PREDICTION` 开启且本地 locomotor 尚未安装的分支，先装 `embarker` 和 `locomotor`，再挂 `SGwilson_client`、接取消事件并开启实体预测。切到 None 时解除监听，清动作和 SG，清 Controller 的 locomotor 引用，卸载两个组件并停止物理。开关 RPC 在零延迟任务里发送，旧的待发任务先取消。远端无预测及旁观副本可能没有本地 SG 或 locomotor，访问前按实际对象归属判断。见 `strings.lua:11093–11095`、`screens/redux/optionsscreen.lua:947`、`prefabs/player_common.lua:870–944,990–1034`。

## 按症状查标签和消费方

| 机制 | 在这条链路里的作用 |
|---|---|
| `busy` | 权威端的 `IsBusy()` 读 SG 标签。客户端还读实体 `busy` 及 classified 的暂停帧。客户端 `CanLocomote()` 另查本地 locomotor、SG `busy`、实体 `pausepredict`、暂停帧及原生 `CanPredictMovement()`。权威端 `CanLocomote()` 直接返回真，具体状态仍由 SG 和动作路径决定。见 `components/playercontroller.lua:760–777`。 |
| `pausepredict` | 服务器给当前状态添加该标签后，远端有实体标签门禁。需要远端收到通知后立即清理现有预测时，原版另走 `RemotePausePrediction(frames)`，强制 classified 发 dirty。父角色有 HUD 时，客户端取消旧任务，正帧数才安排经过 `frames * FRAMES` 后本地清零，收到 0 也会发取消事件。原版预测组件把事件即时转发为 `sg_cancelmovementprediction`，默认进 `idle("cancel")` 并停止、清理移动与缓冲动作。当前状态可用自身 handler 处理该事件。见 `components/playercontroller.lua:574–578,760–777`、`prefabs/player_classified.lua:16–25,637–653`、`prefabs/player_common.lua:870–875,905–906`、`stategraph.lua:463–471`、`stategraphs/SGwilson_client.lua:1033–1037,1110–1131`。 |
| `nopredict` | 可由服务器 SG 映射为实体标签，客户端进入预测 idle 时会据此走停止、清除分支。原版 Lua 也会调用原生 `CanPredictMovement()` 做门禁，具体引擎判定只以可观察行为验证。见 `stategraph.lua:501–523,558–566`、`stategraphs/SGwilson_client.lua:1043–1066,1110–1122`。 |
| `autopredict` | 这是下游读取本地预测值的条件之一。例如客户端 `IsDoingOrWorking()` 在有 SG 且实体带该标签时只看本地 SG。人物 locomotor 的非骑乘、带 classified 分支，仅在此标签和本地 `predictrunspeed` 同时存在时选该预测值，否则读同步值。按具体消费者判断其作用。见 `components/playercontroller.lua:2069–2081`、`components/locomotor.lua:101–114`。 |
| `overridelocomote` | 普通 SG 的通用 `locomote` handler 给状态自有 handler 让路。`busy` 时还要接远端移动取消，需要服务器状态消费 `locomote`，并按拟支持的输入开 classified 上的 `busyremoteoverridelocomote`（方向）或 `busyremoteoverridelocomoteclick`（左键）。远端发请求时分别检查对应标志，服务器接收还检查远端 Controller 模式、权威 SG 的 `overridelocomote` 以及控制门禁，再投递带 `remoteoverridelocomote` 的事件。原版 `abyss_drop` 在进入时开方向标志，按状态时机处理输入，退出清标志。见 `stategraphs/SGwilson.lua:1818–1827,13785–13803,13836–13864`、`stategraphs/SGwilson_client.lua:1043–1050`、`components/playercontroller.lua:3033–3048,3824–3836,3970–4004,4884–4889`、`networkclientrpc.lua:469–478`。 |

原版 `startle` 可用于区分状态时间和暂停通知。活人收到 `snared` 以 snap 方式入态，加 `nopredict`。收到 `startled` 则加 `pausepredict`，且由 Controller 发取消预测通知。普通站立人形的状态计时为 9 帧，传参走 `nil`，Controller 发出 **0 帧** 仍触发取消。骑乘或变身的 `hit` 表现走 6 帧，通知也发 6 帧。两条入态路径均在服务器停 locomotor、清缓冲动作，状态超时回 idle。上述帧数只描述该原版状态。见 `stategraphs/SGwilson.lua:1976–1986,12879–12916`、`components/playercontroller.lua:574–578`、`prefabs/player_classified.lua:637–653`。

特殊预测字段按调用点理解。`nopredict_client` 是原版 WX 旋转客户端状态在确认服务器状态且 `FlattenMovementPrediction()` 成功后手动加的实体标签。同一分支停止并清除本地预测，该状态正常退出时恢复预测标志并移除标签。常规自定义动作可先沿用预览、交接和失败退出。涉及 fast-forward 时，`StartAction` 读当前 `statemem.no_predict_fastforward` 或缓冲动作 `options.no_predict_fastforward` 来跳过那次推进，并检查 Controller 的 `remote_predicting` 与 `remote_authority`。状态定义同名字段被另行保存到 SG 实例字段，所引推进分支读取的是前两处。见 `stategraphs/SGwilson_client.lua:8505–8537,8581–8593`、`stategraph.lua:232–243,430–449,568–577`。

## 同一张图内切状态与替换整张图

- `inst.sg:GoToState(name, params)` 在当前 SG 查目标。有效目标先使旧状态执行 `onexit`，再重置 `statemem`、标签、计时及 timeline，最后执行新态 `onenter`。同名重入也走这条路径，图实例的 `mem` 继续存在。见 `stategraph.lua:529–600`。
- `SetStateGraph` 将旧实例移出管理器，创建新实例并进入默认态。图实例的 `mem` 重新创建。旧实例移除会清排队的 SG 事件，该调用链没有执行旧状态的 `onexit`。`ClearStateGraph` 同样直接移除实例。若由自定义状态持有外部任务、监听、效果或临时标志，换图及卸载入口也要有对应清理。见 `entityscript.lua:1174–1196`、`stategraph.lua:82–103,333–345`。
- SG 标签用 `HasStateTag` 读取，实体标签用 `HasTag` 读取。权威端或无 Network 的实体会按白名单投影选定标签，`GoToState` 和 `AddStateTag` / `RemoveStateTag` 都受此条件约束。白名单含 `busy`、`moving`、`pausepredict`、`nopredict`、`autopredict`，自定义标签和 `overridelocomote` 留在 SG 层。远端决策若需要自定义权威数据，明确用已有同步量或另设同步字段。见 `stategraph.lua:501–523,550–566,602–614`。

## 接自定义动作时

在 768513，`components/playercontroller.lua:5819–5836` 的 `RemoteBufferedAction` 检查 classified 和控制器启用状态，随后依次发 `pre_remotebufferedaction`、按需补发走位、调用 `preview_cb`。禁用时只清预测走位标记。排查重复扣费时分开记录本地预演、实际发包和服务端提交。

滑行中按下技能还要查 `components/locomotor.lua:473–491,721–755,782–851`。存在漂移时，停步分支仍可写入漂移速度。查看 `IsDrifting()`、谁设置或清掉漂移、是否在远端预测分支，再判断角色位移是否异常。不要在普通技能退出时统一清零其他效果维护的速度。

1. 先接通服务器 `wilson` 的 ActionHandler、状态和结算点。需要本地预览时再给 `wilson_client` 注册对应 ActionHandler 和客户端状态，使用 `AddStategraphActionHandler` / `AddStategraphState`。按正常输入走一遍 Action。以主键点击为例，有预测组件且通过 `CanLocomote()` 时，非 `WALKTO` 动作可走 `preview_cb`，无预测组件时走 `non_preview_cb`。在有 SG 动作表、该非 instant 动作在客户端没有 handler 的情况下，原版可走通用 `previewaction`。独立按键或自定义 RPC 的 Mod 应追自己的输入入口。见 `modutil.lua:517–533`、`components/playercontroller.lua:4545–4555,4632–4647,4857–4878`、`stategraph.lua:405–428`、`stategraphs/SGwilson_client.lua:2175–2199`。
2. 客户端预测状态按需要提前播放表现，并调用 `PerformPreviewBufferedAction()` 让 Controller 走对应请求。该调用通过 `ispreviewing` 标记该缓冲动作的预览。服务器在确定的结算帧检查当前动作、资源及目标，再由服务器执行 `PerformBufferedAction()` 或相应权威提交路径。扣费、冷却、伤害、生成和存档状态放在权威侧。见 `entityscript.lua:1597–1632,1679–1703`、`components/playercontroller.lua:5753–5766`、`stategraphs/SGwilson.lua:8026–8072`。
3. 客户端若用 `ServerStateMatches()` 判定交接，显式声明服务器可确认的状态名。它比较 `server_states` 哈希集合与 `player_classified.currentstate`，确认到的是服务器当前状态，业务成败仍由结算结果决定。原版 `chop_start` 同时认 `chop_start` 和 `chop`，匹配后还要等 `FlattenMovementPrediction()` 返回真才转到 `idle("noanim")` 并清旧状态缓存。另有动作消失及超时退出。快速重复动作时检查旧确认与新请求能否分开。见 `stategraph.lua:232–243,568–577,764–767`、`prefabs/player_classified.lua:1611`、`components/playercontroller.lua:5912–5939`、`stategraphs/SGwilson_client.lua:246–250,1123–1131,2201–2236`。
4. 为自己持有的表现、动作和标志覆盖成功交接、请求失败、取消、超时，以及实际可达的预测切换和角色退出。清理缓存动作前比较对象身份，避免清掉新动作。验收分别看远端预览、服务器是否入态及实际结算次数、取消后是否能继续移动和使用下一次动作。主机可先排逻辑，再用独立远端客户端分别以 Predictive / None 复测，具备条件时记录延迟并测试连续动作、前摇移动取消与服务器打断。见 `stategraphs/SGwilson.lua:8065–8071`、[远端验收](../docs/player-latency-acceptance.md)。

技能自身存在逐帧轮询或定时任务时，再看[人物技能更新频率](player-skill-update-budget.md)。
