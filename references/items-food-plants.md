# 物品、武器、料理与植物

农田水肥、作物压力与收获、种子接入见[农田与作物](farming-crops.md)。

用于修改物品机制、修复菜单、制作配方、锅料理或生长/种植。先读当前相近 prefab，再追组件和调用端。此页片段用于说明接口，不是含资产、数值、网络声明的完整 prefab。

新增独立锅料理的配方、调味变体、图标与台词交付流程见 [料理制作](cooker-dishes.md)。

## 物品与武器的实施顺序

1. 从最接近的原版物品确定：手持/穿戴槽、攻击类型、耐久类型、破损后删除还是保留、拾取堆叠、沉水/漂浮、资源名。
2. 公共区建立 Network、动画、客户端必要 tag/数据和浮水；`SetPristine()` 后分离服务端组件。完整边界见 `entities-components.md`。
3. 服务端用 `weapon`、`finiteuses`/`fueled`、`equippable` 等已有组件实现；`SetMaxUses` 设置上限，`SetUses` 设置当前值，二者不是同一个操作。
4. 回调把装备者作为明确参数处理；数值修改用可撤销的 source/key，不能覆盖其它装备的全局倍率。卸下、中断、死亡、存读档都需恢复一致。
5. 查明伤害入口和耐久消耗点，再决定是否需要自定义动作/SG；已有 `weapon`/`projectile` 能实现时不额外手动扣血。

`damagetypebonus:AddBonus(tag, source, multiplier, key)` 的第三参是乘数。`1.1` 表示增加 10%，`0.1` 表示原伤害的 10%，`1` 是不变。位面伤害走特殊伤害和位面防御链，不能表述为无条件忽略一切防御。使用 `planardamage:SetBaseDamage`/`AddBonus`/`AddMultiplier`，按数值需求选择，不猜对称 API 名。

`projectile.has_damage_set` 控制某些武器作为 owner 的情况下使用投射物自身 weapon，**不是防止重复伤害的开关**。`Projectile:Hit` 已会经 `combat:DoAttack` 攻击；自定义 `onhit` 再手工攻击可能重复结算。弧线落点用 `complexprojectile` 等相近原版；Physics 连续飞行和任务位移按命中语义选择，不能仅因旧 mod 用哪种便判优劣。

自定义投掷动作要完成“客户端选动作 → 发送目标/落点 → 客户端预览 SG → 服务端 SG → action.fn/发射 → 命中与移除”全链。`BufferedAction.pos` 是 `DynamicPosition`，用 `GetActionPoint()` 取得世界落点；`canforce` 涉及强制动作和范围处理，**不是保证坐标同步的必填开关**。当前服务端某些 canforce 分支还会重写动作点。旧 throw-chain 示例未给 `_my_target` 赋值，不能当完整模板。只在权威端发射和扣费，声音/画面同步逐个按所选实体与实际路径验证，不把“所有 SoundEmitter 都不跨端”当结论。玩家动作注册/中断参见 `characters-brains-stategraphs.md`。

## 转移、堆叠与装备替换

