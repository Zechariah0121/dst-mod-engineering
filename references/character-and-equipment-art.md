# 角色外观与装备手持资源

用于角色换皮、全新角色部件、穿戴装备、手持装备和施法书外观。资源层级、图集、编译工具和通用验收先见 [图像与动画](assets-animation.md)；角色注册与生命周期见 [角色机制](characters-brains-stategraphs.md)。仅更换已有角色的造型通常复用其动作；自定义骨架、特殊形态或新增动作仍需要对应动画，不能概括为“所有角色永远只做 build”。

## 角色外观：从参考到部件

1. 先区分改色、局部重绘、全新造型与改变动作。记录原角色的 bank/build、符号帧、朝向、画布和 pivot，保留可回退的原工程。不要把某个模板的符号数、帧数或画布尺寸当成全角色标准。
2. 选择当前角色兼容的模板或原有工程。仅改色/换图时保留既有帧编号与锚点可降低风险；改变轮廓或画布时可以调整 pivot 和位置，但必须同步坐标映射并检查完整动作。不能用“画布永远不准改”限制所有新角色。
3. 三视图是拆件参考，不能直接当成可播放 build。按实际符号拆头、脸、头发、身体、手脚等，核对同一方向的遮挡关系、连接处和动作所需帧。表达式/头部位置取本角色测量值，不继承历史人物的像素偏移。
4. 调色和重绘从未加工源文件生成，避免重复映射、反复重采样。已有透明图保留 alpha；白底素材有白色衣物/高光时，不能全局删白。检查边缘、半透明发丝与深浅背景下的颜色。
5. 工具由当前可用能力决定，不固定某个本地生成模型、端口、工作流节点或去背阈值。若使用图像生成工具，仍需逐部件检查轮廓、朝向、设计一致性及原图授权。

