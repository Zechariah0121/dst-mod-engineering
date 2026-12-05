# 第三方 Mod《云霄国度》的船载拖网（渔网 trawlnet）满度与客机外观

云霄国度 1.0.50 的船载渔网由服务端装备物品 `trawlnet` 的 inventory 决定满度，九格按占槽数分为空网 0–2、半满 3–5、全满 6–9。玩家看到的是各端自己生成的 `visual_trawlnet_boat_child`。763928 的原样客机在第 3、6 格已经收到网络代理 `visual_trawlnet_boat` 的半满、全满 build，但实际子体仍是空网。修正在代理提供可重读的三档状态，子体创建时读当前值，变化后对 `proxy.visualchild.AnimState:SetBuild(...)`。使用独立档位时由客机 dirty 触发，主模拟在写值后也刷新。第九格会脱落，船上最早应在第六格见到全满外观。

## 哪个对象负责什么

| 对象 | 职责与核对位置 |
| --- | --- |
| 服务端装备物品 `trawlnet` | `gettrawlbuild` 读 `inventory:NumItems()/inventory.maxslots`。看占用格数，堆叠单位数不等于这个值。实际拾取走 `pickupitem → GiveItem → ontrawlpickup → IsFull`。 |
| 网络代理 `visual_trawlnet_boat` | 装备时 `boatvisualmanager:SpawnBoatEquipVisuals` 在船上建代理，`item.visual` 指向它。各端可见船饰状态适合放在这个实体。原代码对该代理调 `AnimState:SetBuild`。 |
| 本地子体 `visual_trawlnet_boat_child` | 各端在代理 `SetVisual` 后创建，有 AnimState，无独立 Network。原 `trawlnet_visual_setup` 用 bank `sail_visual`、build `swap_trawlnet`；后续船动画也由这个 child 播放。切换外观应保留船的动作、帧和偏移。 |
| 物品格与脱落物 | 物品栏的 `inventory.invspace` 属于 classified/HUD。捞取通知 `trawlitem` 只在有水手时触发。满格后产生的 `trawlnetdropped` 有自己的 container 与水上动画。三者分别服务不同读者。 |

## 从装备、拾取到客机第一次复制和后续换档

1. 在渔网代理构造的 `commonfn`（`MakeVisualBoatEquip` 的第五参）中、`SetPristine` 之前，两端以相同的名字与顺序注册 `net_tinybyte`。这个 netvar 的 0、1、2 对应 `swap_trawlnet`、`swap_trawlnet_half`、`swap_trawlnet_full`。客机预先监听该变量的 dirty。
2. 主模拟装备或重建代理后立即从装备物品的真实库存算档。每次实际拾取完成再算一次，并将值写入当前代理。主模拟显式调用同一个应用函数，才能覆盖本机开房的显示。如果其他系统也能直接增减库存，可在装备期间监听物品的本地 `invspacechange` 后重算，卸装备时解除；该扩展需用实际增减路径验收。
3. 让渔网的 `setupfn` 在 child 已创建后主动读取代理当前档位并调用应用函数；dirty 到达时也调用它。若 child 尚未出现就等 setup 重读；若先创建 child，则下一次 dirty 会刷新。仅当 child 有效时写 child 的 build。船和代理无论哪一个先完成复制，原来的双端就绪握手最终都会走 `SetVisual`。后来加入的客户端也需要这份当前值。
4. 九槽的第 3、6 件切档，第 9 件在同次收获中由 `container:DropItem` 触发卸装。沿原 manager 移除旧代理，沿 `droploot` 把原物品实体交给 `trawlnetdropped`。核对新容器里的原 GUID 和旧代理／子体退场。不要让视觉回调再派发收获、创建掉落或改 HUD 数值。

## 开发时怎样定位断点

在服务器同一笔收获记录装备物品、占槽数、目标档及代理；在独立非主模拟客机记录代理上的当前档、实际 child 的 build，以及船上所见。优先比较 2→3、5→6 和 8→9，另做已半满的新客机首次看到船、清空或移除旧代理的检查。只看代理 `GetBuild()` 无法证明 child 已换外观；声音、图标百分比和地上的满网也回答不了船上正在画什么。

