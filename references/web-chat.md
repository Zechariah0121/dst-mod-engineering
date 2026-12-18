# 网页聊天中的 DST 开发

网页 AI 的能力取决于当前会话的文件、编辑与执行权限。资料上传成功不代表内容已完整读取；云端执行也不等于用户电脑上的 DST 已验证。

## 提供技能

先从 [本版发行页](https://github.com/Zechariah0121/dst-mod-engineering/releases/tag/v2026.12.19.1) 下载完整包，按[安装与校验](../docs/install-and-use.md)确认版本和 ZIP 校验值。网页会话可以使用下表任一可用方式。

| 方式 | 操作 |
|---|---|
| 平台支持原生技能导入 | 上传完整 `dst-mod-engineering/` 技能包并启用，确认 `SKILL.md` 和所需参考可读 |
| 普通附件或项目资料 | 提供 `SKILL.md`、当前任务相关专题、Mod 文件和必要原版片段 |
| 离线阅读 | 解压同一 `dst-mod-engineering.zip`，从 `references/` 与 `knowledge/` 选择任务所需文件 |

不支持 ZIP 解压时，上传相关文本文件。附上任务、期望行为、复现步骤、实际版本、运行端别和文件原相对路径；完整文件与截取范围要分清。无需上传整个游戏或私人存档。

Claude 的技能入口与账户要求见 [使用说明](https://support.claude.com/en/articles/12512180-use-skills-in-claude)，ZIP 顶层应为直接包含 `SKILL.md` 的 `dst-mod-engineering/`，见 [打包说明](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills)。ChatGPT 可使用普通附件或 [Projects](https://help.openai.com/en/articles/10169521-projects-in-chatgpt)；原生导入仅在账户提供相应入口时使用，见 [Skills 说明](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)。文件限制以 [上传说明](https://help.openai.com/en/articles/8555545-file-uploads-faq) 和当前界面为准。普通附件不是技能安装包，技能包也不是插件包。

普通知识阅读无需上传游戏源码。会话具备命令执行权限时，把完整包解压到该执行环境中，运行：

```text
python -B -X utf8 run_kb.py status
python -B -X utf8 run_kb.py find "装备 夜视 耗燃料"
python -B -X utf8 run_kb.py review EXP-CHAIN-GEAR-001 --pointer /claims/0
```

仅有文件权限时，按 `current/CATALOG.json` 的 file/pointer 找登记正文，按 Skill 专题表和工程案例索引打开指南。已经有可访问的 MCP 时，在首次接入或切换发行包后核对其包身份；默认 `auto` 提供公共发现和正文读取。随包 MCP 由本地 Python stdio 进程提供，普通网页 MCP 接入需要平台支持实际运行或连接兼容服务。核对该版本源码时使用合法目标片段或源码归档。分别说明 partial 证据快照、旧缓存与实际游戏验证，见[知识读取](../docs/knowledge-integration.md)与[证据快照](../docs/evidence-snapshots.md)。

## 按问题提供最少材料

| 问题 | 相关专题 | 首批项目材料 |
|---|---|---|
| 加载失败、崩溃 | [Lua 与 Hook](core-lua-hooks.md)、[实体与组件](entities-components.md) | 第一处错误与完整堆栈，相关入口、Prefab、组件与配置 |
| 主客机不一致、HUD | [网络与 RPC](networking-rpc.md)、[界面与动作](ui-actions-controls.md)、[多人联机开发清单](multiplayer-checklist.md) | 两端代码、观察者身份、复现位置与日志 |
| Buff、死亡、读档 | [生命周期](lifecycle-save.md)、[战斗与 Buff](combat-buffs-containers.md) | 应用、移除、保存代码及复现顺序 |
| 贴图、动画、编译 | [图像与动画](assets-animation.md)、[工具安装](tool-bootstrap.md) | Lua 引用、文件清单、XML/SCML、必要样本及工具日志 |
| 制作、料理、植物 | [物品与料理](items-food-plants.md) | 配方、Prefab、组件、注册代码与配置 |
| 世界生成 | [世界生成](worldgen-spatial.md) | worldgen 入口、room/task/layout、种子与生成日志 |

核对原版时，先定位所需文件、函数与调用方，再从合法安装提供必要片段和版本依据。缺少初始化、端别或调用上下文时补齐；无法补齐时保留候选原因和成立条件。

同名附件可把路径编码为 `scripts__components__my_component.lua` 并说明映射。文本副本需注明原扩展名，执行前恢复正确路径。TEX、动画与压缩包仍需相应解析工具，改成 `.txt` 不会使二进制可读。

例如，玩家反映「房主看得到资源条，远端客机看不到」。可以先提供以下内容：

- 本次 Mod 实际版本、游戏或服务器版本、房主与客机的复现顺序。
- `modmain.lua` 中 Widget 挂载、Replica/netvar/RPC 注册的相关代码，以及 Widget 及资源组件文件。
- 远端客机首次加入、获得资源或重新创建 HUD 时的对应日志。

让 AI 先读取[技能资源与 HUD](chain-skill-resource-hud.md)，查资源由谁决定、初值怎样同步、更新事件什么时候消费、Widget 怎样创建和销毁。给出每条判断的出处、需要修改的项目文件，以及无法在云端确定的客机验收项。发现具体缺口后再补交对应原版片段或依赖文件。

## 执行与本机交接

具备 Python 和完整输入的云端可做 [静态检查](testing-release.md)；依赖、编辑、联网下载与执行权限分别确认。仅有片段时记录检查范围。随附专服测试器需要 Windows DST 环境，不能访问用户电脑盘符的云端沙盒无法替用户运行。

缺少工具时按 [工具安装](tool-bootstrap.md) 提供作者来源、平台、最小依赖和样本验证方法。有本机执行连接且已获授权时继续；否则交付具体命令和输入，由本机执行者完成。

交付应包含：

- 修改文件相对于 Mod 根目录的路径，以及完整文件或补丁；注明所依据的版本，实际取得哈希时再记录哈希。
- 改动原因、已执行检查及证据、待本机验证项；静态、模拟、专服与真实客户端结果分别说明。
- 在目标副本应用前的差异核对和冲突处理；云端产物不会自动同步到运行副本或 Workshop。

本机回传实际加载副本、配置、复现步骤、完整堆栈、日志或截图，以及未测项；可用 [验证结果清单](../templates/local-validation.md) 记录。日志中的令牌、密码和无关私人内容用占位符替换。证据等级见 [测试与交付](testing-release.md)。
