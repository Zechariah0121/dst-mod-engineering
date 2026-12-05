# 环境发现与来源定位

先发现当前项目实际使用的游戏、源码与工具，再配置绝对路径。本技能不绑定固定安装目录，也不随仓库分发游戏源码、编译器或第三方可执行程序。

缺少当前任务所需工具时，按 [工具安装](tool-bootstrap.md) 选择最小方案；Agent 的加载路径与能力见 [接入说明](agent-setup.md)。

远端执行环境需核对文件、解释器和工具所属主机；本机资料交接见 [网页指南](web-chat.md)。

| 用途 | 发现与核对方法 |
|---|---|
| 游戏根目录 `$dst` | 从 Steam 的本地文件浏览入口或已知安装位置确认；检查该目录的游戏文件和版本，不假设固定盘符 |
| 当前打包源码 | `$dst` 下的 `data/databundles/scripts.zip`；记录 SHA-256 后查阅 |
| 已解压源码（可选） | 项目指定的只读副本；先与安装包的相关条目比较字节或哈希，避免陈旧副本 |
| Python `$python` | 用当前 shell 的命令发现功能或项目环境配置定位，执行 `--version`；静态工具另需 `luaparser` |
| 官方 Don't Starve Mod Tools | 从 Steam Tools 的已安装项目定位，检查 `scml.exe`、Python 脚本及其实际帮助；不同工具包版本的内容可能不同 |
| DST Mod Tool `$DmtExe` | 从已安装应用或用户提供的位置定位，检查文件版本及 `script --help`；缺少时检查已有替代管线，否则进入安装引导 |
| ktech / krane | 从已安装 ktools 位置定位，分别检查 `--help`；不要把文件夹名当成工具版本 |
| Mod 源码与运行副本 `$mod` | 从当前项目配置或作者说明确定；分别记录路径和哈希，不能只看同名文件夹 |

环境路径保存在项目本地配置或会话变量中；用实际文件确认源码与运行副本，不能只凭同名目录。

## 查阅当前源码

以任务目标为准核对游戏版本与 ZIP。排查旧服时使用该服实际版本的归档。使用解压副本前，核对它与目标归档的相关条目是否一致。游戏更新或哈希改变后，重新比较相关文件与行号。以下 `info`、`grep`、`show` 只读归档，无需准备来源缓存。专题中的版本范围见 [能力与版本限制](../docs/public-limits.md)。

源码先用 `rg --files`/`rg -n` 定位。没找到按 prefab 命名的文件时，查合并返回多个 Prefab 的文件、工厂函数、调用链；如帽子集中在 `prefabs/hats.lua`。Lua 中没定义的引擎方法可能来自 C++，不能凭一次搜索判不存在。

无需解压时，在技能目录用 PowerShell 调用（先将 `$python`、`$dst` 赋为已发现并核对的绝对路径）：

```powershell
& $python scripts/dst_zip_tool.py --dst $dst info
& $python scripts/dst_zip_tool.py --dst $dst grep 'SetMaxHealth' --path components/health.lua
& $python scripts/dst_zip_tool.py --dst $dst show components/health.lua --start 1 --count 100
```

全局参数 `--dst`/`--zip` 放子命令前；`extract MEMBER --out EXACT_NEW_FILE` 只导出单文件且拒绝覆盖。

## 工具采用原则

读取已安装程序的 metadata/`--help`，在副本上运行所需操作，再检查输出产物。以程序自报版本为准，不用目录名推断版本。DMT 脚本接口见 [dst-mod-tool.md](dst-mod-tool.md)。

历史教程附带的可执行文件不作为默认工具；先做压缩包清单/文本源码审查。需要换工具时先比较现有工具能否完成同一产物，再按用户授权处理安装。

不同 shell 的 stdout、编码、引号与路径行为用实际调用确认。含复杂字符串的操作优先使用脚本文件，清理文件在同一 shell 中用明确路径执行。随附测试器的引擎存档路径要求 ASCII，以避开 Windows 中文路径兼容问题；报告目录可位于中文工作区。

## 随附测试器的特殊边界

- 默认引擎存档位于系统临时目录 `dst_mod_engineering/<运行ID>/DME/Cluster`；可传 `--storage-root ASCII_DIRECTORY`。命令同时传 `-persistent_storage_root`、`-conf_dir`、`-cluster`、`-shard`，不依赖当前账户的真实存档。
- LAN 测试端口按引擎日志允许的范围选择。工具先查空闲端口，但查完到启动仍可能竞争；端口冲突时换用空闲端口，不终止无关服务器。
- runner 只终止自己 `Popen` 创建的进程。每轮保留日志、manifest、唯一 staged Mod 与存档，便于排查；清理时先核对 manifest、绝对路径归属与进程状态，勿通配删除真实 `mods`/Klei 目录。
- 唯一测试目录会改变 `modname`。依赖 Workshop ID、硬编码文件夹名、跨 Mod 名称探测的场景必须单独验证配置映射与真实安装环境。

存档路径参数依据 Klei 开发者 [Dedicated Server Command Line Options Guide](https://kleiforums.com/forums/topic/64743-dedicated-server-command-line-options-guide/)。测试范围见 [测试与交付](testing-release.md)。

## 怎样查清一次玩家操作何时算成功

先用显示名找到原版对象的定义，在创建这个对象的函数里读它实际安装的组件、设置的回调。两个建筑都能「收获」，使用的组件可能不同。拿已查到的组件名和方法名去定位 `actions.lua` 的目标分支，再打开那个组件的实现。要判断走开会不会取消，再查对应状态图的执行和退出位置。

以 765779 原版为例，高脚鸟巢的 `PICK` 调用 `pickable:Pick` 后直接返回真。巢自己的 `onpickedfn` 运行时蛋的可采标志还没清除，巢后来发的 `picked` 才能同时取到这座巢、采集者和已更新的状态。同版本的蘑菇农场挂的是 `harvestable`；`HARVEST` 返回这座农场的 `Harvest(doer)` 结果。组件先检查能否采收，再把产量清零，回调一次，随后按数量生成产物并尝试交付，最后返回真。记录成功收过几次可以在此处按本次调用记一次。要记录实际进包多少，还要跟产物交付。积雪也会让这座农场减剩余收获次数并清空产量。

原版锚点为 `scripts/prefabs/tallbirdnest.lua:51–62,158–181`、`scripts/components/pickable.lua:535–581`、`scripts/prefabs/mushroom_farm.lua:115–143,365–368`、`scripts/actions.lua:1933–1943,2651–2656` 和 `scripts/components/harvestable.lua:176–215`。套到新对象时，让一次成功、一次取消或拒绝、一次与玩家无关的状态变化作对照，核对被操作的实体、操作者以及决定记账的那一步。
