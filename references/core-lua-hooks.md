# Lua 环境、配置与 Hook

适用于加载失败、全局变量错误、组件或原版函数补丁。先确定**谁加载这段代码、在哪一端、哪个阶段运行**，再决定变量和 API 的写法。本文对照 2026-09-27 核验环境的原版脚本；引擎更新后按末尾入口复核，源码基线见 [environment-tools.md](environment-tools.md)。

## 加载环境决定可见变量

| 入口 | 实际机制 | 开发时的选择 |
|---|---|---|
| `modmain.lua` / `modworldgenmain.lua` | `CreateEnvironment` 创建模组环境，`InsertPostInitFunctions` 按阶段注入 API | 游戏阶段直接用 `AddAction`、`AddComponentAction`、`AddPrefabPostInit` 等注册函数 |
| `modimport("scripts/my_mod/setup.lua")` | 执行前用 `setfenv(chunk, env.env)` 设置同一模组环境 | 共享 `modname` 与注入函数，每次调用都执行，脚本返回值会被丢弃 |
| 通常的 `require("my_mod/config")` | 模块在游戏全局环境中执行，按模块名缓存 | 返回表或函数作为接口，用模组专属目录限定模块名 |
| `PrefabFiles` 指定的文件 | `LoadPrefabFile` 执行 prefab 文件并收集其返回的 prefab | 直接使用游戏全局，如 `Prefab`、`Asset` 和 `CreateEntity` |

同一文件放在 `scripts/` 下，也要按实际加载入口判断可见变量。763928 的默认 `modmain` 和 `modimport` 脚本可以直接用 `pairs`、`ipairs`、`type`、`tostring`、`print`、`math`、`table`、`string`、`require`。`pcall`、`rawget`、`select`、`error`、`assert` 等未直接导出，需要时逐个从 `GLOBAL` 取，例如 `local pcall = GLOBAL.pcall`。默认环境未提供裸 `_G`，`local GLOBAL = _G` 会把可用的 `GLOBAL` 遮成 nil。用 `local G = GLOBAL` 就能保留对游戏全局的引用。

通常的 `require` 和 `PrefabFiles` 文件可直接用游戏全局的 `pcall`、`assert` 等。入口里的 `GLOBAL`、`modname` 和模组注册函数不会随加载传入。需要入口里的依赖时，可让模块返回接口，再由入口通过参数或闭包传入所需值。

上表以 763928 默认加载路径为准，自定义加载器按其实现判断。原版入口见 `scripts/mods.lua:258–320, 552–571, 638–662`、`scripts/util.lua:788–796`、`scripts/main.lua:129–168` 和 `scripts/mainfunctions.lua:171–200`。

一个明确且无需环境代理的 modmain 片段：

```lua
local G = GLOBAL
local STRINGS = G.STRINGS
local TECH = G.TECH

AddPrefabPostInit("spear", function(inst)
    if not G.TheWorld.ismastersim then
        return
    end
    -- 此处才访问服务端组件。
end)
```

新代码需要哪些引擎对象就显式取哪些 `GLOBAL` 引用，无需另建 env 代理。既有项目若用 `__index` 回落到 `_G`，修改前检查它服务的消费者和原元表；不要为统一风格无关重写。代理不能创造不存在的 `SCIENCE` 常量。区分 `env.AddRecipe2`、`GLOBAL.TECH.SCIENCE_TWO` 与并不存在的裸 `SCIENCE`。

`modmain` 通常先于世界实例创建：顶层注册回调可以，顶层立即访问 `TheWorld.components` 不可以。需要世界对象时在世界初始化或运行时回调内取；不要顶层 `local world = G.TheWorld` 把当时的 nil 永久捕获。专服没有本地玩家 HUD，`ThePlayer` 也不能当服务器上的“当前施法者”。

### 能开服，为什么第一次使用物品才报错？

按玩家的正常操作重现一次，在报错的一端看日志，从调用栈里第一处指向自己 Mod 文件的行号开始查。遇到 `attempt to call global 'pcall' (a nil value)`，先查这个函数名从哪里取。遇到索引 nil，例如读 `TheWorld.components`，先检查当时世界是否已创建、对象或所需组件在这一端是否存在。

找到定义回调的文件，按上表查它的加载入口。763928 隔离专服里的同一次原版 `EQUIP` 执行了两个回调，`modimport` 文件定义的回调仍用模组环境，需要从 `GLOBAL` 取 `pcall`，`PrefabFiles` 文件定义的回调可直接用游戏全局的 `pcall`。修好后重复同一操作，确认没有再报错且动作结果确实生效。

