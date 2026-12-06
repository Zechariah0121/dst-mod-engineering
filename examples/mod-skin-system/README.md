# 自有免费皮肤示例

给自己的角色、普通物品和装备做皮肤，可以从这个示例改起。房主或专服与参加游戏的客机安装同一个 Mod 就能使用。示例登记五个随 Mod 提供的免费外观 ID，官方服饰仍按玩家原有的账户库存选择。

Lua、图标、人物卡片和图标生成脚本都在包里。为了让换皮的前后差异容易辨认，世界画面从游戏安装里读取基础美术。人物使用威尔逊、薇洛及各自幽灵的造型，物品使用燧石和金块，装备用普通长矛、战斗长矛、草帽和高礼帽。作者可以在配置表换成自己的 build。

## 先跑一遍

1. 把整个文件夹复制到游戏 `mods` 下，文件夹可命名为 `kbskin_demo`。在世界的“服务器 Mod”里启用“自有免费皮肤示例”。
2. 正常选人，选择“换装示例人”。在外观界面选“基础外观示范”或“另一套基础外观示范”，然后进房；两套正常外观暂分别使用 Wilson/Willow 的基础造型。
3. 角色初始携带示例石片、示例手持物、示例帽子和清洁扫把。三种示例物品也能在制作栏用一根树枝制作；制作界面可选默认或对应免费变体。
4. 把物品放在地上，用原版清洁扫把切换外观；重复使用可回到默认。观察地面造型和拾取后的图标。长矛/帽子分别观察装备、脱装、再次装备；帽子和手持物可以同时穿戴。
5. 建立原版衣柜，正常右键换装；角色 base 与 body/hand/legs/feet 服饰使用原版 UI。身体、手、腿、脚的官方服饰仍需要账号原来拥有，示例不赠送它们。
6. 测试死亡成幽灵、复活、退出重进、保存重开。角色由原版 `skinner` 保存皮肤名/服饰/模式，物品由原生实体记录保存 `skinname` 和 `skin_id`。示例不新增重复的存档字段。

原版可能按平台和联机/离线状态限制皮肤 UI；本例没有伪造 `IsOnlineMode` 或 `HasSupportForOfflineSkins`。原生入口的静态接线不等于所有平台的离线支持。示例角色不接受清洁扫把换本体，避免将人物误当普通物品；人物走选人和衣柜。

## 对象与默认值

| 自有 base prefab | 默认 | 免费变体 |
|---|---|---|
| `kbskin_demo` | `kbskin_demo_none` | `kbskin_demo_mint` |
| `kbskin_demo_token` | `skinname=nil` | `kbskin_demo_token_mint` |
| `kbskin_demo_blade` | `skinname=nil` | `kbskin_demo_blade_mint` |
| `kbskin_demo_hat` | `skinname=nil` | `kbskin_demo_hat_mint` |

角色默认皮肤是实际的 `<角色>_none` prefab。物品默认是无皮肤状态，**不要把角色 `_none` 的处理套到所有物品上**。`PREFAB_SKINS_IDS` 的值只是 UI/RPC 使用的皮肤数组索引；它不是平台库存实例 ID，也不是实体保存的 `skin_id`。本例仅在自有物品与对应自有皮肤精确配对时传 `skin_id=0`。

## 接进自己的 Mod

主要接点只有三层：

- `scripts/kbskin/data.lua`：填你自己的 base prefab、皮肤 ID、bank、build、animation、图标、装备 swap build/symbol。文件下方另有明确的 `owned_bases` / `free_skins` 授权名单与固定命名空间检查；单改美术表不会给任意 ID 开通所有权。移植时有意识地把命名空间、两张名单与美术表一并改成自己的。不要把官方或别人的库存皮肤塞进来。
- `scripts/prefabs/kbskin_demo_skins.lua`：把角色注册为 `type="base"` 并提供 `skins.normal_skin` / `skins.ghost_skin`；普通物品和装备都为 `type="item"`。通过标准 `PrefabFiles` 加载，避免仅在 `modmain` 早期写 `Prefabs` 后被重建清掉。当前 `CreatePrefabSkin` 不复制 `info.clear_fn`，所以本例把清理回调赋给返回对象。
- `scripts/kbskin/visuals.lua`：物品 init/clear 改地面 build、图标并刷新当前装备者。把 `Equip` / `Unequip` 合并到你已有装备回调，保留原有能力、耐久、FX 和退出行为。头部与手持装备分别恢复自己的符号和层，不能只恢复图标。

