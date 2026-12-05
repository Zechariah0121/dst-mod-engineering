# 第三方 Mod《云霄国度》拖网（渔网）物品格的空间条、首次显示与重建

云霄国度 1.0.50 的客机背包里，渔网的空间小条画在 `ItemTile.invspace`。服务端按渔网内部占用格数除以 9 计算比例，通过物品自己的 `inventoryitem_classified.invspace` 同步。客机在物品上接收 `invspacechange`，按 `data.percent` 调小条的 `SetPercent("anim", ...)`。新物品格先创建小条、监听该物品，再用 `Refresh_PL → replica.inventoryitem:DeserializeUsage()` 读当前比例。重开时要观察原控件是否被销毁，以及新控件首读时 classified 是否已附着。

## 服务端占槽、并堆与客机通知

渔网的 `inventory:NumItems()` 数有物品的槽。整件货进入新槽时发 `itemget`，整个槽取空时发 `itemlose`。Mod 监听这两种事件及 `dropitem`，重算比例并在**渔网物品实体**上发 `invspacechange`。只把货并入一个未满的已有堆时，该堆数量增加，格数和小条应保持原值。实际 `pickupitem` 会先建议使用 `NumItems()+1` 号槽，所以拿两个同类物品测试时要查它们实际进入了哪一格。

服务端的 `inventoryitem_replica` 将比例交给 `SerializeInvSpace`，写入六位 `net_smallbyte`。九格对应编码 0、7、14，依次直到 63。远端收到 `invspacedirty` 后，`DeserializeInvSpace` 在物品上发 `invspacechange`，参数为 `{percent = invspace:value() / 63}`。槽初次同步也可经 `SerializeUsage` 写入当前值。查背包时选实际持有者，查船具栏时选实际打开该容器的玩家，同时记录网、classified 和 tile 的身份。船外饰显示可查[船载渔网满度与客机显示](trawlnet-fullness.md)。

## 格子第一次出现、关闭再开与销毁

- 带 `show_invspace` 的物品触发 Mod 的 `ItemTile` 后置构造。它添加使用 `trawlnet_meter` 的 `UIAnim`，让 `widget.inst` 监听 `widget.item`，最后主动 `Refresh_PL(widget)`。主模拟有 HUD 时直接读取库存比值。非主机从已附着的 replica/classified 重读当前值，让同一监听回调设置动画比例。诊断时要同时看首次读取和之后的变化。
- 关闭又打开手柄物品栏，在没有活动物品被归还的条件下，普通槽可以沿用原来的 tile。把同一件网从一个普通槽移到另一个空槽，可沿原槽的 `OnItemLose`、新槽的 `OnItemGet` 检查控件替换。船具栏则经 `ContainerWidget:Close/Open` 清旧槽并重新创建，划艇的船帆位为 1。可在停止拾取后比较同一网、不同 tile 的初值。
- 读取普通背包格时，从 `ThePlayer.HUD.controls.inv.inv[槽号].tile` 找当前控件。读取已打开的划艇船具格时，用**当前船实体**作键，从 `ThePlayer.HUD.controls.containers[boat].inv[1].tile` 找帆位。乘船时同一容器窗也登记为 `ThePlayer.HUD.controls.inv.boatwidget`。先确认这些对象存在，再分别记录 `tile.item`、`tile` 和 `tile.invspace` 的身份。客机能看见船饰的场景中，船具窗有可能尚未打开。
- 若首次读取时尚无 classified 或其物品父实体，`DeserializeUsage` 的这次调用可能没有把比例送到小条。`AttachClassified` 接上引用，后续有效的 `Refresh` 或 dirty 可重新送值。记录附着、监听建立、第一次有效读取和实际显示四处的先后，再决定是否要在数据就绪时补一次刷新。

## 专服与独立客机实测

2026-11-29，在 DST 763928 和云霄国度 1.0.50 原样游戏逻辑上，用独立专服与非主机图形客机记录了实际槽、物品、控件、`SetPercent` 参数和动画帧。玩家随身的网由零增至一格时，同一小条收到编码 7，显示 1/9、第 5 帧。随后由探针调用普通栏的原生 `Rebuild`，新控件首次设置仍为 1/9，服务端在此期间没有再投货。

在打开的划艇帆位，将一件石头投入已有石堆，堆数由 1 增到 2，网的占槽仍为 1，客机小条的写入次数和第 5 帧都保持。随后由原网的 `pickupitem` 把同类石头放入新槽，同一小条改为 2/9、第 10 帧。探针切换窗口的 Hide/Show 时还是原控件。真正 Close 后旧窗和旧格退出，再 Open 时新格首次显示 2/9，之后正常随第三个占用槽改为 3/9。

关闭船具窗期间，渔网和它的 classified 离开了这个客机的可见范围。重开时二者都获得了新的**客机本地 GUID**。这一轮用权威端保持的网身份、帆位和货物证明是原网。实际排障应从新窗和当前帆位重新定位，再用服务端身份核对。试验定向投放物品，并为分段采样临时固定岸边容器的自动关闭条件。采样能够确认上述读数与动画帧，其他延迟条件下的首次可见帧仍待观测。

## 核对位置与范围

Mod 1.0.50 的 `postinit/components/inventory.lua:86–94` 生产占槽事件，`postinit/components/inventoryitem_replica.lua:15–48` 和 `postinit/prefabs/inventoryitem_classified.lua:5–49` 负责编码、dirty 和读取。`postinit/widgets/itemtile.lua:11–30,78–114` 安装并初始化小条。`postinit/screens/playerhud.lua:113–146` 接入船具窗。在 DST 763928 的 `scripts/components/inventory.lua` 核对 NumItems、GiveItem，在 `scripts/widgets/inventorybar.lua` 和 `scripts/widgets/containerwidget.lua` 核对槽的创建、替换与关闭。此处的容量、编码和 HUD 扩展均按该 Mod 的实现解释。