## Lua 函数并非被统一禁用

默认模组环境只直接注入一部分 Lua 名称，所以裸 `pcall` 可能是 nil；原版全局中仍使用 `pcall`、`xpcall`、`loadstring`。不能从一次裸名报错推出整个游戏禁用了它们，更不能删除注释中的这些字样作为校验。

需要受保护调用时，检查真实环境中的函数引用及错误处理目的。保护调用不能修复错参、吞掉行为失败或代替输入校验；加载不可信字符串也不是处理配置的办法。`require` 不强制接返回值：模块可能返回接口，也可能有初始化副作用；先看该模块实现。`modrequire` 不是标准模组 API，只有项目自己定义时才可用。

## 判断写在真实边界

先确定缺失或失败是不是正常输入，再选择处理方式。判断的依据是消费者与可达路径，不是代码中出现了 `if`、`pcall` 或 `Install`。

| 当前条件 | 合适的处理 |
|---|---|
| 已核实的必需注册 API、内部构造后必有的组件、固定模块接口 | 在合法入口直接使用；缺失时保留可定位的错误。修正装配，不用 `if API then`、空函数或 `pcall` 静默跳过 |
| 明确可选的联动、配置关闭、当前阶段尚无 HUD/Replica | 在对应边界处理正常缺省，说明省略了哪项功能；不把未完成初始化报告为成功 |
| 客户端输入、外部目标、历史存档的合法缺字段 | 按实际合同检查类型、范围、权限或采用约定默认值。显式 false/0 不随意当成缺失；损坏数据不自动伪装成合法默认值 |
| 跨帧任务、能切态或替换对象的同步回调 | 在返回后重新确认接下来要用的对象或本次执行权；该判断不能由入口检查替代 |
| 同一对象确实可被重复绑定或清理 | 去重或清理状态归该对象与该资源；一次性注册不另造永久 installed 标记 |

外部数据先查协议或上游已经保证了哪些形状，只在尚无保证的入口补检查；不能对未知形状的输入直接解引用字段或调用方法。边界检查完成后，内部沿已建立的前提调用，不在每一层重复检查同一组字段。也不把删掉的条件逐个换成 `assert`、日志或另一个安全调用器。需要隔离可选功能故障时，保护调用应有明确的失败结果和处理者；捕错后不能声称此前副作用已撤销。实际端别判断、输入校验、对象替换与取消保护按原合同保留。

## 配置与最小元信息

`modinfo.lua` 顶层是赋值语句，**不是表构造器**，赋值行之间不加逗号。短引号字符串换行需 `\n`，长括号字符串 `[[...]]` 可以包含真实换行。下面是可解析的内容模组元信息片段；名字与数值只是示例：

```lua
name = "Example Content"
description = "Example content mod"
author = "Example"
version = "0.1.0"
api_version = 10
dst_compatible = true
client_only_mod = false
all_clients_require_mod = true

configuration_options = {
    {
        name = "enabled",
        label = "启用功能",
        options = {
            { description = "开启", data = true },
            { description = "关闭", data = false },
        },
        default = true,
    },
}
```

纯本地界面功能可用客户端模组；只在服务端改变已有逻辑且不要求新资源、客户端动作或协议的功能可能不需要所有客户端安装。新增网络实体、角色或双方动作一般需要全客户端内容。按实际依赖选标志，不从“用了 AddPrefabPostInit”直接推出安装策略。

环境版 `GetModConfigData(optionname, get_local_config)` 的第二参是**是否强制本地配置**，不是默认值。`false` 配置不能被 `or default` 覆盖：

```lua
local enabled = GetModConfigData("enabled")
if enabled == nil then
    enabled = true
end
```

modimport 内也可使用环境版函数。原版还存在要求显式 `modname` 的全局三参数实现；新代码优先在模组环境读取，再通过自己模块的接口传入。不要在普通模块里无参猜测当前模组名，也不要把同一配置在服务端、客机和前端各读出不同来源后混用。

## Class 只保留会影响实现的规则

