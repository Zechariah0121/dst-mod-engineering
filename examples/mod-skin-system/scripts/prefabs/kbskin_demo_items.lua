local D = require("kbskin/data")
local V = require("kbskin/visuals")
local assets = {}
for _, name in ipairs(D.animations) do assets[#assets + 1] = Asset("ANIM", "anim/" .. name .. ".zip") end
local result = {}

for _, data in ipairs(D.items) do
    local item = data
    local function Fn()
        local inst = CreateEntity()
        inst.entity:AddTransform()
        inst.entity:AddAnimState()
        inst.entity:AddNetwork()
        MakeInventoryPhysics(inst)
        inst.AnimState:SetBank(item.default.bank)
        inst.AnimState:SetBuild(item.default.build)
        inst.AnimState:PlayAnimation(item.default.anim or "idle")
        if item.kind == "hand" then inst:AddTag("weapon") end
        if item.kind == "head" then inst:AddTag("hat") end
        inst.entity:SetPristine()
        if not TheWorld.ismastersim then return inst end
        inst:AddComponent("inspectable")
        inst:AddComponent("inventoryitem")
        inst.components.inventoryitem.atlasname = D.atlas
        inst.components.inventoryitem:ChangeImageName(item.default.image)
        if item.kind ~= "item" then
            inst:AddComponent("equippable")
            inst.components.equippable.equipslot = item.kind == "head" and EQUIPSLOTS.HEAD or EQUIPSLOTS.HANDS
            inst.components.equippable:SetOnEquip(V.Equip)
            inst.components.equippable:SetOnUnequip(V.Unequip)
            if item.kind == "hand" then
                inst:AddComponent("weapon")
                inst.components.weapon:SetDamage(34)
            end
        end
        MakeHauntableLaunch(inst)
        return inst
    end
    result[#result + 1] = Prefab(item.base, Fn, assets)
end
return unpack(result)
