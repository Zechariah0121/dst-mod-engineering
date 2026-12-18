# 普通三格晾肉架

## 已经挂着的肉，下次进档晾完会收几块肉干？

普通晾肉架 `meatrack` 的 `dryingrack` 在 `OnDoneDrying` 把原料换成同一格里的真实肉干，领取时才从 `container` 取走这件实物。若想让下次进档后已经挂着的肉按新配置产出，就在晾完时读取配置。容器先恢复原料及肉干，`dryingrack:LoadPostPass` 再给原料恢复剩余时间，已晾好的那格直接恢复成品。若设计成领取时才加发，需要在成功取走时只结算一次，并定下满包、移动和拆架的规则。

## 两座架子想各用一种绳结

用目标版本的 `scripts/dst_zip_tool.py name` 查“晾肉架”或 “Drying Rack”。仅凭显示名会找到 `meatrack` 和 `meatrack_hermit`。玩家自己造、能挂三份的架子由 `recipes.lua:476` 和 `prefabs/meatrack2.lua:584` 定位。普通架自身的 `container` 持有三格东西，`dryingrack` 处理晾晒，架子本体的 `AnimState` 画绳 `swap_rope1..3` 和食物 `swap_dried1..3`。放料、晾完、取走走 `ShowRackItem` 或 `HideRackItem`，换皮重画绳，读档也会重画特定成品。宽绳窄绳应每架单独保存，旧档缺字段时用默认值。沿刷新点只更新绳的空槽或占用样式，食物沿原版绘制。见 765779 的 `prefabs/meatrack2.lua:116–168,268–334,584–592`。

## 晾好时多出一块，还是取走时多发一块？

`OnDoneDrying` 查原料的当前槽与 `dryable:GetProduct()`，生成成品并继承水分，移除原料，再放回原槽。若规则是留一件在槽、再掉一件到地面，应确认本次同一架同一槽实际发生了原料移除与新成品入槽。显示回调也用于投料和读档恢复。鼠标整格取走普通单件时，容器的 `TakeActiveItemFromAllOfSlot` 将槽内原件交到鼠标。768513 在这一步要求容器可写、玩家的个人库存已打开且可见、活动格为空、物品没有锁在槽里。跨容器的移动另走各自的移交和失败放回。看到 `ACTIONS.HARVEST` 中的分支时，应核对这次操作从哪里到达服务端。见 `components/dryingrack.lua:198–224,236–315`、`actions.lua:2651–2668`、`widgets/invslot.lua:171–173`、`components/container.lua:1204–1236,1332–1388`、`components/inventory.lua:2015–2017`。

普通三格容器 `acceptsstacks = false`。先把成品设成多件再 `GiveItem` 会走兜底，只入槽一件并返回 `false`；容器读档也走 `GiveItem`。如果需求是整堆保存在同一槽，应同时验收出料和重开，剩余物归属也要定义。`container:OnSave/OnLoad` 按槽存取真实物品。`dryingrack` 另按槽保存剩余时长，或已有成品的特殊显示 build，普通架在 `LoadPostPass` 恢复它们。若投料时就锁定一批的份数，需要另存决定份数的信息。旧 `data.dryer` 由 prefab 迁到中间第 2 格，恢复可用的旧新鲜度、原料剩余时间或成品特殊 build。见 `containers.lua:213–244`、`components/container.lua:520–566,979–1005`、`components/dryingrack.lua:422–485`、`prefabs/meatrack2.lua:170–205`。

## 玩家说多了一块肉干，怎样追到来源？

先问哪一座架、哪一格、哪一步多出来，记录已启用的 Mod。先在服务器核对领取前的槽内实物，再查领取后的背包或落地实物，使用实际发放入口确认来源。寄居蟹架有不同 prefab，九格版还管理盐。沃比的 `wobyrack` 使用独立 `woby_rack_container`。锅的 `stewer` 在领取时才生成实物并读配方份数。改普通架时，接入点应限定实际 prefab 与容器，Mod 加发沿自己的发货代码核对。见 `prefabs/meatrack2.lua:370–443,550–592`、`components/wobyrack.lua:1–8`、`components/stewer.lua:276–310`。

## 765779 隔离专服验证

原版三格成熟时各有一件实物。示例 Mod 在普通大肉晾完时加发，原槽仍留一件。重开同一磁盘世界并依次启用、关闭、再启用，未熟大肉成熟时地面新增一件、零件、一件，已成熟的肉干读档未重发。首版通过固定展示调用栈辨认成熟，外层纯转发展示即漏发。改为确认同槽的实际原料移除与新成品入槽后，通过该包装对照。双端复验中，非房主从第二格取一件，再捡地面一件。换皮画面和旧 `data.dryer` 档实机迁移仍待验证。
