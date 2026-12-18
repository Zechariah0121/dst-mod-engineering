# 怎样认出同一个游戏对象

在第三方 Mod《云霄国度》里，船具栏关掉再打开，拖网还在原位，货也还在。在原版里，一对涡流口需要在读档后接回彼此。玩家背包里的牛铃能在下洞时带走绑定活牛的记录。只把牛铃投进海上大漩涡，活牛留在地表，洞穴可翻找到解绑的铃。喂肉招募的普通猪人也留在地表。这些情形分别涉及还活着的实例、按记录重建的实体，以及重新接上的关系。

**Prefab** 是带名字的构造定义，例如 `rocks`。用同一 prefab 可以生成多个**实体**，也就是游戏里各自存在的实例。实体的 `GUID` 是引擎给当前运行实例的编号，本进程用 `Ents[guid]` 找对象。**服务器**决定实际库存、位置和关系，**独立客机**是另一个游戏进程，只收到当前允许它看到的副本。地表和洞穴是同一房间的不同**分片**，各有自己的模拟和存档。[^instance]

## 一局游戏里，先看服务器上的实例

**同一 GUID 也可能是下一次特效。** 768513 的 `prefabs/fx.lua:240–254` 可取出旧代理、调用 `SetPrefabName`、重置旋转和缩放再开播。要取消某一次技能的延时效果，保存施法实例或本次序号并在回调中复查，避免拿旧引用去删除已经用于别次播放的代理。

跟踪还活着的对象，用服务器实体引用或该进程的 GUID，使用前确认它仍有效。两个槽里可以各放一堆 `rocks`。合堆时接收方可以留下，完全并入的物品实体会被移除。要追的是堆、其中一单位，还是整批货，决定了合堆后该保留什么。[^instance]

## 客机重新看到物品，重新接上当前副本

**Mod 双端实测。** 在 763928 专服和独立图形客机上，云霄国度 1.0.50 的 `OriginalControlled` 受控实验记录了同一张网。重建背包时，客机物品 GUID `103021` 保持，物品格控件换了。关船具栏时客机查不到网，重开后客机物品 GUID 从 `103437` 换为 `103981`，服务器的网始终是 `134436`，货物也延续。只隐藏再显示时，客机物品和物品格都保留。源码里容器查看者会影响物品发给谁。重建界面时，从当前可访问的物品重新绑定并读取已有状态。如果玩法要证明槽里还是上次那件，让服务器核对，槽位也可以被另一件东西占用。[^replica]

## 同一分片存盘重开，按记录恢复实例和关系

**原版 Lua 源码。** 保存记录是重建用的数据，包含 prefab、位置和对象选择写入的状态。世界读档用记录生成新实体；需要接回关系时，本次读档的 `newents` 可以把存档里的旧编号映射到新实体，之后再运行 `LoadPostPass`。配对涡流口用 `EntityTracker` 记出口的旧编号，并在这一步接回出口。只有进入保存和映射的目标才找得到，引用本身无法保住被排除的目标；缺出口的涡流口会跳过传送。只需恢复耐久等自身数据时，直接保存值即可。[^world]

**原版组件的专服验证。** 在 763928 的隔离世界，用测试 Mod 给原版箱子装上原版 `entitytracker` 记录木牌。服务器正常保存并退出，另一个进程载入同一存档。选中的木牌从旧实例 `118667` 恢复为 `104774`，箱子仍指向它，旁边更近的同种木牌 `104776` 保持独立。另一块木牌由夹具明确排除在世界持久化之外，读档后对应关联为空。随后真正移除选中的牌，该关联也变空，干扰牌仍然存在。这次验证覆盖同一世界的组件关系恢复。

## 玩家跨地表和洞穴，沿着状态的保存者找

**背包装着道具下洞。** 原版洞口的 `MIGRATE` 调用 `WorldMigrator:Activate(player)`，地表的 `playerspawner` 处理玩家退场，并按 `userid` 保存玩家会话。绑定期间只由普通牛铃保存牛，离场时铃安排原牛淡出移除。洞穴的 `ResumeExistingUserSession` 恢复库存，铃从自己的记录重建牛并尝试绑定，库存从 `migrationpetowner` 收集已恢复的伙伴，由 `playerspawner` 放在入口附近。玩家会话没有世界读档的 `newents`，也不执行 `LoadPostPass`。自制道具可以直接借用库存迁移和伙伴落位，自己负责保存、原实体退场、重建和绑定。仅设置跟随关系或添加 `migrationpetowner` 都不会自动搬走伙伴。要避免造出第二只，绑定时只留一处保存伙伴，解绑后交还伙伴自己保存。如果玩法允许目的分片已经有同一只伙伴，先按稳定标识查找它，再决定复用还是重建。[^session]

