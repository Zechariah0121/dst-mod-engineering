local D = require("kbskin/data")
local V = require("kbskin/visuals")
local result = {}
for _, data in ipairs(D.characters) do
    local skin = CreatePrefabSkin(data.id, {
        base_prefab = D.character,
        type = "base",
        rarity = "Character",
        skin_tags = { "BASE", "KBSKIN_DEMO" },
        build_name_override = data.normal,
        share_bigportrait_name = data.id,
        skins = { normal_skin = data.normal, ghost_skin = data.ghost },
        assets = {
            Asset("ANIM", "anim/" .. data.normal .. ".zip"),
            Asset("ANIM", "anim/" .. data.ghost .. ".zip"),
        },
    })
    result[#result + 1] = skin
end
for _, item in ipairs(D.items) do
    for _, data in ipairs(item.variants) do
        local visual = data
        local skin = CreatePrefabSkin(data.id, {
            base_prefab = item.base,
            type = "item",
            rarity = "Loyal",
            skin_tags = { string.upper(item.base), "CRAFTABLE" },
            build_name_override = data.build,
            init_fn = function(inst) V.Apply(inst, visual) end,
        })
        -- info.clear_fn 不会被当前 CreatePrefabSkin 复制，要赋给返回的 prefab。
        skin.clear_fn = V.Clear
        result[#result + 1] = skin
    end
end
return unpack(result)
