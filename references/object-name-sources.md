# 查物品 ID、房间显示名与改动原版对象的 Mod

## 从显示名查物品 ID 和定义

只知道屏幕上的道具名字时，先用游戏版本的脚本归档查物品 ID，再顺着位置找原版或 Mod 的代码定义。翻译和俗称也可能给同一件东西不同叫法，记下玩家拿着什么、指着什么、能做哪一步，再核对候选。从完整知识包根目录执行以下命令。
```powershell
python -B -X utf8 scripts/dst_zip_tool.py --zip "<游戏的 scripts.zip>" name "晾肉架"
python -B -X utf8 scripts/dst_zip_tool.py --zip "<游戏的 scripts.zip>" name "拖网" --mod-root "<要核对的 Mod 目录>"
```

**同一个中文名能指两件东西。** 765779 的原版简中把 `MEATRACK` 和 `MEATRACK_HERMIT` 都译作“晾肉架”。如果玩家说“我在科学机器旁自己做的、能挂三份”，打开 `scripts/recipes.lua` 找玩家配方，再在 `scripts/prefabs/meatrack2.lua` 找 `MakeMeatRack("meatrack", ..., 3, ...)`。这个工厂在同一文件还造出其他架子。普通架的 `container` 放真实食物，`dryingrack` 管理加工，架子自己的 `AnimState` 绘制三个格子的绳和食物。决定改计时、物品还是画面时，沿相应的消费者继续读。仅凭文件名或译名选对象，很容易改到另一座架子。 [普通架的晾晒与领取](drying-rack.md)

**判断物品是原版自带还是某个模组加的，顺着 prefab 注册和实际加载入口核对。** 找到中文名字后，分别确认谁定义了物品、谁命名、谁改了这个行为。 例如 765779 原版把 `FISHINGNET` 译作“渔网”，`scripts/prefabs/fishingnet.lua` 有注册，但文件注明未使用，`scripts/recipes.lua` 中那条配方已注释。玩家说“挂在船上，装到一半看物品格”时，本库原有案例来自《云霄国度》1.0.50。该 Mod 将 `TRAWLNET` 译作“拖网”，并从 `scripts/prefabs/trawlnet.lua` 注册自己的实体。若 Mod 只给原版名称赋了新文字，继续查它有无加载新 prefab、接入原版回调，以及该局实际启用的 Mod 和配置，才能把现象归给对应实现。[拖网的实际满度与显示](trawlnet-inventory-hud.md)

**没有搜到俗称时，回到玩家观察。** 玩家说“黄杖朝地上施法，那里出现照明的星”，普通法杖里仍有两个候选。星能取暖、烹饪时，查“唤星者魔杖” `yellowstaff`；星让周围降温时，查“唤月者魔杖” `opalstaff`。两者都在 `scripts/prefabs/staff.lua` 注册，经 `staff_common.lua` 选不同的光源。只有俗称时先列候选，再追问一次能区分它们的操作。显式扫描的 Mod 根以外、按配置执行的文本、运行时拼出的名字或后来覆盖的行为，须到对应来源继续查。[原版黄杖的完整施法链](chain-active-skill.md)

## 房间里实际生效的道具名字

**先比同一房间、同一分片、同一件道具和同一个界面。** 记录谁看到什么名字、各自的游戏语言、物品当时的状态。制作详情直接查配方的 `nameoverride`、配方名或产物 ID 所对应的 `STRINGS.NAMES`。物品栏悬停则读实例的 `GetDisplayName()`，地面鼠标提示还要看当前动作和提示覆盖。这样可以分辨整个类型的名称、单件状态和界面自己给出的名字。查 `scripts/widgets/redux/craftingmenu_details.lua:249–255`、`scripts/widgets/itemtile.lua:457–465`、`scripts/widgets/hoverer.lua:52–96`。

**要知道房主的改名配置最后生效了什么，逐端核对实际写入。** 从该分片的 `modoverrides.lua` 找启用的 Workshop ID 与 `configuration_options`，再在服务端和观察者客机的日志里确认实际版本。客机加入时临时启用房间要求所有客机安装的 Mod，也可能自行启用翻译 Mod。临时启用时，Mod 入口里的 `GetModConfigData(键)` 读房间下发的选项，`false` 保持为 `false`，缺键返回 `nil`。显式写 `GetModConfigData(键, true)` 则查本地选项。下载名单、订阅和文件夹提供候选。沿 `modworldgenmain.lua`、`modmain.lua` 及其导入，确认写入条件和成功执行的顺序。在 765779，`priority` 大的先执行，同值按 Mod 显示名比较，缺有效名字时用目录名。用 `Mod: … Loading modmain.lua` 和后续报错核对，`Loading mod:` 名单在排序之前。同键的多次写入还需分清初始化、后续翻译和回调。查 `scripts/mods.lua:490–553`、`scripts/networking.lua:347–359`、`scripts/modutil.lua:34–62,329–331`、`scripts/modindex.lua:779–790`。

