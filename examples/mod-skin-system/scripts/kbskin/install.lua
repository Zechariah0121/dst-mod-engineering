local D = require("kbskin/data")
local M = {}

local function AppendUnique(list, value)
    for _, old in ipairs(list) do
        if old == value then return end
    end
    list[#list + 1] = value
end

function M.Install(env)
    local G = env.GLOBAL
    local affinity = G.require("skin_affinity_info")
    local function Add(base, skin)
        local list = G.PREFAB_SKINS[base] or {}
        G.PREFAB_SKINS[base] = list
        AppendUnique(list, skin.id)
        local ids = G.PREFAB_SKINS_IDS[base] or {}
        G.PREFAB_SKINS_IDS[base] = ids
        for index, id in ipairs(list) do ids[id] = index end
        G.STRINGS.SKIN_NAMES[skin.id] = skin.name
        G.STRINGS.SKIN_DESCRIPTIONS[skin.id] = "本 Mod 免费演示外观；不是账户库存物品。"
        G.STRINGS.SKIN_QUOTES[skin.id] = "换一套外观，继续冒险。"
    end
    for _, skin in ipairs(D.characters) do
        Add(D.character, skin)
        affinity[D.character] = affinity[D.character] or {}
        AppendUnique(affinity[D.character], skin.id)
    end
    for _, item in ipairs(D.items) do
        -- 当前 CreatePrefabSkin 会读取这个全局名。它只属于我们的新 prefab。
        G.global(item.base .. "_clear_fn")
        env.RegisterInventoryItemAtlas(D.atlas, item.default.image .. ".tex")
        for _, skin in ipairs(item.variants) do
            Add(item.base, skin)
            env.RegisterInventoryItemAtlas(D.atlas, skin.image .. ".tex")
        end
    end
    env.RegisterInventoryItemAtlas(D.atlas, D.character .. ".tex")
    env.RegisterInventoryItemAtlas(D.atlas, "kbskin_demo_mint.tex")

    -- 免费所有权仅回答已登记的自有 ID；其余调用原方法，参数与返回值原样保留。
    local inventory = G.getmetatable(G.TheInventory).__index
    local ownership = inventory.CheckOwnership
    inventory.CheckOwnership = function(self, id, ...)
        if D.by_id[id] ~= nil then return true end
        return ownership(self, id, ...)
    end
    local latest = inventory.CheckOwnershipGetLatest
    inventory.CheckOwnershipGetLatest = function(self, id, ...)
        if D.by_id[id] ~= nil then return true, 0 end
        return latest(self, id, ...)
    end
    local client = inventory.CheckClientOwnership
    inventory.CheckClientOwnership = function(self, userid, id, ...)
        if D.by_id[id] ~= nil then return true end
        return client(self, userid, id, ...)
    end

    local spawn = G.SpawnPrefab
    G.SpawnPrefab = function(name, skin, skin_id, ...)
        local own = D.by_id[skin]
        if own ~= nil then
            local base = type(name) == "string" and name:match("[^/]+$") or name
            if base ~= own.base then
                -- 旧档或错误调用里的串用皮肤只丢外观，保留基础物品和后续原版读档。
                return spawn(name, nil, nil, ...)
            end
            if own.kind ~= "base" then skin_id = 0 end
        end
        return spawn(name, skin, skin_id, ...)
    end
    local reskin = G.Sim.ReskinEntity
    G.Sim.ReskinEntity = function(sim, guid, oldskin, newskin, skin_id, ...)
        local own = D.by_id[newskin]
        if own ~= nil then
            local inst = G.Ents[guid]
            -- 人物走 skinner；物品只允许精确 base 配对，拒绝跨 prefab 的自有 ID。
            if own.kind == "base" or inst == nil or inst.prefab ~= own.base then return false end
            skin_id = 0
        end
        return reskin(sim, guid, oldskin, newskin, skin_id, ...)
    end

    -- 原版先完成角色/服饰校验；只补回被原版 Mod 分支剥掉的自有角色外观。
    local validate = G.ValidateSpawnPrefabRequest
    G.ValidateSpawnPrefabRequest = function(userid, prefab, base, ...)
        local character, validated_base, body, hand, legs, feet = validate(userid, prefab, base, ...)
        if prefab == D.character and character == D.character and type(userid) == "string" and userid ~= "" then
            local own = D.by_id[base]
            if own ~= nil and own.kind == "base" and own.base == character then
                validated_base = base
            else
                validated_base = D.character .. "_none"
            end
        end
        return character, validated_base, body, hand, legs, feet
    end

    if not G.TheNet:IsDedicated() then
        local Loadout = G.require("widgets/redux/loadoutselect")
        local ctor = Loadout._ctor
        Loadout._ctor = function(self, profile, character, ...)
            if character ~= D.character then return ctor(self, profile, character, ...) end
            -- 原生构造器只给默认角色建 base 页。临时副本不改全局角色名单的原表。
            local original = G.DST_CHARACTERLIST
            local temporary = {}
            for i, name in ipairs(original) do temporary[i] = name end
            AppendUnique(temporary, character)
            G.DST_CHARACTERLIST = temporary
            local ok, err = G.pcall(ctor, self, profile, character, ...)
            G.DST_CHARACTERLIST = original
            if not ok then G.error(err, 0) end
        end
    end
end
return M
