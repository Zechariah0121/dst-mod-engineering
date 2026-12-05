# 把材料投进建筑，做好后怎么收成品？

## 手里一叠材料，桶接受时扣几个？

原版堆肥桶 `compostingbin` 接受玩家手里的材料，加工后产出堆肥 `compost`。玩家拿一叠东西投料时，原版动作 `ACTIONS.ADDCOMPOSTABLE` 把手上的物品交给服务器的 `AddCompostable`。它先用 `calcmaterialvalue` 查容量、认材料，拒收就立即返回，手里一件都不扣。接受时先调用 `onaddcompostable` 播放投料动画，此时手里还是原来那一叠。接着用 `stackable:Get():Remove()` 扣一个，最后由 `AddMaterials` 把这一份记入桶内。沿用这个入口时，收料回调无需再扣物。源码见 763928 的 `scripts/actions.lua:5540–5544`、`scripts/prefabs/compostingbin.lua:191–212,281–284`、`scripts/components/compostingbin.lua:132–163`。

原版桶工作时有余位还可以添料。若自己做的机器规定“空桶才能放一个，工作时再塞东西要拒绝”，就把这条判断放在服务器 `calcmaterialvalue` 里，先查加工计时和待收数量。任一项仍有内容就返回 `nil`。`AddCompostable` 在这一步失败就返回 `false`，玩家手里那一叠能保住，已走过的进度也不会重置。机器空闲且材料合适时才进入扣一个的分支。收料上限和配方都是作者可以改的规则。

## 加工进度和没收的东西各存在哪里？

原版按绿料和褐料的总量及配比决定加工时间。两类材料合计至少 2 点才开始，具名倒计时 `composting` 到期后桶上可收的堆肥增加，堆满时多出的一份落地。正常存档时 `timer` 写下剩余时长，桶另存原料和可收的份数。换成固定时长的配方时也可以沿用这套存法。见 `scripts/components/compostingbin.lua:13–33,95–129,170–186`、`scripts/prefabs/compostingbin.lua:264–279,313–345,383–399` 和 `scripts/components/timer.lua:122–140`。

## 成品已经取走，再点一下会怎样？

同一批成品只应领一次。原版桶每做好一份就增加待收数量，开放 `pickable`（管采收的组件）。玩家来取，服务器的 `Pick` 先检查是否可收，按当前份数生成产物，再调用桶的 `OnPicked` 把待收数清零、刷新桶内和地上的堆肥外观，随后组件关闭本次采收。第二个人再来收会重新检查，没有新成品就领不到。用这条路径时，在 `OnPicked` 再发一次会给重。自定义单批机器可以在取走后按当前余量恢复为空，下一次投料再开始。见 `scripts/prefabs/compostingbin.lua:178–188,264–271` 和 `scripts/components/pickable.lua:459–517,535–557`。

原版查看桶时显示配料干湿情况。如果自己的建筑要显示“剩多少秒”，可以在玩家查看时从服务器上这只桶读取 `inst.components.timer:GetTimeLeft("composting")`。倒计时不存在时它返回 `nil`，还应根据待收成品数区分空桶与已经做好。见 `scripts/prefabs/compostingbin.lua:230–237` 和 `scripts/components/timer.lua:95–101`。存档重开时普通倒计时的实测见[游戏时钟与暂停](game-time-and-pause.md)。

## 自动采收时，怎样把这次实际采下的果实装进筐？

1. **记录本次产物。** 在服务器给目标植株临时监听 `picked`，用植株认可的非空采收者调用组件当前的 `Pick(picker)`。普通产物传 nil 还可能让植株变空，却没有果实。用无库存的合法采收者，普通产物就落在植株旁。每次采收用自己的临时回调，只在 `data.plant` 和 `data.picker` 匹配本次调用时记录 `data.loot`，回调内不再次采摘。调用返回或抛错都解除同一来源和函数的监听。其他模组透传采摘却丢掉返回值时，仍可读到实际产物。拒采或没有捕获产物时结束本次交付。
2. **先检查果实还在谁手里。** `loot` 可能是一件实体，也可能是实体列表。采摘调用结束后再逐项处理，只转移仍有效、有 `inventoryitem`、没有持有者且未进入 limbo 的本次落地果实。别人已经拾取或合并掉的跳过。原版会先尝试把产物交给带库存的采收者，已进库存的产物要沿实际归属移交。
3. **交付时看实际容量。** 确认筐仍有效且容器仍是原组件，再对已经落在植株旁的果实调用 `container:GiveItem(item, nil, item:GetPosition(), false)`。末参 false 关闭失败时将物品挪到筐旁的默认行为。途中被装满时，一堆果实可能只并入一部分，即使返回 false 也要看仍有效的剩余实体和堆量。把未收余量留在植株旁，无需删除或重造。
4. **区分普通浆果丛和多汁浆果丛。** 前者的普通产物可用 `picked.loot`，后者设置 `droppicked`，落下三颗多汁浆果时 `picked.loot` 仍是 nil。每颗抛落后，源植株发 `loot_prefab_spawned`，实物在 `data.loot`。这个事件只有物品，没有 picker。要支持多汁浆果丛，可查这条实际落物入口并限定采收路径；同株嵌套采摘、第三方额外产物须再查归属。附近同名果实不能证明来自这次采摘。

原版依据见 763928 的 `scripts/components/pickable.lua:450–517,535–581`、`scripts/components/container.lua:447–451,482–566`、`scripts/prefabs/berrybush.lua:342–360`、`scripts/components/lootdropper.lua:382–402` 和 `scripts/entityscript.lua:1214–1256`。公开正文可用 `get_entry` 读取 `RC-C03` 的 `/claims/0`、`/claims/2`、`/claims/3`，及 `EXP-ITEM-002` 的 `/claims/2`、`/claims/3`、`/claims/7`，也可分别读取完整条目。第三方若改了事件本身，按实际消费者核对产物出口。