[Extended Sample Character 作者仓库](https://github.com/DragonWolfLeo/extendedsamplecharacter-dontstarvetogether)可作为模板来源和工程说明。其默认 SCML 使用方式不等于所有管线的格式限制；先核对所取版本、许可与当前游戏，再选择复用范围。本技能不捆绑模板素材或私人角色工程。

## 编译与预览

- 在独立输出目录编译受影响工程，记录输入与产物清单。仅改 ZIP 文件名不会改内部 build；重命名需沿资源声明、编译源、内部名称与调用方核对。缓存提示异常时先核对依赖和实际输出，不删除整个 `anim/` 强迫重编。
- 解析实际 build 的符号、帧号、图集引用；需要动作时解析 anim 的 bank/动作/朝向。`krane` 导出与 DST Mod Tool 预览有助于交叉检查，但一个工具能打开不等于全部游戏行为通过。
- 角色预览应组合真实动作和本角色 build。`BUILD_PLAYER` 等零件陈列动作只适合检查部件存在性，不能替代站立、跑动、受击与装备姿态。
- 软件预览必须使用本工程的 pivot、矩阵、图层和朝向规则。不要把一份 krane/SCML 转换器的“反序绘制”或 Y 翻转公式无条件套到另一格式。用非对称小样本确认上下左右、旋转方向、锚点及遮挡后再批量渲染。
- 模板 build 缺少某些原版符号时，检查目标动画是否真的引用、是否应该隐藏或复用；软件渲染器简单跳过缺符号只能作为诊断，不能作为游戏资源验收。

## 新角色 Mod 的资源接入

按实际工程建立映射表：角色 prefab → 注册名称/字符串键 → 皮肤定义/build → 选人、头像、小地图与幽灵资源 → XML Element 名及 TEX 路径。只改文本和目录不能改变二进制内部名称；只改 PNG 也不会自动更新 TEX/ZIP。

`MakePlayerCharacter` 默认设置 `wilson` bank，并为调试生成设置默认 build，随后还有 skinner 路径。测试普通出生、调试生成、换肤和幽灵/复活时都需检查最终 build，不能只在初始化末尾强行 `SetBuild` 掩盖映射问题。

角色专属组件先查工厂和相近角色是否添加。当前 `wes.lua` 在使用 `efficientuser` 前判空添加；`wickerbottom.lua` 自己添加 `reader`。组件不存在时不能直接调方法，也不能为所有角色无条件加同一组件。

名称缺失先对照真实 prefab、`STRINGS.NAMES` 和对应消费者；台词的状态表/角色键另按 [角色机制](characters-brains-stategraphs.md)核查，不把所有字符串表都写成同一种结构。Lua 字符串可使用合法长字符串或转义换行，不需要一律禁止多行描述。

新角色测试应实际生成角色并检查关键组件和出生路径，单纯启动世界不覆盖 `master_postinit`。使用 [当前测试器](testing-release.md)的 `TEST.After` / `TEST.Done` 完成协议；旧共享测试目录、打印标记、强杀占端口进程与私人存档路径不作为默认流程。

## 手持装备：按引用链排错

先分别列出 ZIP 路径、内部 build、源 symbol 和角色的目标 symbol。装备不显示时按以下顺序检查，而不是把所有名字统一后反复改动画名：

1. 资源已加载，build 名与实际产物一致。
2. `OverrideSymbol(目标, build, 源符号)` 的源符号存在，并有该动作所需的帧/朝向；原版 `sword_lunarplant.lua` 的 build 和源符号名称就不同。
3. 装备回调确实执行，目标符号和 `ARM_carry` / `ARM_normal` 等显隐与同类原版一致；皮肤分支可能使用 `OverrideItemSkinSymbol`。
4. 检查源图、pivot、矩阵、缩放、透明区域以及后续皮肤/变身/另一装备的覆盖。手持并不存在统一“必须填满 200 像素画布”的规则。
5. 卸下或换装备时沿原版恢复路径处理本 Mod 拥有的外观。不能延迟无条件清空 `swap_object`，从而擦掉后来装备的覆盖。

纯换符号可使用 build-only。当前原版 `swap_spear.zip` 无 `anim.bin`；角色不会为了显示手持物去播放该包的 `BUILD_90s_90s`。旧 SCML 模板的编译入口动画可以保留，但不要把它当成引擎显示条件。

符号核验要读取 BILD 对应版本的符号记录及名称表；散扫明文或在整个二进制中搜索某个四字节哈希都可能误判。当前官方 `buildanimation.py` 的符号哈希逐字符转小写，再按 32 位 SDBM 累积；仅匹配字节串不证明它位于符号表、拥有所需帧或没有碰撞。

## 背包还在独立槽里，脱甲后外观消失

先查实际装备，再追最后一次符号写入。服务端用角色的 `inventory:GetEquippedItem(实际槽)`，物品的 `equippable.equipslot` 给出槽名。需要在穿脱后读取时，角色的 `equip` / `unequip` 事件已完成该次槽更新。拥有者客机用 `player.replica.inventory:GetEquippedItem(实际槽)` 核对物品，再看角色身上的画面。记录背包身份、容器还能否打开、放入的物品是否仍在。专服能确认装备和符号调用，真实客机才能确认画面。

DST 763928 原版的普通背包、木甲和蜗壳甲都占 BODY，装备后一件会把前一件换下。扩展关闭独立背包栏后，这三件物品也仍走 BODY 互斥。普通背包与木甲写 `swap_body`，蜗壳甲写 `swap_body_tall`，脱甲时清各自的目标。启用 Workshop `3173431824` 2.4.0 的独立背包栏（`SLOTS_BACK`）时，普通背包在 `extra_slots_back`，两件护甲仍在 BODY。背包外观开启时，扩展把原回调写身体符号的目标改到 `swap_body_tall`。木甲操作另一个符号，蜗壳甲则会覆盖并在卸下时清掉背包所用的那个符号。这次卸蜗壳后，扩展只清了 `swap_body`。763928 专服见到原包仍在背包槽，容器仍开，包内物品仍在，而 `swap_body_tall` 一直空着。修复在清理后按当前槽里的背包恢复外观，原穿脱继续管理容器与护甲。开启独立槽和背包外观的未修订 2.4.0 中，非房主客机观察到威尔逊卸木甲后背包仍可见，卸蜗壳甲后背包消失，重穿原包后才恢复。局部修订后，非房主客机观察到卸蜗壳甲时背包直接恢复，关闭背包外观时仍按配置隐藏。

`SLOTS_BACK` 决定有没有独立槽，`VISUAL_BACK` 决定这个版本是否应用背包栏的身体外观。关外观时仍可穿戴和使用背包。诊断时记下实际配置，用木甲和蜗壳甲分开重现，再比较原版、开槽开外观、开槽关外观。查看相关装备的真实 prefab 与实际符号目标，皮肤也可能使用不同的符号接口。

显示规则由扩展维护者处理时，可在真实穿包时记录重定向后的视觉调用，脱蜗壳时核对当前仍穿着的普通背包，只重放这件包的视觉操作并保留皮肤参数。保留原回调的容器、护甲和事件处理。这个局部修订在 763928 专服上通过两组检查。开启背包外观时恢复相同背包的符号，关闭时仍使用容器且保持隐藏。只维护自家装备时，把适配留在自己的外观入口，优先使用角色动作已有且本方能控制的符号，或与扩展维护者约定接入。历史项目做法见 [LULU-08](lulu-entry-ui-network.md)。

源码定位（763928）见 `components/inventory.lua` 的 `Equip`、`Unequip` 和 `prefabs/backpack.lua`、`prefabs/armor_wood.lua`、`prefabs/armor_snurtleshell.lua` 的穿脱回调。扩展 2.4.0 见 `scripts/assign.lua` 的分槽、`scripts/backslot.lua` 的 `ApplyBackCallbacks`、`scripts/bodylayers.lua` 的 `RefreshBodyVisual`。

## 书籍、灯光与验收

使用原版 `book` 状态时，查 `SGwilson` 的 `book2` 和物品定义。当前路径支持 `book.swap_build` 与 `book.swap_prefix`（默认 `book`），用 `<prefix>_open` / `<prefix>_closed` 源符号覆盖角色的 `book_open` / `book_closed`。书本 FX、骑乘与皮肤是另行处理的分支，不要用挂在人物原点的整张大书图替代这些机制。法术与地图动作见 [法术与数值](spells-and-custom-stats.md)。

灯光是引擎 `Light` 接口，原版使用 `inst.entity:AddLight()` 及 `inst.Light`；不能从“找不到 RemoveLight”推导应新增一个名为 `light` 的 Lua 组件。需要关闭/回收时沿同类原版的 `Light:Enable` 或独立灯光实体生命周期；发光贴图、Bloom 与照亮环境是不同效果。

交付时核对源工程可追踪、内部名称和图集引用，并按资源实际消费者选择目标动作与朝向、装备/卸下/换装、皮肤与形态变化、幽灵/复活及主机和远端观察检查。静态检查、软件预览、专服加载和真实客户端视觉分别报告，不以字符数、文件大小或软件截图替代实际客户端结果。

核验基线：2026-09-27 安装源码的 `prefabs/player_common.lua:MakePlayerCharacter`、`prefabs/wes.lua`、`prefabs/wickerbottom.lua`、`prefabs/spear.lua`、`prefabs/sword_lunarplant.lua`、`stategraphs/SGwilson.lua:book2`，实际 `data/anim/swap_spear.zip`，以及安装版 `mod_tools/tools/scripts/buildanimation.py:strhash/ExportBuild`。源码指纹见 [环境与来源](environment-tools.md)。