- `Class(ctor)` / `Class(Base, ctor)` 返回类表；`Type(...)` 才生成实例。派生构造函数需要时显式调用 `Base._ctor(self, ...)`。
- 当前实现浅拷贝父类成员：之后替换父类方法，不保证已经创建的子类会跟着更新。修改类表还可能影响全部该类实例。
- 第三参是属性 setter 表。被代理字段保存在实例的内部 `_` 表中；普通赋值会调用 setter，包括构造期间以及相同值赋值。setter 内不要给同一字段递归赋值。
- 不是所有字段、所有 table 修改都会经过 `__newindex`。例如 `self.options.x = 1` 不等于重赋 `self.options`；`rawset` 会绕开代理，不用它绕过组件同步。
- 不复制教程的简化 `Class` 替换游戏实现；它省略了继承身份、热重载等机制。

```lua
local function OnValueChanged(self, value, oldvalue)
    if self.onchanged ~= nil then
        self.onchanged(self.inst, value, oldvalue)
    end
end

local Counter = Class(function(self, inst)
    self.inst = inst
    self.value = 0
end, nil, { value = OnValueChanged })

return Counter
```

## Hook 选入口与保留原行为

**不要用 PostInit 统计每次特效播放。** 在 768513，`mainfunctions.lua:404–417,429–437` 的构造路径会跑 PostInit 并在有世界时发 `entity_spawned`，但 `SpawnPrefab` 先尝试 `TrySpawnServerPooledFx`。`prefabs/fx.lua:231–254` 中登记过的通用 FX 命中复用时直接重设代理并重新播放，不会再经过那段构造。按次处理写在该技能实际触发特效的位置，伤害和扣费由权威动作决定。

先沿“触发事件 → 调用者 → 被调函数 → 结果”读一条完整链，再选择最窄的扩展点。优先组件提供的配置/回调、实体事件与官方 PostInit；只有扩展点不足时才替换方法或修改上值。

| 入口 | 回调拿到什么 | 常见边界 |
|---|---|---|
| `AddPrefabPostInit` / `AddPlayerPostInit` | 新创建的实体 | 两端都可能执行；不是“玩家已激活且 HUD 已就绪” |
| `AddComponentPostInit` | 构造完成的组件实例、实体 | 不等于改全局类；其它组件未必已挂载 |
| `AddClassPostConstruct` | 类构造完成后的 `self, ...` | 返回类表的模块适用；注意影响所有未来实例 |
| `AddBrainPostInit` | 已运行 `OnStart` 的 brain 实例 | 每次重启可再次执行；见角色与 AI 专题 |
| `AddStategraphPostInit` | StateGraph 定义表 | 它不是某个实体的 `inst.sg`；补丁影响共用此 SG 的实体 |

实例方法包装必须保留接收者、可变参数和返回值。是否传 `self` 取决于函数签名和调用方式，不取决于函数体里有没有写出 `self` 这个词：

```lua
AddComponentPostInit("trader", function(self)
    local old = self.AcceptGift
    self.AcceptGift = function(component, giver, item, count, ...)
        -- 在此添加已确认的局部条件；其它路径保持原返回值。
        return old(component, giver, item, count, ...)
    end
end)
```

需要后处理时要保留多返回值和 nil 空洞，不能随手 `{old(...)}` 后 `unpack`。仅为了打印或防错，不要无必要地包装高频全局函数。安装可重复的补丁应对实际被修改对象做幂等判断；卸载时仅在当前字段仍等于自己的包装函数时还原，避免抹掉后来模组的修改。

## 原版检索入口与验收

- `mods.lua:CreateEnvironment` / `InitializeModMain`，`modutil.lua:InsertPostInitFunctions`、`GetModConfigData`、`DoAddClassPostConstruct`：查环境、签名和装载阶段。
- `main.lua:loadfn`、`mainfunctions.lua:LoadPrefabFile`，`strict.lua`：查 loader 和未声明全局错误；不要只按目录判环境。
- `class.lua:Class`、`__index`、`__newindex`：查继承与属性代理。
- API 检查至少核对对象类型、主组件/replica、定义及调用者。Lua 中搜不到定义可能是引擎绑定、方法别名或动态注入，不能直接判“不存在”。
- 按本次 Hook 与配置改动选择验收项，覆盖相关的配置缺省、显式 false/0、只启用本模组、原方法返回值和其他分支。有重复入口时再验重复加载/初始化。语法通过不能证明 Hook 被调用。

相关工程案例：[前端入口拆分与模块消费者的具体反例](lulu-entry-ui-network.md)，按其中的项目条件与验证范围使用。

跨多个子系统设计职责、状态归属和恢复路径时，先看[复杂 Mod 架构指南](complex-mod-architecture.md)；局部修复按本专题处理，无需全局重构。
