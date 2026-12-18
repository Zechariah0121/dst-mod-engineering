# 小型 HUD 面板的接入选择

需要临时打开、关闭并返回游戏的窗口，可用 `PopupDialogScreen` 配合 `PushScreen` / `PopScreen(instance)`。需要长期显示在 HUD 里的信息块，可挂到本次 `Controls` 的缩放节点，通过自己的刷新函数更新内容。以下选择与示例属于工程建议。通用弹窗和常驻 HUD 的来源事实与具体合同见 [EXP-UI-001～003](../knowledge/research/native-mechanisms/ui_screen_input-57f6e507338a.json)，依据 762172 的静态 Lua。

## 临时窗口用现成 Screen

`PushScreen` 会停用原栈顶、保存它的焦点，再把弹窗挂到 FrontEnd。`PopScreen(instance)` 同时处理栈项、销毁和新栈顶激活。保存焦点有效时，Screen 会恢复它，否则尝试 `default_focus`。因此关闭按钮使用具体实例，窗口字段在 `OnDestroy` 清理，新的默认焦点跟随本次窗口构造。来源 `UI-S01`、`UI-S02`、`UI-S03`、`UI-S06`。

一个按钮的 `PopupDialogScreen` 可明确配置 `controller_control = CONTROL_CANCEL`。模板仅在多个按钮全部未配置映射时，才默认给最后一个按钮添加取消映射。取消闭包在释放时执行，窗口原有 `OnControl` 会先给焦点子控件处理。来源 `UI-S13`、`UI-S14`。

### HUD 鼠标入口的最小示例

这是原创接入示例，可放入 Mod 的客户端呈现初始化部分。示例采用可点击文字打开一个临时窗口，内容与位置均为占位。入口坐标 `(0, -60)` 需要按目标 HUD 布局调整。手柄打开入口的 focus flow 需要结合现有 HUD 导航接线，弹窗本身配置了取消操作。示例引用原版 UI 资源，未执行游戏验证。依赖 `UI-S01`、`UI-S02`、`UI-S05`、`UI-S13`、`UI-S14`、`UI-S23`、`UI-S28`、`UI-S30`、`UI-S31`。

```lua
local G = GLOBAL

if not G.TheNet:IsDedicated() then
    local TextButton = G.require("widgets/textbutton")
    local PopupDialog = G.require("screens/redux/popupdialog")

    AddClassPostConstruct("widgets/controls", function(controls, owner)
        if owner ~= G.ThePlayer then
            return
        end

        local function ClosePanel()
            if controls.example_panel then
                G.TheFrontEnd:PopScreen(controls.example_panel)
            end
        end

        local entry = controls.top_root:AddChild(TextButton())
        entry:SetText("信息")
        entry:SetControl(G.CONTROL_PRIMARY)
        entry:SetPosition(0, -60)
        entry:SetOnClick(function()
            if controls.example_panel then
                return
            end

            local panel = PopupDialog("信息", "在这里显示功能内容。", {
                {
                    text = "关闭",
                    controller_control = G.CONTROL_CANCEL,
                    cb = ClosePanel,
                },
            })
            controls.example_panel = panel

            local previous_destroy = panel.OnDestroy
            function panel:OnDestroy(...)
                controls.example_panel = nil
                return previous_destroy(self, ...)
            end

            G.TheFrontEnd:PushScreen(panel)
        end)

        local previous_kill = controls.Kill
        function controls:Kill(...)
            ClosePanel()
            return previous_kill(self, ...)
        end
    end)
end
```

窗口实例存放在当前 Controls 上，重复点击保留这次已打开窗口。弹窗属于 FrontEnd 的 Screen 树，Controls 销毁入口负责关闭自己打开的弹窗。原版或其他流程通过 `OnDestroy` 关闭窗口时，该字段同样会被清空。普通 HUD 按钮继续由 Controls 子树的 Kill 收尾。这个例子只需一个实例字段、一个关闭函数和原有生命周期包装。来源 `UI-S01`、`UI-S02`、`UI-S04`、`UI-S05`、`UI-S07`。

## 保留 Button 的按下与释放

