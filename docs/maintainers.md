# 维护与构建

公开版 `v2026.12.19.1` 提供 310 条登记知识、80 篇可检索指南和 438 项机制 API 合同。对应游戏源码为 768513，安装包及校验文件随发行页提供。[用户入口](../README.md) · [公共读取](knowledge-integration.md) · [768513 适配记录](version-768513.md)

维护正文时，直接编辑 `current/` 中相应族的记录和 `sources`，保留稳定 ID、历史指针和适用条件。更新 Lua 范围时，用原始成员字节核对文件摘要，再以含首尾行的 UTF-8 文本按 LF 连接且不补尾换行，核对区段摘要。先执行 `python -B scripts/build_release.py --refresh` 重建当前目录和根清单，再运行下列检查。只改 `knowledge/` 的历史输入不会改变当前正文。

需要将专题子页作为可搜指南时，在 `SKILL.md` 指向该参考索引的链接行写入 `<!-- kb-guide-index -->`。公开读取器仅展开索引直接链接的同目录 Markdown，并在发行包内核对入口、索引和子页的清单记录。该规则由 `v2026.11.24.4` 引入。维护者应同时用实际项目问法和 `get_entry` 核对默认首段是否给出工程判断与证据边界。新包构建后可由 `run_kb.py status`、MCP 握手和当前连接的 `search_catalog` 回执核对 `package_version` 与 `manifest_sha256`。后者是发行清单文件的 SHA-256。

```text
python -B -m unittest discover -s tests -v
python -B -m unittest discover -s dst-kb-service/tests -v
python -B -m unittest discover -s knowledge/tests -v
python -B scripts/build_release.py
python -B scripts/build_release.py --check
python -B tests/check_release_install.py
```

生成器核对 `knowledge/PACKAGE-MANIFEST.json` 的每个文件、FAMILY-REGISTRY 生成的目录计数（当前 64 + 13 + 110 + 123 = 310 个唯一记录）及单一证据环境，再从明确允许的文件构建 `dist/release/`。ZIP 内 `RELEASE-MANIFEST.json` 提供版本、记录计数和逐文件哈希。固定路径顺序、时间和 ZIP 元数据，并使用 DEFLATE 压缩。相同 Python 与压缩库下，同一源文件得到相同字节。跨压缩库比较时以包内逐文件哈希为准。`build_web_bundle.py` 是同一命令的兼容入口。

公开发行的冻结版 ZIP 保留当时的发行清单和来源记录。本地新版构建根据本轮发行源码生成包内清单，核对包内版本与逐文件哈希。

构建排除缓存、游戏源码、本地客户端配置、测试夹具、旧知识副本和构建产物。`dist/` 只放发行 ZIP 与校验文件，不复制源码树。不要把含本地恢复 Lua 的 `cache/` 提交或上传。已有生成物被修改或目录中有未知文件时，构建器拒绝覆盖；应先检查差异，或选择新的输出目录。

修改知识或证据必须保留事实、Scope、角色、类型、版本、更正与来源边界，重新绑定公开证据的真实哈希。来源槽必须由用户合法来源恢复；不能绕过原校验器或 Coding HOLD。更新来源另做版本差异维护，不能把历史证据改名为当前来源。

新研究的登记需绑定确切候选与独立审阅哈希，并核对来源引用与已有记录身份。构建后核对指南链接、实际登记 ID，以及 `MOD_EXAMPLES` 列出的自写 Lua 与实测示例的字节。示例数值用于演示。研究正文保持静态证据身份，游戏结果按测试的功能与环境分别记录。[阶段 16 示例](phase16-effect-and-resource.md)

默认 auto 与 full 统一提供 11 工具公共发现和正文读取，无源码也可审阅；full 启动仍要求完整来源，显式 catalog 保留旧两工具。Coding、epoch 与证据操作保留原守卫。维护时兼顾原调用形状、Native AI Coding十字段/五条限制、Core与机制HOLD、四族完整对象、API消歧、总字节预算、失效cursor、来源缺口与更正，具体协议见[检索策略](../references/kb-retrieval.md#四族完整对象审阅)。

检索性能定位可使用仓库中的 `scripts/profile_retrieval.py`（维护脚本，不随运行包分发）。`--runtime-root` 选择来源准备返回的 `runtime_build` 目录，而非未恢复来源的公开包根；`--code-root` 选择待测实现，`--output` 保存隔离索引、计时及响应。先通过 `--help` 查看请求文件格式与选项，同一输入分别测基线和候选；全量追踪有额外开销，用户可见耗时另用 `--no-profile` 比较。优化需要同时核对返回内容、预算、权限与失效行为，不能用仅看文件时间戳的缓存代替内容完整性检查。

768513 来源准备回执为 `LOCAL_RUNTIME_PREPARED`，独立证据快照为 `PARTIAL`。服务环境保留 `source_epoch=759671`。来源身份和逐引用状态见[源码维护](source-compatibility.md)，玩家端与专服运行证据按场景见[玩家端验收](player-latency-acceptance.md)。

知识正文有技术更正时，先用[作者维护入口](author-maintenance.md)列出受影响的声明和引用。对已有来源足以支撑的窄范围更正，可提交绑定具体记录和依赖的审阅决定，生成供读取、复核和构建的候选包。

目录/完整模式、错误处理与会话切换见[安装说明](install-and-use.md)。恢复缓存的隔离材料和准备锁均为本地维护状态，打包时排除 cache/。

发布前核对数据、协议、链接与逐文件清单，并按[验证记录](validation.md)报告游戏覆盖范围。