**地面自动合堆和背包手动并堆要分开查。** 768513 的 `components/selfstacker.lua:18–31,52–77` 在实体唤醒时考察诱饵是否自由、是否燃烧、堆是否已满、有无持有者和配对目标。默认还要求速度平方小于 1。满足条件才安排一次短延时查找，移除时取消任务。给物品加了 `stackable` 并不会自动接上这次查找。手动从个人库存取物还要检查[库存是否可见、动作是否受阻](combat-buffs-containers.md#容器)。

762172 的[物品归属研究](../knowledge/research/native-mechanisms/item_transfer_ownership-af7a26f884a8.json)按调用者、物品实体和成员位置区分结果。

| 接入点 | 需要核对的行为 | 研究 ID |
|---|---|---|
| Inventory 交付 | 普通格、装备堆、溢出容器、活动物和掉落有不同去向；读取返回值时同时核对剩余实体、数量与 owner | EXP-ITEM-001 |
| Container 转移 | 源取出、目标交付、剩余返还分阶段执行；`GiveItem` 的 true 是控制流值，自定义兼容谓词非对称时不能据此承诺全接收 | EXP-ITEM-002 |
| Stackable 拆并 | 区分源、目标与拆出的新实体；源退出或数量事件早于目标最终数量写入 | EXP-ITEM-003 |
| Equip / Unequip | onequip 早于最终写新槽，onunequip 早于清旧槽；回调抛错会中断后续写槽 | EXP-ITEM-004 |

**主栏满了，背包还有空格或同类堆。** 先跟作者确认「物品栏」是否包括已装备的背包，鼠标活动格和未收余量怎么处理。允许背包时可沿用原版 `GiveItem`，按实物最终去向验收。763928 的 `GetNextAvailableSlot` 返回槽和所在库存，找到槽可能只是找到了背包的同类堆。`CanAcceptCount` 也可将背包空格和可并堆的余量计入。只收主栏时，按 `1..inventory.maxslots` 用 `GetItemInSlot` 和 `CanTakeItemInSlot` 筛主栏槽，有物品的槽再用 `CanStackWith`、`RoomLeft` 确认能并多少。交付前复查，显式传主栏槽，只交该槽能容纳的数量。建议槽失效时 `GiveItem` 会重选，超过可并量的余物也会再次分发。拆箱收集可以将未收余量留在箱边。用主栏全满、只可并一部分、背包空和已有同类堆做对照，分别核对主栏、背包、鼠标活动格与箱边地面。763928 隔离专服上，只查「有槽」的实现把两块板并进背包原堆，明确选择主栏的实现将它们留在箱边。见 `scripts/components/inventory.lua:231–249, 777–779, 813–968, 1086–1214`。

## 修复机制：先选原版合同，再验证菜单

| 需求 | 当前入口 | 应检查的边界 |
|---|---|---|
| 按材料数值回复工作量/生命/新鲜度/耐久 | `repairable` + `repairer` | `MATERIALS`、材料 tag、可修状态 tag、服务端再次验证 |
| 原版套件式修满，破损保留并修复 | `MakeForgeRepairable` + `forgerepair` | `FORGEMATERIALS`、破损/修复回调、初始化/读档后的状态 |
| 赠送材料触发独特效果 | `trader` + 原版 GIVE 或限定的自定义动作 | 接受测试、消费数量、拥有者权限、失败原因 |

当前 forge 明确支持 `finiteuses`：`finiteuses` 的属性钩子更新 `forgerepairable`，`forgerepair:OnRepair` 调用 `finiteuses:SetPercent(1)`；原版 `sword_lunarplant` 和 `voidcloth_scythe` 正在使用。旧文档的“forge 废弃/永远不能修有限次数武器”错误。

材料和目标的权威组件通常在服务端添加；动作组件登记与网络 tag 让客户端挑选动作。菜单缺失应逐层查 `RegisterComponentActions`、材料枚举、tag、骑乘/持重等条件，不能把 `repairer` 无条件移到两端。`USEITEM` 回调不能依赖客户端不存在的 `target.components.trader`；客户端用实际同步的信息筛选，服务端 `CanAccept`/`Repair` 再决定是否成功。

不要为了一个武器把原版 `nightmarefuel.components.repairer.repairmaterial` 改成独占自定义值，这会改变原本修复对象。优先复用既有材料合同，或使用独立材料/限定动作。材料枚举和名称属于设计选择，未约定时询问。

`SetUses` 在归零路径可能先发出负百分比再钳到 0；需要保留破损物品并且观察到 UI 残留时，可在自己的破损处理末尾再次同步 0。不要把此项目修复扩大成所有物品都必须重复 `SetUses(0)` 的规则。消费堆叠材料只取单件，不能 `inst:Remove()` 删整组。

## 制作配方与蓝图

当前环境版签名为 `AddRecipe2(name, ingredients, tech, config, filters)`；可选项放 `config`，不是旧 `Recipe` 的位置参数。以下函数只展示已获批准的数据如何接入：

```lua
local function RegisterItemRecipe(name, ingredients, tech, atlas, image, builder_tag)
    return AddRecipe2(name, ingredients, tech, {
        atlas = atlas,
        image = image,
        builder_tag = builder_tag,
    }, { "WEAPONS" })
end
```

- `builder_tag`、技能限制、`nounlock`、`product`、`numtogive`、placer、过滤器分别核对当前 `recipe.lua`/`builder` 消费者；更改 tag 后必要时更新制作菜单。
- 科技值查 `constants.lua` 中 `TECH` 和相应 prototyper，不能把相似枚举一概解释成同一个科技站。`TECH.LOST` 是高科技门槛，不自动决定蓝图从哪掉落。
- `blueprint.lua` 只为满足 `CanBlueprintSpecificRecipe` 的配方创建具体蓝图；`nounlock` 或 `builder_tag` 会排除，至少一个科技值大于 0 只是另一条件。先确认具体蓝图已注册再加掉落。
- 改解锁方式时追踪旧掉落、teacher 与存档已学配方，不能机械删除所有旧代码；是否迁移由项目设计决定。
- Inventory `imagename`、配方 `image`、XML Element 名与注册接口对 `.tex` 的约定不同。逐处追消费者；图标可映射到不同图集，不要求所有文件名完全相同。

## 材料消费、制作回调与采集

762172 的[制作与工作研究](../knowledge/research/native-mechanisms/crafting_work-c262f04f7209.json)补全从查询到实际消费的调用链。

| 问题 | 原版阶段 | 研究 ID |
|---|---|---|
| 材料与折扣 | `HasIngredients`、`GetIngredients` 与 `RemoveIngredients` 分别查询、规划实体数量和消费；计划不构成预留，折扣护符另监听消费事件扣次数 | EXP-CRAFT-001 |
| 产物初始化 | onPreBuilt 读取消费前计划；主产物交付或结构事件后再进入 OnBuilt/OnBuiltFn，普通非堆叠额外产物不经过同一主产物初始化段，但 768513 已对它们传入[皮肤和制作者参数](mod-skin-system.md#普通物品从制作到换回默认) | EXP-CRAFT-002 |
| 工具消耗 | Tool 能力、Workable 工作量和 FiniteUses 动作次数各有入口；普通动作先工作及回调，再对仍有效的工具通知 OnUsedAsItem | EXP-CRAFT-003 |
| 工作完成 | 树倒后可替换为 DIG Workable，而旧 CHOP 回调栈继续完成；矿石和月壳的掉落分别追各自 onwork/onfinish/workfinished | EXP-CRAFT-004 |

## 锅料理：配方数据与可食实体是两层

改食物保鲜倍率时，768513 要从 `components/perishable.lua:60–177` 的 `CalcModifier_Internal(owner, ambient_temperature)` 追到实际更新。先看直接持有者的 `preserver`、冰箱标签与 `checkequip`，符合条件时才查其他装备的 `heater.equippedheataffectsinventory` 和 `GetEquippedHeat()`。正向供热可以取消冷藏判定，符合条件的吸热装备可提供冷藏。口袋维度容器取世界温度，通常情况取持有者或物品处的局部温度。用同一份食物对照主栏、背包、加热或吸热装备，分开记录腐烂倍率和热食本身的降温。

注册 `AddCookerRecipe("cookpot", recipe)` 只提供烹饪规则，不替代产品 prefab。按需求为其它锅分别注册；环境版已经标记为 mod food，第三个 `true` 参数不是必要开关。

1. 定义 ingredient tags，复核 `AddIngredientValues` 会替换该名字原有 tags；修改原版食材时不能不知情覆盖全部属性。
2. `recipe.test(cooker, names, tags)`：`names` 为具体食材计数，`tags` 为累计食材值，允许字段缺失。准确数量用比较而不是仅判断真值。
3. `priority` 决定候选最高档；同档按 `weight` 选择。根据用户想保留的原版料理测试组合，不能一律 `priority >= 30` 抢优先级。
4. 明确写入正数 `weight`。当前排序/总和部分虽有 `or 1`，实际抽取减法仍直接使用 `weight`；遗漏项被选中处理时可能报错。
5. 产品 prefab 有完整 Network/Pristine 分界、edible、perishable、inventoryitem/stackable、名称台词、资产和实际饮食分类。
6. `preparedfood` 是原版调味链使用的协议。若允许调味，还需对应调味配方和产品 prefab；仅加 tag 不完成接入。`FOODTYPE` 当前无 FISH，鱼类食材 tag 与 `edible.foodtype` 不是同一集合，按实际饮食设计选有效枚举。

下面只定义一个“精确三类食材计数”测试器，数量和合法 ingredient key 由已确认设计提供；这避免教程“想要 1 蛋 2 灰 1 硝石，代码却仅检测存在”的偏差：

```lua
local function MakeExactIngredientTest(expected)
    return function(cooker, names, tags)
        for name, count in pairs(expected) do
            if (names[name] or 0) ~= count then
                return false
            end
        end
        for name, count in pairs(names) do
            if count > 0 and expected[name] == nil then
                return false
            end
        end
        return true
    end
end
```

## 植物、生长与种植

`growable` 的 stages 至少区分：`fn` 应用某阶段静态状态，`time` 函数给该阶段剩余生长时间，目标阶段 `pregrowfn`/`growfn` 在转移时执行。`SetStage` 本身不代表设置新计时，应检查当前任务是否需重启。

**`time = nil` 不表示暂停：缺少 time 函数会回退 10 秒。** 停止用 `StopGrowing()`，或给 `time` 提供返回 nil 的函数；自然转移到非循环最后阶段时组件会停止，但手工在最后阶段 `StartGrowing()` 仍不能据此假定不建任务。`growonly`、`loopstages`、休眠/离线追赶、魔法生长各有独立语义。

```lua
local function NoFurtherGrowth(inst, stage, stagedata)
    return nil
end

local function ConsumeOneSeed(inst)
    local item = inst.components.stackable ~= nil
        and inst.components.stackable:Get() or inst
    item:Remove()
end
```

种植流程先验证并成功创建树苗，再消费一颗种子；失败不要消耗整叠。选 `DEPLOYMODE.PLANT`/DEFAULT/CUSTOM 时读两端实现：当前 `deployable:CanDeploy` 与 `inventoryitem_replica:CanDeploy` 都支持实体字段 `_custom_candeploy_fn`，需要自定义时将纯查询函数放公共初始化，并设置 CUSTOM。无需默认 monkey-patch 整个 replica。客户端显示可种，服务器仍需重新校验。

树木还要核对：各阶段动画是否真实存在、砍伐/挖树桩、燃烧/烧焦、掉落、风摆/物理、季节/魔法增长、守卫生成、自然生成与种植初始阶段、存读档。洞穴 0.75 倍、四阶段、默认高大等均是某项目设计，不能成为所有植物的硬规则。

## 证据与验证入口

在当前原版 scripts 下按函数名检索；行号仅为 2026-09-27 核验环境的快照定位，源码基线见 [environment-tools.md](environment-tools.md)：

| 主题 | 定义与调用链 |
|---|---|
| 物品骨架、装备 | `prefabs/spear.lua`；`components/equippable.lua:68-122` |
| 伤害、投射物 | `components/damagetypebonus.lua:10-53`；`components/planardamage.lua`；`components/spdamageutil.lua:23-30,99-119`；`components/projectile.lua:225-251` |
| 投掷落点与强制动作 | `bufferedaction.lua:2-9,90-96`；`components/playercontroller.lua:5068,5107-5113`；`actions.lua:310-320` |
| 修复菜单与结果 | `componentactions.lua:1279-1299,1679-1699` → `components/repairable.lua:106-182` / `forgerepair.lua:28-60`；`standardcomponents.lua:1851-1884`；`finiteuses.lua:1-7,64-78` |
| 配方与蓝图 | `modutil.lua:732-749` → `recipe.lua:229-234`；`prefabs/blueprint.lua:44-74,241-249` |
| 料理 | `modutil.lua:643-646` → `cooking.lua:9-29,46-68,238-287`；`prefabs/preparedfoods.lua:43-149`；`preparedfoods.lua` |
| 生长与种植 | `components/growable.lua:42-78,121-148,207-218,249-311`；`components/deployable.lua:104-146`；`components/inventoryitem_replica.lua:327-352`；`prefabs/pinecone.lua:3-16` |

按实际改动验证：装备/卸下与伤害只结算一次；破损后修复菜单与消费；配方可见性/科技/蓝图；食材正例反例和冲突组合；种植剩余堆叠数量；生长、休眠、保存后重载。显示资源、客户端动作预测、远程玩家菜单与几何放置兼容必须用真实客户端，语法或无头成功不能代替。

## 759671：嵌套所有者与施工停止

`components/inventoryitem.lua:501–506` 的 `GetGrandOwner` 沿 owner 的 inventoryitem 向上递归；递归结果为 nil 时回退本层 owner，无直接 owner 时返回 nil；地面容器本身可以成为返回值。因此 `GetGrandOwner() ~= nil` 不等于玩家持有，访问 combat/inventory 前要判断实际实体及组件，不能与只检查直接 owner 的 `IsHeld` 互换。地面容器、套娃容器与真实玩家场景仍需复验。

`constructionbuilder:StopConstruction` 在 `:107` 改为 `PushEventImmediate("stopconstruction")`；SGwilson `constructing` 的 `:19941–19957` 使用 `statemem.stoppedconstruction` 避免退出时再次停止。包装该方法或复制 onexit 时保留新重入/退出边界。这是 constructionbuilder 的链路，不能泛化成普通 builder API 全部改版。

相关工程案例：[配料查询和消耗范围一致、保留原物品身份](lulu-transactions-crafting.md)，按其中的项目条件与验证范围使用。

## 把材料投进建筑，过一段时间来收成品

原版堆肥桶的投料动作、单件扣料、计时和采收都可直接追到同一座建筑。具体调用顺序和原料、成品的保存位置见[投料加工和收取成品](processing-and-collection.md)。

## 从自己和指定公共容器各取一份材料

若玩家从原版制作栏直接制作普通背包物品，先用 `AddRecipe2` 登记配方。在通常付费、未预付且无放置预览的路径上，游戏用制作者的 `Builder:DoBuild` 检查并扣除材料。可用物品栏、装备背包、活动位以及允许参与制作的已打开容器。普通箱子即使就在旁边，关着时也不会参与。若玩法要求分别从明确指定的库存或格位取料，再看下文的专用结算。同一分片内，两人都看见公共箱里最后一份材料时，窗口显示的余量只供预览。以背包里的工具从自己的种子和公共箱的肥料换幼苗为例，确认请求到服务器后才可决定结果。把许可检查、两处取料、产出和失败归还放在公共库存对应的同一次服务器结算，不在开窗时预扣。工具已经交给队友、玩家关窗，或箱子已空时，旧请求应在取料前拒绝。
1. 用实际发起者确认操作资格、工具当前归属、打开的会话和公共箱的身份与距离。分别查玩家允许的物品栏或本人背包格，以及明确选定的公共箱格，按规则选到两个具体实体和格位。玩家身上另有肥料、公共箱恰好也有种子时，仍只认指定的两处来源。窗口若显示某个箱子的库存，确认时还应核对玩家所选的是同一个箱子。
2. 同一个公共库存给所有入口共用一个服务器结算点。两份当前都够才开始，取得公共箱的那一件，重新确认会话和个人格仍有效，再取发起者的那一件。忙标记覆盖两次取料、交付与归还，防止同步库存回调重入该入口。拆堆前核对格位与归属，取出后核对源格或堆叠数量及离手的实物，不能只看 `RemoveItem` 是否返回非空。
3. 两件都已暂取才交付成品，确认交付后销毁暂存的两件。第二次取料或交付失败，清理仍留在暂存中的产物并把已取实物退回各自来源，优先原格。预先明确原格被占或来源失效时的归还出口，实测包含回退后的格位、数量和地面物品。后一份确认重新读取库存，看到公共材料用尽就拒绝，输掉的人保留种子，也不会拿到幼苗。客机按服务器结算刷新余量及结果。此顺序用于同一分片内一次同步处理，恢复范围取决于能否定位已取出的实物。任意外部监听中途抛错后的恢复尚未验证。

### 普通配方的混合选材

非免费、未预付、无放置预览的普通物品制作可沿用 `Builder:DoBuild`。它按 `HasIngredients` 检查，在 `GetIngredients` 取当前的实体和数量，再经 `RemoveIngredients` 逐件消费。`Inventory:GetCraftingIngredient` 先搜允许参与制作的已打开容器，再搜物品栏、溢出背包和活动位。配方按材料类型与数量查找，所以打开另一个箱子时也可能从那个箱子拿种子，身上的肥料也可参与。材料表只是当前的选材结果，消费没有返还另一来源的步骤。763928 地表专服用同一个测试角色与原版火把配方确认了这个区别。人物物品栏两份草，旁边原版木箱两根树枝，箱关着时制作失败且材料不变，经 `RUMMAGE` 打开后制作成功，两边都归零并收到一支火把。

`Inventory:Has(..., true)` 计入符合制作条件的打开容器，`ConsumeByName` 只从物品栏、活动位和溢出容器消费。两者直接混用会出现检查有料却从另一处扣费或扣不到的情况。`Inventory:RemoveItem` 和 `Container:RemoveItem` 都存在没在约定库存找到物品却返回原实体的分支，物品栏的拆堆分支甚至早于格位扫描。

**原版施工与种植先例。** `ConstructionBuilder:StartConstruction` 给单座工地安排一名施工者并打开该玩家的临时施工容器。`ConstructionSite:OnConstruct` 从已经放进施工容器的实物逐类累加材料，可只交其中一种。每座工地的施工者字段只能保护该工地，两座站共用一个库存时仍需把忙标记放在共同结算点。`PLANTSOIL` 从玩家 `Inventory:RemoveItem` 取一件种子，种植返回成功即结束，返回失败走 `Inventory:GiveItem(seed)`。这里可以借用“暂取、尝试、归还”顺序。施肥独立走 `FERTILIZE`，应用成功后再由 `Fertilizer:OnApplied` 按物品是否有使用次数来处理消耗。

原版位置以 763928 `scripts.zip` 为准。`scripts/components/builder.lua:500–517,546–565,657–738,918–945`，`scripts/components/inventory.lua:1390–1454,1507–1549,1697–1754,1772–1799`，`scripts/components/container.lua:520–558,1009–1053`，`scripts/components/stackable.lua:103–149`，`scripts/components/constructionbuilder.lua:42–108,127–147`，`scripts/components/constructionsite.lua:87–120`，`scripts/components/fertilizer.lua:30–48`，`scripts/actions.lua:1812–1841,4727–4745`。窗口按钮如何到达权威端见[容器按钮](combat-buffs-containers.md#背包右键打开小货仓原来的解绑移到窗内按钮)。

### 便携苗圃怎么用这些原版部件

样例用原版 `RUMMAGE` 开工具容器。点击本地 `buttoninfo.fn` 后经自有 Mod RPC 发送工具与本次的容器 `opener` 实体。服务端 `Grow` 核对当前 `opener`、`IsOpenedBy` 和持有格，即使同一人关窗再开，旧会话的请求也要拒绝。种子从玩家物品栏或装备的普通背包取。服务端以距离选最近的专用箱，等距时拒绝，成品进工具的单个只取格。最近箱、限普通背包和单成品格都是这个样例的玩法。分别按公共箱和玩家挡住同步重入，取料之间复查权限和目标。成功按成品实际入格与归属确认。材料退回优先原格，原背包已经离手时退到原玩家的物品栏，箱放不下或已失效时在记录的来源位置落地。

`Container:GiveItem` 写格后还会发库存事件。只有槽位或实际交付状态能说明效果是否已发生，避免因事后异常再发一件。反过来，`Container:RemoveItem_Internal` 清格后才通知 `itemlose` 并执行 `OnRemoved`，`Stackable:Get` 也会在返回拆出的单位前触发 `stacksizechange`。只有已取得并能定位的实物可按上述路径归还，任意第三方监听抛错、擅自搬移产物或跨分片独立回滚仍需另行设计和验证。

### 运行结果

便携苗圃 0.1.0 在隔离 763928 地表专服已通过 10 个结算场景。夹具让同一世界内的两名测试角色各自生成确认请求，在同一模拟帧分别按 AB 和 BA 顺序调用实际服务端入口。两次都只有赢家少一份种子、箱少一份肥料、赢家的私有格多一株，地面无新增。测试覆盖关窗、换手、错来源、距离变化及成品格满。人为令成品格 `GiveItem` 返回 `false` 后，种子和肥料回各自来源、无成品及地面增量，重试成功。另测了箱的 `itemlose` 内关窗时归还肥料，以及 `stacksizechange` 内让第二人重入时的拒绝。竞争次序和交付失败由夹具控制，双真人网络竞速及第三方监听抛错的恢复尚未验证。

一名真实非房主客机已通过鼠标输入走原版背包右键、点击育苗、用物品格取走成品的流程。再次点击时肥料已空，专服拒绝、种子仍为一份、无新成品。这组只覆盖单名客机的控件与服务端回执，截图未取得。

单地表的冷重开也已验证。保留一株未取成品的苗圃放进木箱，公共箱剩两份肥料。下一进程读到同一世界快照，仍有一株待取和两份肥料。走原版物品格取出后再开，成品格为空，第二次无物可取。此结果覆盖正常保存和冷重开后的容器实物，异常中断时的事务恢复仍待验证。

协作补给站 0.1.2 的隔离专服已通过一条单材料反例。完工后执行第二次已缓存的捐砖动作，服务端返回 `READY`，发起者的石砖仍是 `1→1`，公共进度保持 5。该样例通过地表世界组件共享结算，`busy` 防同步回调重入，只扣发起者一块石砖。
