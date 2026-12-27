local fs = require("@lune/fs")
local luau = require("@lune/luau")
local serde = require("@lune/serde")
local rb = require("@lune/roblox")
local provenance = serde.decode("json",fs.readFile("provenance.json"))
assert(provenance.kind=="offline-worldgenerator-lune" and provenance.shimProfile=="static-part-property-allowlist-v2" and provenance.scope=="generated-static-anchored-parts-only" and type(provenance.seed)=="number" and provenance.seed%1==0)
local function noImports() error("Blocked import in game config") end
local config = luau.load(fs.readFile("GameConfig.luau"), {environment={Vector3=rb.Vector3,Color3=rb.Color3,Enum=rb.Enum,require=noImports}})()
local instanceCount=0
-- Static geometry shim only; explicitly reject new instance classes/properties rather
-- than silently treating unknown Roblox behavior as rendered. Known decorative,
-- collision and GUI properties below are accepted for source compatibility, not simulated.
local propsByClass={
 Workspace={Gravity=true}, ReplicatedStorage={}, Folder={}, Model={}, RemoteEvent={},
 Part={Size=true,CFrame=true,Anchored=true,Color=true,Material=true,Shape=true,Transparency=true,
       TopSurface=true,BottomSurface=true,CanCollide=true,CastShadow=true,Reflectance=true},
 BillboardGui={Size=true,StudsOffset=true,MaxDistance=true,LightInfluence=true},
 Frame={Size=true,BackgroundColor3=true,BackgroundTransparency=true},
 UICorner={CornerRadius=true},UIStroke={Color=true,Thickness=true},
 TextLabel={Size=true,BackgroundTransparency=true,Font=true,TextScaled=true,TextColor3=true,Text=true},
 PointLight={Brightness=true,Color=true,Range=true},
}
local simpleSignal={Connect=function(_,cb) return {Disconnect=function()end} end}
local function removeChild(parent,child)
 if parent then local children=parent._children; for i,v in ipairs(children) do if v==child then table.remove(children,i);break end end end
end
local methods={}
function methods:FindFirstChild(name)
 for _,x in ipairs(self._children) do if x.Name==name then return x end end
 return nil
end
function methods:WaitForChild(name) return assert(self:FindFirstChild(name),name) end
function methods:GetChildren() return table.clone(self._children) end
function methods:SetAttribute(k,v) self._attrs[k]=v end
function methods:FireAllClients(...) end
function methods:FireClient(...) end
function methods:Destroy() self.Parent=nil end
function methods:ClearAllChildren() for _,x in ipairs(table.clone(self._children)) do x.Parent=nil end end
local Instance={}
function Instance.new(className,parent)
 local allowed=assert(propsByClass[className],"Unsupported offline instance class: "..tostring(className))
 instanceCount+=1;assert(instanceCount<=20000,"Offline instance count limit exceeded")
 local p={_attrs={},_children={},_props={ClassName=className,Name=className}}
 if className=="Part" then
  p._props.Shape=rb.Enum.PartType.Block;p._props.Material=rb.Enum.Material.SmoothPlastic
  p._props.Transparency=0;p._props.Anchored=false;p._props.Touched=simpleSignal
 end
 setmetatable(p,{__index=function(self,k)
  if methods[k] then
   if k=="FireClient" or k=="FireAllClients" then assert(className=="RemoteEvent","RemoteEvent method on "..className) end
   return methods[k]
  end
  if k=="Position" and className=="Part" then return assert(self._props.CFrame,"Unset Part.CFrame").Position end
  local v=self._props[k]
  if k=="Parent" or v~=nil then return v end
  error("Unsupported or unset offline property read: "..className.."."..tostring(k))
 end,__newindex=function(self,k,v)
  assert(k=="Name" or k=="Parent" or allowed[k],"Unsupported offline property write: "..className.."."..tostring(k))
  if k=="Parent" then
   assert(v==nil or (type(v)=="table" and rawget(v,"_children")),"Invalid offline parent")
   local ancestor=v
   while ancestor do assert(ancestor~=self,"Offline parent cycle");ancestor=ancestor._props.Parent end
   removeChild(self._props.Parent,self);if v then table.insert(v._children,self) end
  elseif k=="Name" then assert(type(v)=="string","Invalid offline name") end
  self._props[k]=v
 end})
 p.Parent=parent
 return p
