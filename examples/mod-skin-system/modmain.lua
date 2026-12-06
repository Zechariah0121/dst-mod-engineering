local G = GLOBAL
local D = G.require("kbskin/data")
PrefabFiles = { "kbskin_demo", "kbskin_demo_items", "kbskin_demo_skins" }
Assets = {
    G.Asset("ATLAS", D.atlas),
    G.Asset("IMAGE", "images/inventoryimages/kbskin_demo.tex"),
}
for _, name in ipairs(D.animations) do Assets[#Assets + 1] = G.Asset("ANIM", "anim/" .. name .. ".zip") end
for _, path in ipairs({
    "bigportraits/kbskin_demo", "bigportraits/kbskin_demo_none", "bigportraits/kbskin_demo_mint",
    "images/names_kbskin_demo", "images/avatars/avatar_kbskin_demo", "images/avatars/avatar_ghost_kbskin_demo",
    "images/avatars/self_inspect_kbskin_demo", "images/map_icons/kbskin_demo",
}) do
    Assets[#Assets + 1] = G.Asset("ATLAS", path .. ".xml")
    Assets[#Assets + 1] = G.Asset("IMAGE", path .. ".tex")
end
AddMinimapAtlas("images/map_icons/kbskin_demo.xml")

local S = G.STRINGS
S.NAMES.KBSKIN_DEMO = "换装示例人"
S.CHARACTER_NAMES.kbskin_demo = "换装示例人"
S.CHARACTER_TITLES.kbskin_demo = "免费外观接线示例"
S.CHARACTER_DESCRIPTIONS.kbskin_demo = "*原生选人和衣柜换外观\n*附带石片、手持物、帽子与清洁扫把\n*世界美术暂用游戏基础资源"
S.CHARACTER_QUOTES.kbskin_demo = "试试原生的换装入口。"
S.CHARACTER_ABOUTME.kbskin_demo = "用于学习自有免费皮肤。"
S.CHARACTER_SURVIVABILITY.kbskin_demo = "正常"
S.CHARACTERS.KBSKIN_DEMO = S.CHARACTERS.GENERIC

for _, item in ipairs(D.items) do
    local key = string.upper(item.base)
    S.NAMES[key] = item.name
    S.RECIPE_DESC[key] = "测试默认与免费变体。"
    S.CHARACTERS.GENERIC.DESCRIBE[key] = "一件自有 prefab 的外观接线示例。"
    AddRecipe2(item.base, { G.Ingredient("twigs", 1) }, G.TECH.NONE,
        { atlas = D.atlas, image = item.default.image .. ".tex" }, { "TOOLS" })
end
AddModCharacter(D.character, "NEUTRAL")
G.require("kbskin/install").Install(env)
