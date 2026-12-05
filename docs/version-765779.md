# 765779 热修来源适配

当前核验目标是 Steam `public` 的 **765779 / Steam build 27075228**。Windows 游戏应用 322330 的本机安装清单对应 depot `322331 / 4466411371164781402`。安装内的 `version.txt` 为 765779，`scripts.zip` SHA-256 为 `c29a5b6965c713665eaee2fd24cc18a1c499ae5569a3d93fe4b71dec062f07ba`，含 4,112 个文件，其中 4,098 个为 Lua。科雷公告列出本地化更新及缺失音频修复。 [765779 官方公告](https://kleiforums.com/game-updates/dst/765779-r2854/)

## 逐文件差异及开发影响

| 版本区间 | 脚本归档成员对照 | 开发时先核对 |
| --- | --- | --- |
| 763928 → 765779 | 4,063 项相同，46 项改动，3 项新增。34 份 Lua 修改与 3 份 Lua 新增集中于活动默认值、皮肤、FX、调试名单与唱片台词。 | 自定义活动配置、皮肤时装配的部件和引用的动画或音频资产。 |
| 765609 → 765779 | 4,103 项相同，9 份翻译文件改动。逐项核对了全部 4,098 份 Lua 摘要。 | Lua 结论仍按原文件和 Scope 使用。实际本地化显示、音频和原生客户端表现各自取证。 |

765609 是前一版实际观测的 Steam 输入 `27049894`。旧安装取证的归档 SHA-256 为 `ae91c3509ddc4a296d932bf5a2bbc2218f8ec7afb1a7f538a10cbfea47be9673`。本轮通过冻结 763928 归档及当时采集的 765609 成员摘要核对中间版本，实际来源准备使用 765779 归档。

- **世界活动。** 默认 `WORLD_SPECIAL_EVENT` 在 765609 已从 `HALLOWED_NIGHTS` 改为 `NONE`，765779 沿用该值。重做节庆玩法先核对世界配置和实际启用查询。765779 的 `scripts/constants.lua:858` 可定位该默认值。
- **营火换皮。** `scripts/prefabskin.lua:2414–2447` 将偏移写到 `burnable.fxdata[1]` 后调用 `FixFX()`，清皮时重置偏移。复用处应追到已有火焰的跟随符号、灭火重燃及清皮。
- **留声机。** `scripts/prefabs/phonograph.lua:3,149–151` 仍使用 `phonograph` prefab 与动画 bank，资产和默认 build 改用 `decor_phonograph`。新增冬季唱片皮肤 `record_advent` 在 `scripts/prefabs/skinprefabs.lua:10242–10249` 登记。实际声响以目标版本的游戏音频取证为准。
- **装备与皮肤 FX。** 查看 `scripts/prefabs/brush.lua:8–25` 的装备皮肤事件和皮肤符号分支，`scripts/prefabskin.lua:1080–1084,2039–2054` 的鞍表现与清皮处理。制图桌、冰箱和火把的新 FX 可从 `scripts/prefabs/cartography_prototyper.lua`、`scripts/prefabs/icebox_advent_fx.lua` 和 `scripts/prefabs/torchfire_advent.lua` 核对。复用相关资产时检查生成、烧毁、关闭或卸下的实际回调。
- **原输入链。** 原版鼠标活动格、动作选择器、玩家控制器、装备栏 UI、角色预测、容器搬运、鱼人 AI 和骑乘主体行为的相应 Lua 在 763928 与 765779 归档中逐文件一致。WX-78 收起芯片面板和 Wagstaff 管理器也一致。已有游戏测试按原运行版本和场景使用。 [763928 热修和原有对照](version-763928.md) · [输入与动作](../references/ui-actions-controls.md)

## 来源准备与逐引用状态

`prepare_sources.py` 对 765779 的实际归档完成严格来源准备，返回 `LOCAL_RUNTIME_PREPARED`，独立证据快照为 `PARTIAL`。2,485 个来源槽中恢复 2,403 个，必需槽全齐，剩余 82 个为可选身份缓存。服务环境仍为 `source_epoch=759671`，各研究记录保留自己的历史版本、Scope、证据轴及准入。 [源码维护](source-compatibility.md) · [独立证据快照](evidence-snapshots.md)

- 前三族共 187 条记录、1,390 个原子、2,319 个不同引用。比较 763928 和 765779 时，三个 `constants.lua` 引用记录到新整文件摘要，原引用仍是 `unknown`，两版原子状态一致。公开知识目录和准备后的知识目录分别重跑。
- 登记机制族的 40 份文档含 123 条记录，共评估 1,603 个引用。765779 得到 1,541 项字节一致、6 项需要重定位、2 项需要复查、54 项未知。与 763928 相比有七项引用的观测字段变化，涉及 `constants.lua` 和两份皮肤文件。
- 准备回执给上述七段的窗口结果均为 `RANGE_ONLY`。`WG-S060` 与 `WG-S062` 在 `constants.lua` 的 789–838、685–695 行保持原范围。 `RVFX-S05` 至 `S09` 在 `prefabs/skinprefabs.lua` 的 2966–2978、9062–9073 行和 `prefabskin.lua` 的 3215–3261、3360–3384、4146–4148 行找到匹配。位置用于打开当前引用，登记中的历史定位和语义审批照原记录使用。

查询受影响的皮肤、世界活动时，先在任务实际安装的 ZIP 中核对定义、调用方与当前行段。历史配套的 763928 运行证据可继续按原端别、场景和版本引用。对于 765779，脚本身份与逐引用复核、独立专服和图形输入、真正听到的音频各用对应的证据。

## 本地化更新的九种语言

765609 到 765779，`scripts/languages/` 改了法语、德语、意大利语、日语、韩语、波兰语、巴西葡萄牙语、俄语、西班牙语九个 `.po` 文件。简体中文 `chinese_s.po`、繁体中文 `chinese_t.po`、墨西哥西班牙语 `spanish_mex.po` 与 `.pot` 模板的归档成员摘要相同。核对 Mod 更新时可定位到对应语言文件和具体字符串键，实际界面显示另查目标语言客机，历史译文措辞需要旧文件正文。

## 新世界的万圣夜默认值

765779 隔离专服从空存档新建地表世界。默认配置下万圣夜查询为 `false`，万圣树的容器、理智光环、眼焰关闭，原版新南瓜灯保鲜 4,800 模拟秒。显式配置 `hallowed_nights="enabled"` 后，`WORLD_SPECIAL_EVENT` 仍为 `none`，但万圣夜查询为 `true`，三个万圣树效果开启，新南瓜灯保鲜 19,200 模拟秒。需要随世界配置启停的 Mod 应核对 `IsSpecialEventActive` 的实际返回值，使用默认与显式开启两个新世界比较生成时的行为。旧存档按实际存档和服务器设置复验。

## 月亮真菌地的脚步声修复

原版 `FUNGUSMOON` 的走路和跑步都用 `grotto/movement/grotto_footstep`（`scripts/tiledefs.lua:794–804`）。普通地面分支按 `smallcreature` 或 `largecreature` 补上 `_small`、`_large`，再把完整事件路径交给 `SoundEmitter:PlaySound`（`scripts/worldtiledefs.lua:164–196`）。骑乘时可以取坐骑作为体型判断对象（同文件 105–112 行）。

这一 Lua 调用在两版相同。旧 `grotto.fev` 的两个带后缀事件在同一套 FMOD Ex 4.44.64 中都查不到，新 `grotto.fev` 能查到并启动，离线混出非零双声道 48 kHz PCM。无后缀的事件两版均可用，`grotto_amb.fsb` 和 `grotto_sfx.fsb` 的字节也一致。原版客户端的实际走跑触发、空间衰减与听感仍需按场景验收。 [脚步无声的排查顺序](../references/audio-particles.md#地皮脚步没声音)

同一离线对照也在新版 `meta3.fev` 查到 `meta3/ice/path_grow_LP`，并确认活动通道读到 `wind_ice_shimmer_LP_DST` 采样。旧工程查不到这条事件。当前 Lua 中未找到其完整路径或事件名，实际触发仍待按游戏行为定位。