Button 首先分发基类 control，再核对焦点、enabled、selected 与 control 映射。首次按下记录点击状态，匹配释放且此前已按下才调用 `onclick`，失焦或禁用会撤销尚未完成的点击。业务动作放到 `SetOnClick`，可以直接复用这些约定。覆写上层 `OnControl` 时先保留原实现返回的消费结果，自有分支处理完成后返回 true。来源 `UI-S10`、`UI-S11`、`UI-S12`、`UI-S31`、`UI-S32`。

Input 只在 FrontEnd 没有消费 control 时才交给后续 control 处理器，普通 FrontEnd 栈路径把 PRIMARY 映射为 ACCEPT。raw key 通过另一条事件广播路径分发，回调返回值由该事件处理器忽略。快捷键若需要消费控制，应接入适合的 Screen/control 分支，并按当前文字输入与焦点条件处理。已有总线知识可继续复用 `N005-UI-C04`，本轮补充 Button 与模板取消闭包的具体合同。来源 `UI-S08`、`UI-S09`、`UI-S15`、`UI-S16`、`UI-S17`。

Screen 的 control 消费针对本次事件。HUD 的 `HasInputFocus` 还会影响 PlayerController 的玩法门禁。选择模态 Screen 时应验收该窗口打开期间允许的玩法操作，按功能需求确定是否需要更窄的常驻 HUD 面板。来源 `UI-S08`、`UI-S18`，以及既有 `N005-UI-C04`。

## 常驻内容复用现成 HUD 节点

