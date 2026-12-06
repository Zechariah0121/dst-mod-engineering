local MakePlayerCharacter = require("prefabs/player_common")

local function Common(inst)
    inst.MiniMapEntity:SetIcon("kbskin_demo.tex")
    inst.ghostbuild = "ghost_wilson_build"
    -- 人物外观由选人/衣柜处理，禁止扫把把人物误作普通可换肤物品。
    inst.reskin_tool_cannot_target_this = true
end

local function Master(inst)
    inst.soundsname = "wilson"
    inst.components.health:SetMaxHealth(150)
    inst.components.hunger:SetMax(150)
    inst.components.sanity:SetMax(200)
    inst.components.skinner:SetSkinName("kbskin_demo_none")
end

-- 仅为无第三方动画文件的可加载演示：公共角色构造器用 wilson 作为初始基础美术。
-- 返回的新 prefab 独立命名，不注册/覆盖 wilson；可移植版本直接换成自己的名字与资产。
local prefab = MakePlayerCharacter("wilson", nil, nil, Common, Master,
    { "kbskin_demo_token", "kbskin_demo_blade", "kbskin_demo_hat", "reskin_tool" })
prefab.name = "kbskin_demo"
return prefab
