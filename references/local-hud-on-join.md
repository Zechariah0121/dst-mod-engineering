# 玩家刚进房或重新打开界面，怎样把规则和结果给本人看？

一条玩法可以同时需要三样东西。进房的人要知道这局的规则，动手的人要看到自己的结果，晚到的人还要查到大家已经创造的纪录。先分清谁知道这件事、谁要收到它，以及之后再来的人需不需要重新查询。

## 进房就该看见的文字，从哪里显示？

如果文字是 Mod 自带的固定规则，启用该 Mod 的客机已经有全文。可以等**本地玩家**进入可玩的世界、负责显示的 HUD 和控件建立，再在本人的界面显示一次。763928 原版普通角色的 `OnSetOwner` 安排激活，`PlayerHud:SetMainCharacter` 把 HUD 挂到玩家并创建 `Controls`；`ActivatePlayer` 在角色和世界上派发 `playeractivated`，随后才发起 `CTS_LOADED` 的激活后握手。若监听的是世界事件，第一个参数是世界，第二个才是玩家，可与 `ThePlayer` 核对。源码位置为 `scripts/prefabs/player_common.lua:740–751,826–829,1036–1043`、`scripts/screens/playerhud.lua:928–936`。[跨实体订阅的参数](event-replica-lifecycle.md)

玩家点机器时材料不足，想让一句提示只出现在本人屏幕上，可以由服务器在这次动作里判断缺料，取操作者 `act.doer.userid` 定向发送一次原因。本人客机收到后调用 `ChatHistory:SendCommandResponse(text)`，原版把它标为本机消息，HUD 的聊天队列收到通知后把它画出来。再次打开界面时读取现在的材料或进度，旧的失败回执用过就结束。若文字是房主设置的长期规则，可以另留查看入口，重连后再查当前规则。定向发送见下节，原版收件与聊天历史补发见 `scripts/chathistory.lua:78–87,165–175,300–326`、`scripts/widgets/controls.lua:237–243`、`scripts/widgets/redux/chatqueue.lua:40–72,97–125`。

本库示例 Mod「营地试跑」0.1.0 的规则固定，在自己的 `modmain.lua` 里给原版地表世界 `forest` 注册初始化回调。`announced` 属于此次客机加载的这个世界。同一世界上的重复激活只显示一次，下次重新进房会重新说明。下面这段可以独立放进双方都启用的 Mod，文字换成自己的规则。

```lua
local G = GLOBAL
AddPrefabPostInit("forest", function(world)
    if G.TheNet:IsDedicated() then return end
    local announced = false
    world:ListenForEvent("playeractivated", function(_, player)
        if not announced and player == G.ThePlayer and player.HUD ~= nil then
            announced = true
            G.ChatHistory:SendCommandResponse("折返起点再次开始，会从这次重新计时。")
        end
    end)
end)
```

在 763928 的三次真实非房主进程中，同一个账号首次进入、普通重连、关服同档重开后进入，各看到一次规则，三次当时都已有本地玩家和 HUD。这个接入点适合「每次进房说一次」。若需要每个账号一生只提示一次，或希望打开面板总能看见规则，分别要处理账号持久记录、面板每次新建时的初值。

## 当服务器才知道成绩时，回复发给谁？

在服务器处理发起人的动作，取该次实际玩家的 `userid`，以此查这名玩家的成绩，然后只向这个账号发本次回复。客机收到后把文字交给自己的 HUD。自己开房的房主也要有接收路径。别人有权查询的公共纪录可以由服务器另行回答；自己的成绩、没有成绩和当前尚未取得数据是不同的界面状态。若收件人尚未拥有 HUD，必须根据玩法决定稍后重查或补交。已经发生的一次消息，无法给未来尚未接入的监听者提供永久事实。[当前状态与个人反馈](shared-state-and-feedback.md) · [公共进度与个人历史](shared-progress-and-player-history.md)

示例用 `AddClientModRPCHandler(namespace, "message", ShowMessage)` 注册本机接收函数。服务器先算清结果，再用 `SendModRPCToClient(GetClientModRPC(namespace, "message"), player.userid, text)` 发给这次动作的玩家；若收件人就是本机房主，可直接调同一个 `ShowMessage`。`namespace` 是该 Mod 自己的命名空间，`ShowMessage` 在本地调用 `ChatHistory:SendCommandResponse`。原版把这类文字标为 `localonly`，给新连接补发聊天历史时会跳过它。查询应从服务器的成绩记录重新作答。源码见 `scripts/networkclientrpc.lua:1855–1868,1890–1893,1934–1944`、`scripts/chathistory.lua:78–85,300–326`。

在上述样例的普通重连和同档重开的两次实测中，玩家都能在本次还没开跑时查看，屏幕显示原有的公共最佳与个人最佳 7.50 秒。重新可见的依据是地表世界组件恢复了公共值和按 `userid` 保存的个人值，随后响应这次查询。同场两名不同账号各自的聊天画面仍待实测。

沃尔特的伙伴沃比是原版例子。玩家给沃比背包上锁，命令经服务器检查后改变包锁状态。沃比专用的网络实体用 `SetClassifiedTarget(player)` 只把数据定向给主人。客户端处理 `baglockdirty` 时会检查本地父角色是否已有 HUD，并且此次变化允许显示提示，才向本地聊天记录写入回复。首次挂接时还会抑制旧状态的提示。骑乘时的命令轮要看角色握手是否到 `READY`，锁包与解锁命令却专门绕过这一道检查。不同功能等的条件可以不同。原版位置为 `scripts/prefabs/woby_commands_classified.lua:98–140,219–246,417–439,823–840,874–885,915–924`、`scripts/networkclientrpc.lua:1258–1271`。