制作栏隐藏有多种原因。768513 的 `widgets/controls.lua:1043–1122` 分开维护用户开关 `craftingshown_toggle`、制作与库存整体显隐 `craftingandinventoryshown` 及动作限制 `craftingactionsblocked`。自定义窗口退出时应释放自己施加的限制，按现有状态恢复，避免强制显示玩家原本收起的栏位。见[动作阻断的配对规则](ui-actions-controls.md#动作被整体阻断时还剩哪些入口)。

资源数值需要从服务器同步时，参阅[技能资源与 HUD](chain-skill-resource-hud.md)的首次快照、后续变化和 Controls 重建路径。

本地 HUD 的正常创建路径会生成新的 PlayerHud，随后 `SetMainCharacter` 创建新的 Controls。`AddClassPostConstruct("widgets/controls", ...)` 在原构造后取得本次实例及 owner，可把一个小 Widget 挂到 `top_root`、`topright_root` 等适合的节点。对应字段已指向现成 HUD 缩放子节点，原版构造和屏幕尺寸变化会走 `SetHUDSize`。通常只需设置自己的相对位置。来源 `UI-S19`、`UI-S20`、`UI-S21` 至 `UI-S26`、`UI-S28`、`UI-S35`、`UI-S36`。

hook 内直接使用传入的 `controls`。`owner.HUD.controls` 的赋值发生在整个 Controls 构造返回之后，postconstruct 执行时这个字段可能仍为空或仍保留旧对象。这是由当前赋值与包装顺序得到的静态推断。来源 `UI-S20`、`UI-S28`。

每个 Controls 实例创建自己的控件，数据更新直接调用这个控件的刷新函数。订阅事件与首帧 getter 根据实际显示数据选择，现有 `ui-actions-controls.md` 中的 owner/replica/classified 规则继续适用。静态文字可直接设置，只有明确需要逐帧效果时才增加更新逻辑。来源 `UI-S20`、`UI-S28`，以及既有 UI 参考。

需要保留对象的面板可以在关闭入口调用 `ClearFocus` 和 `Hide`，再把焦点交给当前有效的入口控件，重开时按导航设计重新设置焦点。Hide 的显示变化与 Widget 的 focus 状态独立，原版 Controls 隐藏 mapcontrols 时也显式清除已有焦点。来源 `UI-S06`、`UI-S10`、`UI-S12`、`UI-S32`、`UI-S33`、`UI-S35`。

HUD 内容刷新使用功能自己的刷新入口。`SetMainCharacter` 会创建 Controls、添加 owner 监听、初始化覆盖层并可能 Close/Open overflow，它的正常调用方传入刚创建的 HUD。需要同一个 HUD 更换 owner 时，项目应明确旧订阅、旧控件与新绑定的交接。来源 `UI-S19`、`UI-S20`、`UI-S27`。 **装备格旁边的按钮。** 以可见、焦点、父级转发、同一按钮收到按下与释放为四项观察。763928 中，普通 Widget 只向有焦点的子控件分发 `OnControl`；原版 `EquipSlot:OnControl` 自己处理装备输入，也没有调用基类转发按下或释放。按钮即使画得出、能悬停，也可能收不到按放。保留原装备格行为，在能转发的宿主中摆到槽旁，沿用原版按钮的 `SetOnClick`，从 FrontEnd 到按钮分别追按下和留在按钮上的释放。同一个 Controls 内，`InventoryBar:Rebuild()` 会销毁旧 `toprow` 并重建装备格。若让按钮随行生灭，在布局完成后用当前行和槽身份挂一次，把需要保留的值存在寿命更长的宿主；若让按钮留在稳定的 HUD 节点，则在重建后重取当前槽，把位置换算到按钮父级的局部坐标。两种接法都在 Controls 重建时接到新实例。`Controls:SetHUDSize()` 给现有缩放根改比例。测试缩放与实际重建时分别记录行、槽和按钮身份，验收完整点击只触发一次、按住移开再放不触发，以及原装备格仍能操作。露露选择让按钮与 BODY 槽同级，其布局时序和状态另见 [LULU-06](lulu-entry-ui-network.md#lulu-06沿输入路径核对并以当前行持有按钮)。763928 查 `scripts/widgets/widget.lua:124–138,291–295,325–334`、`scripts/frontend.lua:419–440`、`scripts/widgets/button.lua:47–93,125–159`、`scripts/widgets/imagebutton.lua:174–221`、`scripts/widgets/equipslot.lua:31–71`、`scripts/widgets/inventorybar.lua:240–260,398–461,522–525` 和 `scripts/widgets/controls.lua:555–595`。

## 接入后的定向验收

加测刚开始淡出就断线。768513 的 `mainfunctions.lua:1501–1523,1852–1859,1942–1955` 在断线时先清空待加载地图的回调。处理弹窗时，即使当前淡出量还为 0，方向已是 `FADE_OUT` 也会走等待分支。自定义加载界面要让旧请求失效，避免淡出结束后重新加载旧地图或盖住断线弹窗。

临时窗口或按钮改动，检查开关、按放和焦点交接；常驻内容按实际修改检查刷新或布局。Controls 重建或 owner 交接有变化时，再核对玩家交换或重连后的入口。控制器、文字编辑和自定义快捷键各按项目使用情况检查导航、取消和事件消费。沿用已有证据，检查本次改变的行为即可。上面的 HUD 文字按钮示例尚未在目标 Mod 中运行。

## 背包物品右键开窗，按 Esc 返回，按确认才提交

**同一物品要分开测鼠标和手柄。** 在 768513 的 `prefabs/inventory_classified.lua:881–919,941–942,968–969,994–995`，鼠标把缓冲动作里的 `act.action` 交给 `TryNonNetworkedAction`，因此可直接匹配 `ACTIONS.CLOSESPELLBOOK`。当前打开的书正是该物品且有 HUD 时才实际关闭轮盘，匹配后即使没关也返回已处理。手柄的几处入口仍传缓冲对象，不能假设会命中同一比较。分别记录候选、传入对象、当前书和有无远端请求。

背包里的怀表、风铃等物品可以把开窗和真正报时分开，无需装备。先按界面选原版入口。需要原版圆形选单，优先用 `spellbook`，它已经接好背包右键、开关轮盘和独立的施法提交。只要标题、说明和确认/返回两个按钮，用 `PopupDialogScreen`，物品格开窗入口与确认提交需另接。
- **打开。** 普通鼠标右键、鼠标上没有活动物品且未按强制修饰键时，`InvSlot:UseItem` 经 Inventory Replica 取得 `GetInventoryActions(item)` 的第一项。原版 `INVENTORY.spellbook` 对可用、未耗尽且最终归操作者持有的物品提供 `USESPELLBOOK`，同一书已打开则可提供 `CLOSESPELLBOOK`。轮盘组件和选项在客户端也要存在。`USESPELLBOOK.pre_action_cb` 在有本地 HUD 时调用 `SpellBook:OpenSpellBook`，最后由 `PlayerHud:OpenSpellWheel` 显示。采用普通弹窗时，可为自己的 prefab 用 `AddComponentAction("INVENTORY", "inventoryitem", ...)` 提供开窗动作，以 `act.invobject` 取该物品，在 `pre_action_cb` 只给 `ThePlayer` 的有效 HUD `PushScreen`。两端注册动作，核对客户端可见条件、候选优先级和即时动作是否走得通。普通远端背包动作仍可能发送原版 `UseItemFromInvTile`。原版开轮盘动作在服务器还会尝试归还活动物品、关闭已开的箱子等，开窗阶段可有这些原生副作用。
- **返回。** 原版轮盘的键鼠 Esc 从 HUD 的 `CONTROL_PAUSE` 分支关闭轮盘。普通弹窗给“返回”按钮显式配置 `controller_control = CONTROL_CANCEL`，回调只调用本实例 `Close()`。开窗、关窗和焦点回调都避开扣料与演奏。复用原版书写控件要另看合同。它的“取消”会走 `writeable:Write(doer, nil)`，远端可发送 `SetWriteableText`，当前 writer 匹配时权威端可触发 `onwritten(inst, nil, doer)` 并结束书写。以服务器接受的有效提交值判定成功，收到 `onwritten` 本身仍可能是取消。
- **按确认才提交。** 轮盘选项的 `execute` 可调用 `doer.replica.inventory:CastSpellBookFromInv(item)`，原版替主机走库存组件、替远端走 `RPC.CastSpellBookFromInv`，服务端再调用对应 Action。默认动作是 `CAST_SPELLBOOK`，需要不同动作节奏时可用 `SetSpellAction` 指定自己的动作。普通弹窗把 `SendModRPCToServer(GetModRPC(...), item)` 放到确认按钮，服务器 `AddModRPCHandler` 以引擎传入的玩家为行动者。两种路径都在权威执行处重新确认玩家仍可操作、物品实例和持有资格仍有效，并查当时自己的料；背包窗口只负责提示和输入。以扣一块金子为例，同一段权威逻辑先 `inventory:Has("goldnugget", 1, false)`，足够才 `ConsumeByName("goldnugget", 1)`，然后从世界位置的网络实体，例如玩家的 `SoundEmitter` 播放报时声。原版这对库存 API 覆盖主物品格、活动格和 overflow 背包，`false` 跳过已打开的外部共享容器。若只许主格，检查与扣除都收窄到主格。开窗、取消、材料不足、物品已移交或移除均不执行扣料和位置声。UI 自带点击声属于本地界面。位置声的听距取决于音效资源和客机的音频监听位置，原版跟随相机按位置和缩放更新监听器，要用真实客机验证。若玩法要求严格按固定半径给文字提示或响铃，由服务器按世界位置选收件人，再由收到通知的客机显示或播放。

763928 原版 Lua 查证入口。背包输入在 `widgets/invslot.lua:36–60,396–402`、`components/playeractionpicker.lua:78–106,257–277`、`prefabs/inventory_classified.lua:901–921`、`components/playercontroller.lua:5565–5585`。轮盘在 `componentactions.lua:2943–2951`、`actions.lua:5917–5974,5993–6007`、`components/spellbook.lua:72–105` 和 `screens/playerhud.lua:1253–1353,1466–1503`。轮盘提交查 `components/inventory_replica.lua:542–550`、`components/inventory.lua:2435–2450`、`networkclientrpc.lua:812–822`。普通弹窗查 `screens/redux/popupdialog.lua:70–87`、`widgets/redux/templates.lua:1914–1952`。书写取消查 `widgets/writeablewidget.lua:51–67`、`components/writeable_replica.lua:93–102`、`networkclientrpc.lua:1043–1053`、`components/writeable.lua:184–205`。库存和位置声示例在 `components/inventory.lua:1507–1548,1772–1799`、`prefabs/player_common.lua:2408`、`prefabs/singingshell.lua:52–57,141–147`、`cameras/followcamera.lua:301–309`。

### 报时怀表示例

报时怀表小样选原生 `USESPELLBOOK` 轮盘，用 `SetCanUseFn` 将它的开窗资格限定为自己的主物品格和已装备的 overflow 背包。确认沿用原版 `CastSpellBookFromInv`，`SetSpellAction` 指定小样的瞬时动作，服务器再查这只怀表和操作者，随后从主物品格、鼠标活动格和已装备 overflow 背包组成的随身域取一块金子，从玩家的网络 `SoundEmitter` 播放嘉年华结束铃声。需要同一实体重播具名短声时，要查服务端句柄是否仍占用。本例付费成功后若同名句柄在服务端仍活跃，先 `KillSound` 再 `PlaySound`，沿用原版便携锅切换具名短声的顺序。轮盘本身提供菜单选项输入和提交入口，材料与声音由示例接入。见 `prefabs/portablecookpot.lua:92–106`。

### 验证与待验

763928 隔离专服复跑 1.0.1，已通过正常扣费、位置声调用、缺金、公共箱与他人库存排除、转手和最后一块金子的连续请求检查。失败请求也没有停止前一声。由夹具调用原版 RPC 接收函数，服务端保留真实执行。原版 `homesign` 组件对照中，有效写入者的 `Write(doer, nil)` 触发 `onwritten(nil)` 与 `onwritingended`，直接 `EndWriting()` 只触发结束回调。木牌这一对照未从真实客机点击取消。

763928 非房主图形客机已通过怀表右键开轮盘、Esc 留金且未触发报时、重新打开后确认扣一块金子、缺金再按时没有第二次位置声调用。该次从前端 `OnControl` 注入按放，由真实 HUD、物品格、轮盘按钮和原版网络路径执行。付费客机观察到报时的原生声音实例。普通弹窗接法和物理键鼠仍待验证。

同一具名短声在旧版里再次扣费时未重播，旁听者的首声已经结束而服务端仍报告句柄活跃。763928 修后真实旁听客机已通过四次付款的声音实例检查。该会话由专服夹具控制另一角色，在距旁听者约 5、5、48、5 世界单位处各确认一次，四次均在该客机用 `PlayingSound` 观察到原生声音实例的起止。远点声源仍有客机实体，观测期间本进程游戏主混音为 0。实际音量、听距与人耳听感仍待验证。

## 地图选点、取消与附近玩家的定向提示

如果玩法需要地图光标下的候选点，只把预览挂在操作者的活动地图 `Screen`。WX-78 配送无人机提供了 763928 的原版地图选点样例。开自己的点选模式时可以借用坐标转换、拖图和确认入口。沿用原版地图动作时，还要核对该动作的目标、可见及地形条件。
- **光标与拖图。** `MapScreen:GetWorldPositionAtCursor()` 先把鼠标像素换成以屏幕中心为原点的归一化坐标，再经 `MapWidget:MapPosToWorldPos(u, v, 0)` 得到世界 `(x, 0, z)`。地图缩放和平移使用同一 MiniMap。要把点画回地图，用 `WorldPosToMapPos(x, z, 0)` 后按屏幕半宽、半高算图标位置。手柄用屏幕中心取点。需要原始光标落点时取上述结果，原版吸附会另过 `AutoAimToStaticDecorations`。键鼠左键按下只登记这次点击，拖动达到阈值后 `OnMinimapMoved` 撤销抬键确认资格，合法抬键才重取点。用独立确定按钮时，点击可只存本地候选世界点，期间缩放和拖图继续按世界点重投影。查 `scripts/screens/mapscreen.lua:82–97,774–804,1281–1368`、`scripts/widgets/mapwidget.lua:34,47–75,84–126`。
- **取消。** 关闭地图时销毁本地候选和 Widget。纯本地选点在移动和取消时无需发请求，队友也不会收到候选点。配送无人机已有权威端会话，远端取消会发 `RPC.DoActionOnMap, nil, nil, nil, target`，省略动作码和 X、Z，仅让服务器按当前操作者清理这个会话。查 `scripts/screens/mapscreen.lua:147–160,581–590,1326–1329`、`scripts/prefabs/bufferedmapaction.lua:32–39,62–75`、`scripts/networkclientrpc.lua:1128–1157`。
- **确认与扣费。** 原版合法输入通过 `PlayerController:OnMapAction` 让远端发世界 X、Z，服务器重建并重新检查动作。独立确认按钮则可调用 `SendModRPCToServer` 提交选中的 X、Z，用 `AddModRPCHandler` 收到的当前玩家执行。若入口依赖某一件手持或背包物品，关联实际开窗的实例，例如在服务端库存动作取得 `act.invobject` 后建会话，并在提交时复验仍持有这件物品。跨端识别所选物品时用服务器会话或引擎实体引用。数字 GUID 由各进程自行分配。验证坐标为有限数值、点在本世界且符合允许的地形和探索范围，再按玩法查当时的库存。只从随身库存收取时，可先 `Inventory:Has(prefab, amount, false)` 再 `ConsumeByName`。如果一次开窗只允许提交一次，服务器在有效提交时收掉这次资格，避免重复扣费。扣费成功后才发结果。参见 `scripts/components/playercontroller.lua:5125–5155,5275–5322` 和上文库存范围。
- **收件人。** 权威端用 `FindPlayersInRange(x, 0, z, radius)`，以确认的地图点为中心从当前世界的 `AllPlayers` 取人物实体可见、距离严格小于半径的人。死亡或鬼魂是否排除、队伍关系、操作者是否也接收，都按玩法决定。给每个合格玩家按有效 `userid` 调用 `SendModRPCToClient(GetClientModRPC(...), userid, ...)`，由该客机的 `AddClientModRPCHandler` 在自己的 HUD 显示短暂的文字提示并定时隐藏。本机房主可直接调用同一个显示入口。查 `scripts/simutil.lua:143–156`、`scripts/networkclientrpc.lua:1855–1868,1890–1893`，以及[定向客户端提示](networking-rpc.md)。
- **长期地图标记。** 若需求是摆下后让旁人或后来加入者看见地图实体，可参考摆放后的 `sentryward`。它在权威端从实体生成联网 `globalmapicon`，图标跟随实体，图标本身 `persists = false`，标记的持久性由实体和重建入口承担。查 `scripts/prefabs/sentryward.lua:55–75,119–125` 和 `scripts/prefabs/globalmapicon.lua:1–68`。短提示与私人候选各自只需本地 UI。

### 验证与待验

上述地图、原版取消和公共图标路径核对到 763928 的 Lua 源码。侦察册示例 1.0.1 已通过 763928 隔离专服的结算检查，覆盖会话取消、重复提交、打开物品转手、缺料、非法目标和按所选点收件。该组以夹具经原版背包动作和生产回调，检查库存和发送收件人。

另有两次隔离运行分别用真实非房主客机验证发起和收件。前者从前端控制注入按放和光标，检查地图拖动与抬键、反投影、Esc、确认扣费、缺料及普通地图入口。后者由服务器夹具控制独立付款人实体，让真实收件客机以近处队友、近处非队友、远处队友三种条件观察消息。近处队友在确认后收到提示并在约五秒后消失，取消和另外两种条件均没有集合提示。物理键鼠、手柄、画面原帧和实际跨分片仍待验证。公共实体的存档与读档在这里以源码为依据。

## 队友列表换人时，先停掉这一行旧的移动

常驻队伍 HUD 可以把同一个 Widget 交给下一位队友。行里还有收起动画时，完成函数仍指向这个 Widget。解绑、清空行坐标或换绑新人前，先对该行调用无参 `CancelMoveTo()`，再更新成员、位置与显隐。763928 的 `CancelMoveTo(false)` 仍会马上执行旧完成函数，直接再次调用 `MoveTo` 也会先执行仍挂着的完成函数。正常收起可以保留自己的完成回调。启动时把 x、y、z 复制到新的 `Vector3`，收尾时沿用这个坐标快照。[763928 的 WX-78 芯片栏对照](../docs/version-763928.md#两处-lua-修复)

若面板还会淡出，先查该效果实际由颜色动画还是自有任务驱动，再到相应入口撤销。这里的无参取消仅处理 `MoveTo`。用原版 UIAnim 和替身墙钟得到的 Lua 5.1 对照覆盖普通收起、半途解绑和同一行换绑。换绑后，等旧动画的原定时限过去，新人仍可见，再由自己的收起正常隐藏。