**只把道具投进海上大漩涡。** 散物到达 `oceanwhirlbigportal` 中心且洞穴入口可用时，走 `WorldMigrator:Activate` 的物品分支。若 `migrationpetowner:GetPet()` 找得到伙伴，先尝试道具的 `OnStopUsing`。复查时仍带伙伴或有 `irreplaceable` 标签，会拒绝迁移并走下沉处理。普通牛铃会先解绑，牛留在地表并恢复独立保存。原版的 `Shard_CreateTransaction_TransferInventoryItem` 保存解绑后的铃并移除地表实例，洞穴出口 `oceanwhirlbigportalexit` 用 `itemstore` 排队，玩家翻找瀑布漂浮物时才重建铃。自制道具若想沿用这个结果，应在 `OnStopUsing` 解绑时让伙伴留在地表自行保存，并让道具只保存自身。[^loose]

**喂肉雇到的普通猪人。** 猪人留在地表，由自己的 `follower` 记下玩家账号和剩余忠诚时间。玩家的 `leader` 不把普通随从存进会话。同一账号回到当地，猪人在收到 `ms_playerjoined` 时距离玩家不超过 20 单位、忠诚仍有效，才会接回跟随。加入时超距会清掉这次缓存。临时雇佣可以沿用原版 `leader` 和 `follower`。[^session]

**763928 双专服验证。** 在空服用探针放置已绑定的普通牛铃，补一步原版空间物理更新后，大漩涡吸走铃。原牛留在地表并恢复独立保存，源铃被移除，洞穴瀑布先收到一条无牛的铃记录。一轮只重启洞穴，两边对齐到到货前的第 4 次存档，队列为空。另一轮到货后由地表发起共同保存到第 5 次，重启洞穴并对齐后队列仍有一条。探针调用原版 `Pick(TheWorld)` 取出一枚解绑的铃，洞穴牛数仍为 0。

检查自己的设计时，可以让同一槽位先后装两件同种物品再重开容器，或等猪人忠诚过期再回到地表，看是否接错了对象。原版涡流口的配对恢复、玩家随身带铃走洞口和猪人返程认主，均已核对 763928 的 Lua。玩家与伙伴的双分片往返仍待实测。可继续读[保存恢复接入](save-recovery-architecture.md)。

[^instance]: 原版 763928 `scripts.zip` 成员 `scripts/prefabs.lua:6–12`、`scripts/mainfunctions.lua:373–398,429–437,512–522`、`scripts/entityscript.lua:215–225`、`scripts/components/stackable.lua:159–204`。
[^replica]: 原版 `scripts/components/container_replica.lua:64–74,191–225,434–440`、`scripts/components/inventoryitem_replica.lua:171–191`。双端日志阶段 `pocket1`、`pocket_rebuild`、`boat_hide`、`boat_show`、`boat_close`、`boat_reopen`。
[^world]: 原版 `scripts/entityscript.lua:248–315`、`scripts/mainfunctions.lua:464–510,1109–1128,1207–1213`、`scripts/gamelogic.lua:613–629`、`scripts/components/entitytracker.lua:39–64`、`scripts/prefabs/oceanwhirlportal.lua:54–76`。
[^session]: 原版 `scripts/actions.lua:4109–4115`、`scripts/components/worldmigrator.lua:198–211`、`scripts/networking.lua:303–320`、`scripts/mainfunctions.lua:2101–2128`、`scripts/components/playerspawner.lua:81–104,238–262`、`scripts/components/inventory.lua:192–229,266–324`、`scripts/components/container.lua:979–1005`、`scripts/prefabs/beef_bell.lua:23–67,246–269,357–366`、`scripts/prefabs/beefalo.lua:168–218,904–911`、`scripts/prefabs/pigman.lua:80–111`、`scripts/prefabs/player_common.lua:1466–1469`、`scripts/components/follower.lua:213–259,416–446`、`scripts/components/leader.lua:276–289`、`scripts/tuning.lua:6295`。
[^loose]: 原版 `scripts/prefabs/oceanwhirlbigportal.lua:227–255,338–358,482–575`、`scripts/components/oceanwhirlportalphysics.lua:222–243`、`scripts/components/worldmigrator.lua:165–183,213–232`、`scripts/prefabs/beef_bell.lua:191–202`、`scripts/prefabs/beefalo.lua:168–189`、`scripts/shardnetworking.lua:296–305`、`scripts/components/shardtransactionsteps.lua:126–164`、`scripts/components/itemstore.lua:11–33,45–51`、`scripts/ocean_util.lua:210–255`。