end
local workspace=Instance.new("Workspace")
Instance.new("Folder",workspace).Name="CloneWorld"
local rs=Instance.new("ReplicatedStorage")
rs._props.Shared={GameConfig={}}
local players={GetPlayers=function() return {} end,GetPlayerFromCharacter=function()return nil end}
local run={Heartbeat=simpleSignal}
local services={ReplicatedStorage=rs,Players=players,RunService=run}
local G={}
local Random=rb.Random
local rngLabel="Lune Roblox Random"
if not Random then
 rngLabel="offline Park-Miller replacement (not Roblox Random parity)"
 Random={new=function(seed)
  local state=(math.floor(seed)%2147483646)+1
  return {NextInteger=function(_,a,b)
   state=(state*48271)%2147483647
   return a+math.floor((state/2147483647)*(b-a+1))
  end}
 end}
end
local env={game={GetService=function(_,name)return assert(services[name],name)end},workspace=workspace,
 Instance=Instance,Vector3=rb.Vector3,CFrame=rb.CFrame,Color3=rb.Color3,Enum=rb.Enum,UDim=rb.UDim,UDim2=rb.UDim2,Random=Random,
 require=function(module) assert(module==rs.Shared.GameConfig);return config end,
 _G=G,task={spawn=function(_) end,wait=function() end},os={time=function()return config.WORLD_GEN.ROTATION_SECONDS*provenance.seed end,clock=function()return 1000 end}}
local f=luau.load(fs.readFile("WorldGenerator.server.luau"),{environment=env,debugName="WorldGenerator @ "..provenance.commit})
f()
local root=assert(workspace:FindFirstChild("CloneWorld"):FindFirstChild("ActiveTower"))
local function xyz(v)return {v.X,v.Y,v.Z} end
local function enum(e,default) if e then return e.Name or tostring(e) end return default end
local parts={}
local function walk(obj,path)
 local p=path.."/"..obj.Name
 if obj.ClassName=="Part" then
  assert(obj.Anchored==true,"Only anchored static part geometry is supported")
  assert(#parts<10000,"Offline part count limit exceeded")
  local cf={obj.CFrame:GetComponents()}
  assert(#cf==12,"invalid CFrame components")
  local c=obj.Color
  table.insert(parts,{path=p,class=obj.ClassName,position=xyz(obj.CFrame.Position),cframe=cf,size=xyz(obj.Size),color={c.R,c.G,c.B},
   material=enum(obj.Material,"SmoothPlastic"),shape=enum(obj.Shape,"Block"),
   transparency=obj.Transparency or 0})
 end
 for _,child in ipairs(obj._children)do walk(child,p) end
end
walk(root,"CloneWorld")
local world=assert(G.CurrentWorld)
local rooms={}
for _,r in pairs(world.blocks)do table.insert(rooms,{id=r.id,tier=r.tier,name=r.name,center=xyz(r.center),halfW=r.halfW,halfD=r.halfD}) end
table.sort(rooms,function(a,b)return a.id<b.id end)
assert(world.seed==provenance.seed)
fs.writeFile("snapshot.json",serde.encode("json",{schema="tycoon-offline-geometry-v4",commit=provenance.commit,provenance=provenance,seed=world.seed,name=world.name,rng=rngLabel,rooms=rooms,parts=parts,totalParts=#parts,roomCount=#rooms},true))
print("SNAPSHOT",world.seed,world.name,#parts,#rooms,rngLabel)