读档时从装备物品已恢复的槽重算。763928 的 `Inventory:OnLoad` 用 `SpawnSaveRecord` 和 `GiveItem` 恢复内容；船容器恢复内嵌的渔网物品，再将它装备进船槽并重建代理。当前档可从已保存的库存推出，临时代理和本地子体无需另存一份满度。自定义容器若改变了加载顺序，应在槽恢复后再刷新。这个顺序来自源码核对。

## 复用已经到达客机的 build

原样远端的代理在半满和全满时分别能读到 `swap_trawlnet_half` 与 `swap_trawlnet_full`，同一 child 始终播放 `run_loop` 并维持基础 build。对这个固定版本，还有一种无需增加网络字段的接法：在渔网自己的子体 setup 首读代理的合法 build，在已经运行的 `boatvisualanims.update` 回调中比较缓存；值变化才改 child。代理初始读数可能为空，先保留基础 build，子体重建时重读。源码中没有查到可依赖的 build-dirty 回调；上面的显式档位方案则有自己的通知。

## 实测

2026-11-24，在 DST 763928 的独立专服与非主模拟图形客机上，用同一份 Porkland 世界分别运行云霄国度 1.0.50 原样组与三档变量修正组。服务端走 Mod 原有装备、拾取和脱落函数，以定向拾取控制占槽。原样组客机在第 3、6 格均已读到代理的正确 build，同一船饰子体仍显示空网。修正组同端分别读到档位 1、2，实际 child 换成半满和全满 build，船的 `run_loop` 继续播放；两组第 6 格截帧的动画帧均为 35，船尾网内可见内容有差异。

第 9 格两组都见旧船饰退场、独立脱落网播放 `idle_full`。在原样组，通知到达那一刻仍可见旧代理，晚 30 个模拟 tick 采样时才找到了脱落网。检验应分别记录服务端九个原物品的归属和客机最终画面。当前实测涵盖指定版本、世界和受控拾取；天然拖航的收获概率、其他 Mod 直接改库存的兼容性与高延迟表现仍待验。

修正组在三格半满时断开，再启动一个新客机进程重连。该客机先按 0 档创建子体，随后同一子体收到 dirty、读到 1 并切为半满，稳定取样时仍为半满。这里只观察到先建子体、后到数据；反向顺序由 Lua 替身覆盖。日志不能判定用户眼里第一帧是否出现过空网。

## 源码范围

云霄国度 Workshop 3322803908 v1.0.50。主要定位为 `scripts/prefabs/trawlnet.lua` 的 24–89、148–168、276–304、512–522 行，`scripts/prefabs/visualboatequip.lua` 的子体构造、`OnEntityReplicated`、`SetVisual` 与 `MakeVisualBoatEquip`，以及 `scripts/prefabs/boats.lua` 的复制回调、`scripts/components/boatvisualmanager.lua` 和 `boatvisualanims.lua`。槽变动通知可查 Mod 的 `postinit/components/inventory.lua`。本文使用的三档阈值来自这个 Mod，采用其他容量时应重算比例边界。通用船动力入口见[船与平台](boats-platforms.md)。

要查玩家背包或船具格里的容量小条，沿物品自己的 classified 和 `ItemTile` 核对初次读数与槽位重建。[渔网物品格的空间条](trawlnet-inventory-hud.md)

## 收获通知、拒收与并堆

云霄国度 1.0.50 的 `pickupitem` 调用 `GiveItem(pickup, NumItems()+1)`，随后直接调用 `ontrawlpickup`。有水手时后者发 `trawlitem`。要让“捞到了”只对应真实接纳，先在服务端确认这批货有多少进入了**目标网的库存**，再发成功通知。对照三种结果：拒收时目标槽和兼容堆均无增加，纯并堆时目标堆增加而占槽数不变，进入新格时新增实际槽和该槽物品。部分接纳还要核对未入网的余量。满度条仍按 `NumItems()/maxslots`，脱落判断用 `IsFull()`。

在 763928 原版 `scripts/components/inventory.lua:1029–1058,1086–1096,1139–1173`，合法建议空槽优先，能并堆的分支调用 `stackable:Put`，有余量时继续发放。返回值可能是槽号、布尔值或空值，单个返回值不能量出入网数量。Mod 的额外转交分支见 `postinit/components/inventory.lua:24–37`。做并堆对照时指定已有兼容堆并确认堆数实际增加。给连续两个同类物品调用原 `pickupitem` 时，建议槽可能正好是另一个空格。