`modmain.lua` 声明资产、登记配方、调用 `AddModCharacter`，最后安装局部适配。移植时保留已有的 `Assets` / `PrefabFiles`，追加所需内容；不要用本例的整张表覆盖作者已有配置。每个新物品 prefab 需要独立的构造器。本例的构造器很简单，实际接入应使用你已有物品的构造器。

角色构造器有一处**仅供占位美术演示**的处理：公共 `MakePlayerCharacter("wilson", ...)` 用基础 Wilson 初始化，再把返回的 prefab 名改成 `kbskin_demo`。当前源码的该参数用于初始 build、小地图图标、头骨资产及返回 prefab 名。本例没有注册/覆盖 `wilson`，玩家、存档和皮肤白名单使用的仍是新 prefab。真正移植到已有原创角色时，直接使用原角色的 `MakePlayerCharacter("你的角色", ...)` 和完整美术声明，删除这段占位适配。

如果角色会变身或有更多 `skin_mode`，需把这些模式的 build 一并放进每套角色皮肤的 `skins` 表，并核对原有 `SetSkinMode` 调用。角色拆件的服装兼容、特殊帽子、身体装备、骑乘/变身装备、额外发光 FX、浮水表现、堆叠和变形物品不由这个小例子代写；按自己的 prefab 生命周期追加接线和实测。

## 四个适配边界

`scripts/kbskin/install.lua` 把原生选人、衣柜、制作和扫把已有链路接起来，不重写整个皮肤系统：

1. 向自有 base 的 `PREFAB_SKINS` 追加条目并重建该表的索引，保留已有条目；角色 affinity 也只追加自有 ID。
2. 三个所有权查询只为 `data.by_id` 中的免费自有 ID 返回可用。所有官方和第三方 ID 调用之前的方法，保留全部参数及返回值；不写账号库存。
3. Spawn/Reskin 只在免费自有物品和其 base 配对时使用 `skin_id=0`。把自有皮肤 ID 串到另一个 base 时，Spawn 回落到原 base 的无皮肤实例，保留物品及后续读档；Reskin 拒绝修改并保留现有实体。普通官方/第三方输入继续原函数。人物由 `skinner` 管理，拒绝借 `ReskinEntity` 给人物套物品皮肤。
4. 自有角色构造原版 Loadout 时临时使用角色名单副本，让原生构造器创建 base 页；成功和报错都恢复原表。原版 `ValidateSpawnPrefabRequest` **先完整执行**，随后只给已接受的自有角色恢复白名单中匹配的 base；官方/第三方角色和全部服饰校验结果原样返回。未匹配的自有角色外观回到自己的 `_none`，不会接受另一个 base 的 ID。

这些是当前引擎缺口上的有限适配，不是 Klei 官方提供的“注册免费 Mod 皮肤”公共 API。若其他 Mod 改了同一个入口，需在真实启用组合中验证加载顺序和返回协议；不要拿“单 Mod 通过”代替兼容性结论。

## 作者可编辑素材

`source-art/palette.json` 和 `tools/build_icons.py` 是本例简单图标/肖像的绘制源，`source-art/generated/*.png` 可直接编辑。已附游戏可加载的 TEX/XML；使用示例不需要安装 Python。需要重建时：

```powershell
python tools/build_icons.py --texture-converter "<本机官方 Mod Tools 的 TextureConverter.exe>"
```

重建需要 Pillow 和官方工具。路径由作者显式传入，代码不含个人电脑路径。改生成 PNG 后若再次运行脚本，会由绘制源重新生成；应优先修改绘制源或自行替换编译步骤。世界动画没有随包提供；移植时声明、加载你有权使用的自有动画，不能把示范中游戏资源的引用当成你的原创动画资产。

## 验证边界

初始静态校验以游戏 765779 为基线。`tools/check_contracts.py` 在 Lua 5.1 执行本包，并从作者指定的 `scripts.zip` 内直接读取当前 `CreatePrefabSkin` 和 `ValidateSpawnPrefabRequest` 两个函数用于合同模拟；不把原版函数复制进交付物：

```powershell
python tools/check_contracts.py --scripts-zip "<当前游戏 scripts.zip>"
```

该脚本在 Lua 5.1 中检查自有皮肤与基础对象的对应关系、服饰校验、登记顺序，以及角色与幽灵、装备与卸下的回调。765779 的专服与非房主客机还实际走过选人、衣柜、制作、扫把、重进和复活。网页保留了原生界面的实拍和各项测试范围。[皮肤系统专题](https://github.com/Zechariah0121/dst-mod-engineering/blob/main/references/mod-skin-system.md)

本包代码与自行绘制的示例素材使用知识库的许可。游戏基础资源由本机安装提供。[随包许可](LICENSE)
