"""Lua 5.1 合同模拟；读取本机指定源码，不把游戏源码存入示例。

这不是专服、客机或画面验收。依赖 lupa.lua51。
"""
from pathlib import Path
import argparse
import json
import zipfile
from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scripts-zip", required=True)
    args = parser.parse_args()
    lua = LuaRuntime()
    lua.globals().EXAMPLE_ROOT = ROOT.as_posix()
    lua.execute('package.path = EXAMPLE_ROOT .. "/scripts/?.lua;" .. package.path')
    syntax = lua.eval("function(s,n) local f,e=loadstring(s,n); return f ~= nil,e end")
    for file in ROOT.rglob("*.lua"):
        ok, error = syntax(file.read_text(encoding="utf-8-sig"), str(file))
        assert ok, (file, error)
    # 作者误改主要美术表时，不能悄悄把外部对象/官方 ID 放进免费所有权。
    data_source = (ROOT / "scripts/kbskin/data.lua").read_text(encoding="utf-8")
    evaluate = lua.eval("function(s) return pcall(assert(loadstring(s))) end")
    for old, new in [
        ('base = "kbskin_demo_token"', 'base = "spear"'),
        ('id = "kbskin_demo_token_mint"', 'id = "spear_forge"'),
        ('id = "kbskin_demo_token_mint"', 'id = "kbskin_demo_hat_mint"'),
    ]:
        ok, error = evaluate(data_source.replace(old, new, 1))
        assert not ok, ("错误配置未被拒绝", old, new)
    lua.execute(r'''
        function table.contains(t, value) for _, v in ipairs(t or {}) do if value == v then return true end end return false end
        function table.getn(t) return #t end
        function ExceptionArrays(a, b) return a end
        function Prefab(name, fn, assets, prefabs) return {name=name,fn=fn,assets=assets,prefabs=prefabs} end
        function Asset(kind, name) return {type=kind,file=name} end
        function global(name) end
        Prefabs = {}
        PREFAB_SKINS = {kbskin_demo_token={"third_party_token_skin"}}
        PREFAB_SKINS_IDS = {kbskin_demo_token={third_party_token_skin=1}}
        STRINGS = {SKIN_NAMES={},SKIN_DESCRIPTIONS={},SKIN_QUOTES={}}
        DST_CHARACTERLIST = {"wilson"}
        MODCHARACTERLIST = {"kbskin_demo", "third_party_character"}
        MODCHARACTEREXCEPTIONS_DST = {}
        SEAMLESSSWAP_CHARACTERLIST = {}
        Ents = {}
        local inventory = {}
        local function native(self,id,...) return id == "owned_clothing", "native-result", ... end
        inventory.CheckOwnership = native
        inventory.CheckOwnershipGetLatest = native
        function inventory:CheckClientOwnership(userid,id,...) return native(self,id,...) end
        TheInventory = setmetatable({}, {__index=inventory})
        function IsClothingItem(id) return id == "owned_clothing" or id == "unowned_clothing" end
        TheNet = {IsDedicated=function() return false end}
        local affinity = {}
        local loadout = {}
        function loadout._ctor(self,profile,character,flag)
            self.have_base = table.contains(DST_CHARACTERLIST,character)
            if flag == "fail" then error("expected ctor failure") end
        end
        package.preload["skin_affinity_info"] = function() return affinity end
        package.preload["widgets/redux/loadoutselect"] = function() return loadout end
        function SpawnPrefab(...) return "native-spawn", ... end
        Sim = { ReskinEntity=function(...) return "native-reskin", ... end }
        env = {GLOBAL=_G,RegisterInventoryItemAtlas=function() end}
    ''')
    with zipfile.ZipFile(args.scripts_zip) as archive:
        for file, symbol in [("scripts/prefabskin.lua", "CreatePrefabSkin"), ("scripts/networking.lua", "ValidateSpawnPrefabRequest")]:
            source = archive.read(file).decode("utf-8-sig")
            start = source.index("function " + symbol + "(")
            end = source.index("\nend", start) + len("\nend")
            lua.execute(source[start:end])
    lua.execute(r'''
        local D = require("kbskin/data")
        local V = require("kbskin/visuals")
        require("kbskin/install").Install(env)
        -- 已有皮肤及顺序不丢失；追加索引仅代表 UI/RPC 数组位置。
        assert(PREFAB_SKINS.kbskin_demo_token[1] == "third_party_token_skin")
        assert(PREFAB_SKINS_IDS.kbskin_demo_token.kbskin_demo_token_mint == 2)
        for id in pairs(D.by_id) do
            assert(TheInventory:CheckOwnership(id))
            local owned,stamp = TheInventory:CheckOwnershipGetLatest(id)
            assert(owned and stamp == 0)
            assert(TheInventory:CheckClientOwnership("KU_example",id))
        end
        local owned,marker,trailing = TheInventory:CheckOwnership("unowned_official_skin","extra")
        assert(not owned and marker == "native-result" and trailing == "extra")
        assert(not TheInventory:CheckClientOwnership("KU_example","third_party_skin"))

        local result,name,skin,id,creator,custom = SpawnPrefab("kbskin_demo_token","kbskin_demo_token_mint",123,"KU_example","data")
        assert(result == "native-spawn" and name == "kbskin_demo_token" and skin == "kbskin_demo_token_mint" and id == 0 and creator == "KU_example" and custom == "data")
        result,name,skin,id,creator,custom = SpawnPrefab("spear","kbskin_demo_token_mint",123,"KU_example","saved-data")
        assert(result == "native-spawn" and name == "spear" and skin == nil and id == nil and creator == "KU_example" and custom == "saved-data")
        result,name,skin,id = SpawnPrefab("kbskin_demo_token","kbskin_demo_mint",123)
        assert(result == "native-spawn" and name == "kbskin_demo_token" and skin == nil and id == nil)
        result,name,skin,id = SpawnPrefab("spear","official_skin",987)
        assert(result == "native-spawn" and name == "spear" and skin == "official_skin" and id == 987)
        Ents[1] = {prefab="kbskin_demo_blade"}
        Ents[2] = {prefab="spear"}
        local r,sim,guid,old,new,sid,who,tail = Sim:ReskinEntity(1,nil,"kbskin_demo_blade_mint",999,"KU_example","tail")
        assert(r == "native-reskin" and guid == 1 and new == "kbskin_demo_blade_mint" and sid == 0 and who == "KU_example" and tail == "tail")
        assert(Sim:ReskinEntity(2,nil,"kbskin_demo_blade_mint",999) == false)
        assert(Sim:ReskinEntity(1,nil,"kbskin_demo_token_mint",999) == false)
        r,sim,guid,old,new,sid = Sim:ReskinEntity(2,nil,"official_skin",654)
        assert(r == "native-reskin" and guid == 2 and new == "official_skin" and sid == 654)
        r,sim,guid,old,new,sid = Sim:ReskinEntity(1,"kbskin_demo_blade_mint",nil,nil)
        assert(r == "native-reskin" and guid == 1 and old == "kbskin_demo_blade_mint" and new == nil and sid == nil)

        -- 执行当前原版整段入场校验，再只补自己的角色 base；衣服始终由原版判定。
        local c,b,body,hand,legs,feet = ValidateSpawnPrefabRequest("KU_example","kbskin_demo","kbskin_demo_mint","owned_clothing","unowned_clothing","kbskin_demo_token_mint","")
        assert(c == "kbskin_demo" and b == "kbskin_demo_mint" and body == "owned_clothing" and hand == nil and legs == nil and feet == nil)
        c,b = ValidateSpawnPrefabRequest("KU_example","kbskin_demo","kbskin_demo_token_mint","","","","")
        assert(c == "kbskin_demo" and b == "kbskin_demo_none")
        c,b = ValidateSpawnPrefabRequest("KU_example","wilson","kbskin_demo_mint","","","","")
        assert(c == "wilson" and b == nil)
        c,b = ValidateSpawnPrefabRequest("KU_example","third_party_character","kbskin_demo_mint","","","","")
        assert(c == "third_party_character" and b == nil)
        c,b = ValidateSpawnPrefabRequest("","kbskin_demo","kbskin_demo_mint","","","","")
        assert(c == "kbskin_demo" and b == nil)
        c,b = ValidateSpawnPrefabRequest("KU_example","invalid_character","kbskin_demo_mint","","","","")
        assert(c == "wilson" and b == nil)

        -- 自有角色页有 base tab；第三方构造无变化；构造异常后恢复同一份原表。
        local L = require("widgets/redux/loadoutselect")
        local original = DST_CHARACTERLIST
        local obj={}; L._ctor(obj,{},"kbskin_demo"); assert(obj.have_base and DST_CHARACTERLIST == original)
        obj={}; L._ctor(obj,{},"third_party_character"); assert(not obj.have_base and DST_CHARACTERLIST == original)
        assert(not pcall(L._ctor,{}, {},"kbskin_demo","fail")); assert(DST_CHARACTERLIST == original)
        assert(not table.contains(original,"kbskin_demo"))

        -- 当前 CreatePrefabSkin 的真实实现，验证 clear_fn 与人物正常/幽灵 build。
        local definitions={dofile(EXAMPLE_ROOT .. "/scripts/prefabs/kbskin_demo_skins.lua")}
        assert(#definitions == 5)
        for _,p in ipairs(definitions) do
            Prefabs[p.name]=p
            if p.type == "item" then assert(p.init_fn and p.clear_fn == V.Clear) end
        end
        assert(Prefabs.kbskin_demo_none.skins.normal_skin == "wilson")
        assert(Prefabs.kbskin_demo_mint.skins.ghost_skin == "ghost_willow_build")

        local function Animator()
            return {
                SetBank=function(s,v) s.bank=v end, SetBuild=function(s,v) s.build=v end,
                PlayAnimation=function(s,v) s.anim=v end,
                OverrideSymbol=function(s,target,build,symbol) s[target]={build,symbol} end,
                ClearOverrideSymbol=function(s,target) s[target]=nil end,
                Show=function(s,target) s[target]=true end, Hide=function(s,target) s[target]=false end,
            }
        end
        for _, item in ipairs(D.items) do
            local owner={AnimState=Animator(),isplayer=true}
            local inst={prefab=item.base,AnimState=Animator(),components={}}
            inst.components.inventoryitem={owner=owner,ChangeImageName=function(s,n) s.image=n end}
            if item.kind ~= "item" then inst.components.equippable={IsEquipped=function() return true end} end
            local p=Prefabs[item.variants[1].id]
            p.init_fn(inst)
            assert(inst.AnimState.build == item.variants[1].build)
            assert(inst.components.inventoryitem.image == item.variants[1].image)
            if item.kind == "hand" then assert(owner.AnimState.swap_object[1] == item.variants[1].swap_build) end
            if item.kind == "head" then assert(owner.AnimState.swap_hat[1] == item.variants[1].swap_build and owner.AnimState.HEAD == false) end
            p.clear_fn(inst)
            assert(inst.AnimState.build == item.default.build and inst.components.inventoryitem.image == item.default.image)
            if item.kind ~= "item" then V.Unequip(inst,owner) end
            if item.kind == "hand" then assert(owner.AnimState.swap_object == nil and owner.AnimState.ARM_normal == true) end
            if item.kind == "head" then assert(owner.AnimState.swap_hat == nil and owner.AnimState.HEAD == true) end
            -- 客机可视回调不假定任何服务器组件；native 网络表现仍需真实客机验收。
            p.init_fn({prefab=item.base,AnimState=Animator(),components={}})
        end
    ''')
    print(json.dumps({"syntax": "Lua 5.1 PASS", "contracts": "PASS", "current_source_functions_executed": ["CreatePrefabSkin", "ValidateSpawnPrefabRequest"], "runtime_game_verified": False}, ensure_ascii=False))


if __name__ == "__main__":
    main()