**同一个改名配置也可能得到不同语种的名字。** 游戏在 `modmain.lua` 执行结束后还会按当前语言词表翻译一次。同键有非空 PO 译文就能覆盖 Lua 刚写的 `STRINGS.NAMES`，无需匹配 PO 的英文 `msgid`。例如原版 `amulet` 的键是 `STRINGS.NAMES.AMULET`。本机 Workshop 的 Uncompromising Mode 1.5.5.0 先写 `Lesser Life Amulet`，即使关闭 `lifeamulet` 的玩法补丁，独立导入的名表仍会写入。其汉化 `2026.3.11` 后写「次级生命护身符」。若这两份入口都执行、词表未被其他 Mod 修改且实例走默认名，英文客机可见汉化写的文字，简中客机会将同键再译成「重生护符」。专服用集群语言，Steam 客机查自己的游戏语言。查 `scripts/main.lua:193–202,399–402`、`scripts/translator.lua:166–179,200–215`、两包可达的 `init/init_names.lua`。 [UM 2039181790](https://steamcommunity.com/sharedfiles/filedetails/?id=2039181790) · [汉化 2751937554](https://steamcommunity.com/sharedfiles/filedetails/?id=2751937554)

## 单件道具改名、同步与存档

**只给其中一件改名时，沿它的实体取名。** 新实例生成时，`SetPrefabName` 将当时名称表中的默认名写入 `inst.name`，已有实例可能保留旧值。`GetBasicDisplayName()` 依次读取 `displaynamefn` 的返回值、`nameoverride` 所指名称键、本地词语过滤后的玩家命名和 `inst.name`。外层 `GetDisplayName()` 还会附加潮湿等状态文字。排查时同时看该端当前的 `STRINGS.NAMES`、实例底名和界面读到的结果。需在现有名字上显示状态时，保留原有命名路径并在显示时取当前值，避免在回调里再次调用会进入同一个回调的取名方法。要让大家都看见，由服务端写入这件实体的名字或标记并同步给客机。其他同类实例继续走自己的取名路径。查 `scripts/mainfunctions.lua:387–410`、`scripts/entityscript.lua:687–766,840–844`。

**同步和保存真正属于那一件的数据。** 大家应看见同一件的自定义文字或标记时，由服务端确认并写入这件实体，使用合适的 Replica 或 netvar 让客机和晚加入者读到当前值。原版给牛命名走 `named`，组件保存名字和命名者，`named_replica` 复制名字，客机再走自己的词语过滤。若只是加可翻译的前缀，通常只同步标记或枚举，显示端从自己当时的底名生成结果。需要关服重开后保留时，在所属实体的持久化路径保存同一业务值，读档恢复后重新驱动同步。核对另一个同类实例、真实非房主、晚加入和磁盘重开。查 `scripts/prefabs/beefalo.lua:884`、`scripts/components/named.lua:9–50`、`scripts/components/named_replica.lua:1–27`。 [同步与重进](networking-rpc.md) · [存档与恢复](save-recovery-architecture.md)

## 验证范围

765779 原版经过源码核对。上面两份 Workshop Mod 的版本、导入及赋值来自下载副本，组合后的名字为按所列条件推导，该组合未实测。另用两个受控改名 Mod、英语专服和真实非房主图形客机分开复跑了英语与简中。两份 Mod 都加载时，普通燧石在英语客机显示 `Indigo Flint`，在简中客机恢复「燧石」。另试了英语客机只加载第一份 Mod，能正常进房，普通燧石显示 `Amber Flint`，而专服仍是 `Indigo Flint`。同步标记只把其中一块的悬停名换成 `Tagged Flint`。这组复跑覆盖实际悬停，晚加入和磁盘重开仍待另验。

## 已知 prefab，怎么查哪个 Mod 给原版对象加了新效果

房间里有个物件比原版多了一项能力时，先从当前分片 `modoverrides.lua` 列出启用的候选模组，核对服务端和客机实际加载的版本与配置。知道预制体代号后，对每个候选从知识包根运行 `python -B -X utf8 scripts/dst_mod_hooks.py --mod-root "<Mod 目录>" <prefab ID>`。沿 `modmain.lua` 加载入口、导入、分支和回调，定位哪个 Mod 给原版物品追加了功能。`MATCH` 定位源码位点，`LEAD` 和 `UNRESOLVED` 标出还需手查的环境、动态目标与导入。用当局有效配置重走玩家操作，才能确认实际效果来源。

**查虫洞地图标记时，分别验证位置和可见性。** 世界实体染色、大地图图标、个人发现记录可读取不同的配置及数据。沿原版动作和传送组件核对同一玩家的实际出口，沿对应 Mod 的配置、服务端写入和客机界面分别核对图标与染色。静态检查只能定位候选代码及其条件，记录当局各端的配置值和实际结果后再归因。
