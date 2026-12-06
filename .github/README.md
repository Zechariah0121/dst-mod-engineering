# 饥荒联机版 Mod 开发知识库

给《饥荒联机版》（Don't Starve Together）Mod 作者和协作 AI 使用。选你要改的部分，就能找到做法、原版参照和可运行示例。[安装 Skill 与 MCP](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/docs/install-and-use.md) · [下载知识库](https://github.com/Zechariah0121/dst-mod-engineering/releases/latest) · [English](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/README.en.md)

| 我要做什么 | 专题入口 |
| --- | --- |
| 换图标、画人物部件、修白边 | [贴图](#贴图) |
| 做新动作、换手持姿势、改挥动节奏 | [动画](#动画) |
| 发射火星、改颜色和寿命、选图集帧 | [粒子](#粒子) |
| 换材质、调界面颜色、处理半透明遮挡 | [Shader（着色器）](#shader) |
| 做按钮、状态条、背包界面或地图选点 | [界面与交互](#界面与交互) |
| 做玩法、改原版、处理联机和存档 | [代码](#代码) · [角色](#角色) · [技能](#技能) · [武器](#武器) |
| 给自己的角色、物品和装备做皮肤 | [代码 · 皮肤系统](#皮肤系统) |
| 加音效、调远近、让声音随动作收尾 | [音频](#音频) |

**第一次做 Mod？** [从玩家看到的现象找到代码](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/from-play-to-code.md)。手头还没有工程，可以从两个自写示例开始。[限时增伤装置](https://github.com/Zechariah0121/dst-mod-engineering/tree/v2026.12.05.8/examples/stage4-timed-effect)演示读档后续算剩余时间，[背包技能与能量条](https://github.com/Zechariah0121/dst-mod-engineering/tree/v2026.12.05.8/examples/stage4-skill-resource-hud)演示一次点击怎样扣费并更新界面。[网页版怎样提供 Mod 文件](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/web-chat.md)

已经遇到报错可以直接看[工具、排错与发布](#工具排错与发布)。[完整指南索引](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/SKILL.md)

## 贴图

- **物品图标与模组封面**　[从 PNG 到 TEX、XML，检查为什么游戏里找不到图](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/assets-animation.md#库存图集与-modicon)
- **角色身体与服装部件**　[按原版模板拆分可替换的角色部件](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/character-and-equipment-art.md#角色外观从参考到部件)
- **装备与手持外观**　[物品栏里是新图，拿在手里为什么还是旧图](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/character-and-equipment-art.md#手持装备按引用链排错)
- **图集制作与接入**　[核对纹理、图集和游戏实际读取的名字](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/assets-animation.md#先分清名称与资源职责) · [控制图集大小并编译](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/animation-recipes.md#图集预算与编译)
- **白边、缩放与偏位**　[检查透明边缘和视觉锚点](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/animation-recipes.md#透明缩放与视觉锚点) · [核对画布与游戏显示尺寸](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/assets-animation.md#图像尺寸透明与位置)

## 动画

- **改现有动作**　[原版威尔逊举镐：让镐子多停一拍，并核对敲中岩石的时刻](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/assets-animation.md#想让玩家举稳工具再落下先查两份时间轴)
- **做一套新动画**　[整理帧序列与逐帧时长](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/animation-recipes.md#先确定输入和时间轴) · [组织中间 ZIP 和坐标](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/animation-recipes.md#中间-zip-与坐标)
- **换装与手持挂点**　[换符号，跟着原动画移动装备](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/assets-animation.md#换符号与手持装备)
- **节奏、朝向与旋转中心**　[让一张静态图绕选定的中心旋转](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/animation-recipes.md#静态图制作旋转效果) · [检查动画文件里的朝向和原点](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/assets-animation.md#交付检查)
- **编译与预览**　[从可编辑部件走到游戏内预览](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/character-and-equipment-art.md#编译与预览)

## 粒子

- **发射位置、数量与频率**　[检查发射器与每次更新发几颗](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/audio-particles.md#粒子系统与网络边界)
- **颜色、形状与大小**　[看颜色与缩放怎样随生命期变化](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/audio-particles.md#粒子系统与网络边界)
- **贴图与逐颗选帧**　[原版打火机和糖果手杖：同一发射器怎样让两颗粒子显示不同图块](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/docs/shader-client-cases.md#普通与旋转粒子怎样选择图集帧)
- **移动、旋转与跟随**　[分清世界与局部坐标、旋转角与贴图偏移](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/audio-particles.md#粒子参数与清理)
- **寿命、停止与清理**　[停止发射并移除挂在父实体上的效果](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/audio-particles.md#粒子参数与清理)

原版糖果手杖可作发射器参照；当前公开包还缺一个可以直接启用、进游戏就看到火星的独立示例。

## Shader

- **给界面或物体挂材质**　[UI Image 选材质与提交参数](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/docs/shader-client-cases.md#image-的四个参数怎样影响画面) · [带材质的瀑布动画](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/docs/shader-client-cases.md#透明瀑布的后景遮挡怎样核实)
- **贴图采样与 UV**　[用双色图集观察普通粒子和旋转粒子的采样位置](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/docs/shader-client-cases.md#普通与旋转粒子怎样选择图集帧)
- **颜色与材质参数**　[763928 客机对照：相同的 UI 图，在原版与《云霄国度》的材质上怎样响应参数](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/docs/shader-client-cases.md#image-的四个参数怎样影响画面)
- **透明、遮挡与绘制顺序**　[《云霄国度》的透明瀑布为什么会挡住后景](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/docs/shader-client-cases.md#透明瀑布的后景遮挡怎样核实)

## 界面与交互

- **HUD 与状态条**　[把控件挂到现有 HUD](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/ui-screen-input.md#常驻内容复用现成-hud-节点) · [自写技能的余额怎样传到玩家界面](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/chain-skill-resource-hud.md#余额怎么到-hud)
- **窗口、按钮与列表**　[临时窗口用 Screen](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/ui-screen-input.md#临时窗口用现成-screen) · [队友列表换人时先停旧行的动画](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/ui-screen-input.md#队友列表换人时先停掉这一行旧的移动)
- **背包与物品格**　[《云霄国度》的拖网怎样在背包格显示剩余空间](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/trawlnet-inventory-hud.md)
- **地图选点与提示**　[玩家选点、取消并提示附近队友](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/ui-screen-input.md#地图选点取消与附近玩家的定向提示)
- **鼠标、键盘与取消**　[右键物品开窗，Esc 退出，点确认才提交](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/ui-screen-input.md#背包物品右键开窗按-esc-返回按确认才提交)

## 代码

[第一个 Mod](#第一个-mod) · [皮肤系统](#皮肤系统) · [联机与存档](#联机与存档) · [修改原版与兼容其他 Mod](#修改原版与兼容其他-mod)

| 做哪类玩法 | 点击要做的东西 |
| --- | --- |
| 人物与能力 | [角色](#角色) · [技能](#技能) · [技能树](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/task-map.md#角色形态技能树与boss阶段) · [属性与资源](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/spells-and-custom-stats.md#自定义数值从服务端到-hud) · [Buff 与状态效果](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/combat-buffs-containers.md#可刷新的-buff) |
| 物品与战斗 | [普通物品](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/items-food-plants.md#转移堆叠与装备替换) · [武器](#武器) · [护甲](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/combat-buffs-containers.md#护甲抵挡与反伤的结算阶段) · [工具](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/assets-animation.md#想让玩家举稳工具再落下先查两份时间轴) · [饰品](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/gear-fuel-repair.md#装备期间耗燃料exp-gear-001) · [弹药与投射物](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/projectiles-hits.md) |
| 建造与生产 | [建筑](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/placement-buildings.md) · [容器](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/combat-buffs-containers.md#容器) · [制作配方](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/items-food-plants.md#制作配方与蓝图) · [加工设备](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/processing-and-collection.md) |
| 食物与农作 | [食物](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/items-food-plants.md#锅料理配方数据与可食实体是两层) · [锅料理](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/cooker-dishes.md) · [植物](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/items-food-plants.md#植物生长与种植) · [农田作物](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/farming-crops.md) |
| 生物与世界 | [生物 AI](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/creature-ai-practical.md) · [生成与种群](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/nests-population.md) · [世界事件](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/world-events-spawning.md) · [地图生成](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/worldgen-spatial.md) · [地皮](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/worldgen-spatial.md#新地皮与运行时地形) |
| 海洋玩法 | [船与船上装置](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/boats-platforms.md) · [海钓](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/ocean-fishing.md) |

技能树入口现有界面注册、布局与图标资料。解锁后怎样接到具体效果，还要核对目标角色。饰品入口以原版黄色护符为例，介绍装备时启用、卸下时停止耗能。

### 角色

- [注册玩家角色与双端初始化](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/characters-brains-stategraphs.md#角色工厂与生命周期) · [编写台词与角色专属数值](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/characters-brains-stategraphs.md#台词与角色专属数值)
- [接入选人资源和人物外观](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/character-and-equipment-art.md#新角色-mod-的资源接入) · [处理状态图、延迟补偿与预测](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/player-prediction-stategraphs.md)

- [角色换形态时要交接什么](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/task-map.md#角色形态技能树与boss阶段) · [死亡和复活时重建角色徽章](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/ui-actions-controls.md#徽章初次同步死亡与复活) · [保存与恢复角色自身数据的顺序](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/lifecycle-save.md#保存签名与加载顺序)

### 皮肤系统

给自己 Mod 里的角色、物品和装备各做一款皮肤。角色从选人和衣柜换，物品从制作栏选外观，也可以用清洁扫把换回默认。示例涵盖地面、背包、手持和帽子佩戴的外观。[皮肤系统常用专题](https://github.com/Zechariah0121/dst-mod-engineering/blob/main/references/mod-skin-system.md) · [浏览模板源码](https://github.com/Zechariah0121/dst-mod-engineering/tree/main/examples/mod-skin-system) · [下载示例 Mod（ZIP）](https://github.com/Zechariah0121/dst-mod-engineering/raw/refs/heads/main/examples/mod-skin-system.zip)

### 技能

- [地面施法、执行帧与消费点（原版唤星者魔杖，也叫黄杖）](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/chain-active-skill.md) · [轮盘与范围瞄准](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/ui-actions-controls.md#轮盘与-castaoe)
- [背包右键技能与能量条（自写示例）](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/chain-skill-resource-hud.md) · [重启后续算限时增益（含自写示例）](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/chain-timed-effect.md)
- [选择技能更新频率和执行端](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/player-skill-update-budget.md)

- [被动技能监听事件，卸下时解除监听](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/event-replica-lifecycle.md#订阅归谁解绑就由谁持有身份) · [冷却组件](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/combat-buffs-containers.md#冷却组件) · [施法成功、被拒绝或中断](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/chain-active-skill.md#成功拒绝与取消)

### 武器

- [制作手持武器，接入攻击与耐久](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/items-food-plants.md#物品与武器的实施顺序) · [接入手持贴图与符号](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/character-and-equipment-art.md#手持装备按引用链排错)
- [发射弹体、抛物与落点命中](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/projectiles-hits.md) · [结算范围伤害和位面伤害](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/combat-buffs-containers.md#范围伤害和位面伤害)
- [设置磨损、补燃料与材料维修](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/gear-fuel-repair.md)

给长枪加一个右键冰锥技能时，武器本体从上面的手持武器开始；扣费、中断看[技能](#技能)，冰锥的飞行与命中看[普通远程武器的发射路径](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/projectiles-hits.md#一条可以照着接线的普通远程武器路径)。

### 第一个 Mod

[从玩家操作定位代码](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/from-play-to-code.md) · [写 Mod 元信息与配置](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/core-lua-hooks.md#配置与最小元信息) · [阅读可安装的自写背包技能示例](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/examples/stage4-skill-resource-hud/modmain.lua)

### 联机与存档

[《云霄国度》船载拖网半满，客机为什么还显示空网](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/trawlnet-fullness.md#开发时怎样定位断点) · [接入 netvar、Replica 与 RPC](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/networking-rpc.md) · [同步地表与洞穴进度](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/surface-and-cave-state.md) · [保存实体引用、加载后恢复状态](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/save-recovery-architecture.md)

### 修改原版与兼容其他 Mod

[按对象代号找候选 Mod，再核对当局配置](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/object-name-sources.md) · [选 Hook 并保留原行为](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/core-lua-hooks.md#hook-选入口与保留原行为) · [检测目标 Mod 是否启用](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/combat-buffs-containers.md#mod-兼容检测)

想比较同一功能在原版与 Mod 中的做法，可以分别查看[原版机制研究](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/docs/native-mechanisms.md) · [露露 Mod 案例](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/lulu-case-index.md) · [自写示例与验证范围](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/docs/phase16-effect-and-resource.md)

## 音频

- **制作与导入**　[从 FMOD 工程到游戏里的声音事件](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/audio-particles.md#音频资源与事件)
- **给动作绑定音效**　[在正确的动作时刻开始播放](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/lulu-clocks-sound.md) · [用声音事件路径播放](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/audio-particles.md#音频资源与事件)
- **循环、打断与收尾**　[角色 Mod《露露》：连续吃糖时最后一口声音被截断](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/lulu-clocks-sound.md#lulu-04-连续吃糖时最后一颗糖的咀嚼声提前消失)
- **距离与空间音效**　[设置 3D 声音，核对距离和听感](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/audio-particles.md#fdp-工程与-3d-设置)

## 工具、排错与发布

- **工具安装**　[做图标、编动画分别需要什么工具](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/tool-bootstrap.md#按任务选择最小工具)
- **报错与性能**　[从首次报错和复现步骤定位](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/testing-release.md#从症状到证据) · [排查重复查询与重复刷新](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/practical-optimization.md)
- **测试与发布**　[哪些行为要用专服或客机验证](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/testing-release.md#验证等级) · [确认游戏加载的副本及发布文件](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/references/testing-release.md#同步与发布)

## 版本与许可

公开包 `v2026.12.05.8` 的源码核验目标为游戏 **765779**。每篇案例单独标明所用版本、来源和实测范围。[765779 适配](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/docs/version-765779.md) · [能力与适用范围](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/docs/public-limits.md) · [许可证](https://github.com/Zechariah0121/dst-mod-engineering/blob/v2026.12.05.8/LICENSE)
