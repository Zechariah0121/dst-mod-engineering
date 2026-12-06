local D = require("kbskin/data")
local M = {}

function M.Equip(inst, owner)
    local item = D.by_base[inst.prefab]
    local visual = inst._kbskin_visual or item.default
    if item.kind == "hand" then
        owner.AnimState:OverrideSymbol("swap_object", visual.swap_build, visual.swap_symbol)
        owner.AnimState:Show("ARM_carry")
        owner.AnimState:Hide("ARM_normal")
    elseif item.kind == "head" then
        owner.AnimState:OverrideSymbol("swap_hat", visual.swap_build, visual.swap_symbol)
        owner.AnimState:Show("HAT")
        owner.AnimState:Show("HAIR_HAT")
        owner.AnimState:Hide("HAIR_NOHAT")
        owner.AnimState:Hide("HAIR")
        if owner.isplayer then
            owner.AnimState:Hide("HEAD")
            owner.AnimState:Show("HEAD_HAT")
            owner.AnimState:Show("HEAD_HAT_NOHELM")
            owner.AnimState:Hide("HEAD_HAT_HELM")
        end
    end
end

function M.Unequip(inst, owner)
    local item = D.by_base[inst.prefab]
    if item.kind == "hand" then
        owner.AnimState:ClearOverrideSymbol("swap_object")
        owner.AnimState:Hide("ARM_carry")
        owner.AnimState:Show("ARM_normal")
    elseif item.kind == "head" then
        owner.AnimState:ClearOverrideSymbol("swap_hat")
        owner.AnimState:Hide("HAT")
        owner.AnimState:Hide("HAIR_HAT")
        owner.AnimState:Show("HAIR_NOHAT")
        owner.AnimState:Show("HAIR")
        if owner.isplayer then
            owner.AnimState:Show("HEAD")
            owner.AnimState:Hide("HEAD_HAT")
            owner.AnimState:Hide("HEAD_HAT_NOHELM")
            owner.AnimState:Hide("HEAD_HAT_HELM")
        end
    end
end

function M.Apply(inst, visual)
    inst._kbskin_visual = visual
    inst.AnimState:SetBank(visual.bank)
    inst.AnimState:SetBuild(visual.build)
    inst.AnimState:PlayAnimation(visual.anim or "idle")
    local item = inst.components.inventoryitem
    if item ~= nil then
        item.atlasname = D.atlas
        item:ChangeImageName(visual.image)
    end
    local equip = inst.components.equippable
    if equip ~= nil and equip:IsEquipped() and item ~= nil and item.owner ~= nil then
        M.Equip(inst, item.owner)
    end
end

function M.Clear(inst)
    local item = D.by_base[inst.prefab]
    if item ~= nil then
        M.Apply(inst, item.default)
    end
end
return M
