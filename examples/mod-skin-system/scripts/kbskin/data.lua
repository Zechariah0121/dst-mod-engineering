-- 作者主要编辑这张表。所有 ID 都属于本示例；不要把官方库存皮肤填进来。
local M = {
    atlas = "images/inventoryimages/kbskin_demo.xml",
    character = "kbskin_demo",
    characters = {
        { id = "kbskin_demo_none", name = "基础外观示范", normal = "wilson", ghost = "ghost_wilson_build" },
        { id = "kbskin_demo_mint", name = "另一套基础外观示范", normal = "willow", ghost = "ghost_willow_build" },
    },
    items = {
        {
            base = "kbskin_demo_token", name = "示例石片", kind = "item",
            default = { bank = "flint", build = "flint", image = "kbskin_demo_token" },
            variants = {
                { id = "kbskin_demo_token_mint", name = "金色石片示范", bank = "goldnugget", build = "gold_nugget", image = "kbskin_demo_token_mint" },
            },
        },
        {
            base = "kbskin_demo_blade", name = "示例手持物", kind = "hand",
            default = { bank = "spear", build = "swap_spear", image = "kbskin_demo_blade", swap_build = "swap_spear", swap_symbol = "swap_spear" },
            variants = {
                { id = "kbskin_demo_blade_mint", name = "另一把长矛示范", bank = "spear_wathgrithr", build = "swap_spear_wathgrithr", image = "kbskin_demo_blade_mint", swap_build = "swap_spear_wathgrithr", swap_symbol = "swap_spear_wathgrithr" },
            },
        },
        {
            base = "kbskin_demo_hat", name = "示例帽子", kind = "head",
            default = { bank = "strawhat", build = "hat_straw", anim = "anim", image = "kbskin_demo_hat", swap_build = "hat_straw", swap_symbol = "swap_hat" },
            variants = {
                { id = "kbskin_demo_hat_mint", name = "高礼帽示范", bank = "tophat", build = "hat_top", anim = "anim", image = "kbskin_demo_hat_mint", swap_build = "hat_top", swap_symbol = "swap_hat" },
            },
        },
    },
}

-- 这些仅声明读取游戏安装中的基础美术，不携带游戏文件，也不调用库存皮肤。
M.animations = {
    "wilson", "willow", "ghost_wilson_build", "ghost_willow_build",
    "flint", "gold_nugget", "spear", "swap_spear", "spear_wathgrithr", "swap_spear_wathgrithr", "hat_straw", "hat_top",
}
-- 故意把授权名单与美术字段分开。改美术表不会自动为任意 ID 开通免费所有权。
-- 移植时先把前缀和这两张明确名单一同改成自己的命名空间，再填上方的美术。
local namespace = "kbskin_demo"
local owned_bases = { kbskin_demo = true, kbskin_demo_token = true, kbskin_demo_blade = true, kbskin_demo_hat = true }
local free_skins = {
    kbskin_demo_none = "kbskin_demo", kbskin_demo_mint = "kbskin_demo",
    kbskin_demo_token_mint = "kbskin_demo_token",
    kbskin_demo_blade_mint = "kbskin_demo_blade",
    kbskin_demo_hat_mint = "kbskin_demo_hat",
}
for base in pairs(owned_bases) do
    assert(base == namespace or base:sub(1, #namespace + 1) == namespace .. "_", "自有 base 必须使用本 Mod 命名空间")
end
for id, base in pairs(free_skins) do
    assert(owned_bases[base] and id:sub(1, #base + 1) == base .. "_", "免费皮肤必须属于显式自有 base")
end
assert(owned_bases[M.character], "角色不在自有 base 名单内")
M.by_id, M.by_base = {}, {}
local function AddFreeSkin(base, skin)
    assert(free_skins[skin.id] == base and M.by_id[skin.id] == nil, "皮肤没有授权、串用 base 或重复 ID")
    skin.base = base
    M.by_id[skin.id] = skin
end
for _, skin in ipairs(M.characters) do
    skin.kind = "base"
    AddFreeSkin(M.character, skin)
end
for _, item in ipairs(M.items) do
    assert(owned_bases[item.base] and item.base ~= M.character and M.by_base[item.base] == nil, "物品不在自有 base 名单内或重复")
    M.by_base[item.base] = item
    for _, skin in ipairs(item.variants) do
        skin.kind = item.kind
        AddFreeSkin(item.base, skin)
    end
end
return M
