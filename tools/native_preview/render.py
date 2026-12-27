#!/usr/bin/env python3
"""Offline geometry rasterizer for Lune/Team Test snapshots. NOT Roblox renderer."""
import argparse, hashlib, io, json, math, os, pathlib, re, resource, signal, sys, time
# Bound native BLAS thread-pool memory before importing NumPy on Linux.
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
os.environ["MKL_NUM_THREADS"]="1"
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def shape(kind):
    if kind=="Block":
        v=np.array([(x,y,z) for z in (-.5,.5) for y in(-.5,.5) for x in(-.5,.5)])
        q=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
    elif kind=="Cylinder":
        n=16;v=np.array([(x,.5*math.cos(2*math.pi*i/n),.5*math.sin(2*math.pi*i/n)) for x in(-.5,.5) for i in range(n)])
        q=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    elif kind=="Ball":
        n=12;k=8;v=np.array([(.5*math.cos(math.pi*j/k),.5*math.sin(math.pi*j/k)*math.cos(2*math.pi*i/n),.5*math.sin(math.pi*j/k)*math.sin(2*math.pi*i/n)) for j in range(k+1) for i in range(n)])
        q=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(k) for i in range(n)]
    else:raise ValueError("Unsupported shape "+kind)
    return v,np.array([(poly[0],poly[j],poly[j+1]) for poly in q for j in range(1,len(poly)-1)])

MESH={k:shape(k) for k in ("Block","Cylinder","Ball")}
SCHEMAS=("tycoon-offline-geometry-v4",)
SHIM_PROFILE="static-part-property-allowlist-v2"
RNGS=("offline Park-Miller replacement (not Roblox Random parity)", "Lune Roblox Random")
MAX_BYTES=16*1024*1024
MAX_PARTS=10_000
MAX_TRIANGLES=180_000
MAX_PIXELS=4_000_000
MAX_RASTER_WORK_PIXELS=32_000_000
MAX_WALL_SECONDS=10
MAX_DIMENSION=2048
MAX_ADDRESS_SPACE=768*1024*1024
SHA_RE=re.compile(r"[0-9a-f]{64}")
COMMIT_RE=re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")

def require(condition,message):
    if not condition:raise ValueError(message)

def finite_vector(value,n,label,lo,hi):
    require(isinstance(value,list) and len(value)==n,label+" must contain "+str(n)+" numbers")
    require(all(type(x) in (int,float) and math.isfinite(x) and lo<=x<=hi for x in value),label+" out of range or non-finite")
    return np.asarray(value,dtype=np.float64)

def text_field(value,label,max_len=160):
    require(isinstance(value,str) and 0<len(value)<=max_len and not any(ord(c)<32 or 0xD800<=ord(c)<=0xDFFF for c in value),label+" invalid")
    return value

def unique_object(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,"duplicate JSON object key: "+str(k)[:80])
        out[k]=v
    return out

def validate(raw,schema,commit,digest,rng):
    require(len(raw)<=MAX_BYTES,"snapshot exceeds 16 MiB limit")
    require(schema in SCHEMAS,"unsupported expected schema")
    require(isinstance(commit,str) and COMMIT_RE.fullmatch(commit),"expected commit must be a full lowercase 40/64-hex Git ID")
    require(isinstance(digest,str) and SHA_RE.fullmatch(digest),"expected snapshot SHA-256 must be 64 lowercase hex characters")
    require(hashlib.sha256(raw).hexdigest()==digest,"snapshot SHA-256 mismatch")
    try:
        j=json.loads(raw,object_pairs_hook=unique_object,parse_constant=lambda s: (_ for _ in ()).throw(ValueError("nonfinite JSON: "+s)))
    except (UnicodeDecodeError,ValueError,RecursionError) as exc:raise ValueError("invalid snapshot JSON: "+str(exc)) from exc
    require(isinstance(j,dict),"snapshot must be an object")
    require(j.get("schema")==schema,"schema mismatch")
    require(j.get("commit")==commit,"source commit mismatch")
    require(rng in RNGS and j.get("rng")==rng,"source RNG provenance mismatch")
    require(type(j.get("seed")) is int and 1<=j["seed"]<=2147483646,"seed invalid")
    text_field(j.get("name"),"world name")
    if schema==SCHEMAS[0]:
        pr=j.get("provenance")
        require(isinstance(pr,dict) and set(pr)=={"kind","shimProfile","scope","commit","seed","sourceSha256","gitProof","luneVersion","luneSha256"} and pr.get("kind")=="offline-worldgenerator-lune" and pr.get("commit")==commit,"missing/invalid source provenance")
        require(pr.get("shimProfile")==SHIM_PROFILE and pr.get("scope")=="generated-static-anchored-parts-only","unsupported shim scope/provenance")
        require(pr.get("luneVersion")=="0.11.2" and isinstance(pr.get("luneSha256"),str) and SHA_RE.fullmatch(pr["luneSha256"]),"invalid Lune provenance")
        hashes=pr.get("sourceSha256")
        require(isinstance(hashes,dict) and set(hashes)=={"WorldGenerator.server.luau","GameConfig.luau"} and all(isinstance(v,str) and SHA_RE.fullmatch(v) for v in hashes.values()),"invalid source file hashes")
        require(type(pr.get("seed")) is int and pr["seed"]==j["seed"],"source seed mismatch")
        proof=pr.get("gitProof")
        require(isinstance(proof,dict) and set(proof)=={"objectFormat","rootTree","treePaths","blobOids"},"missing/invalid Git object proof")
        fmt=proof["objectFormat"];require(fmt in ("sha1","sha256"),"unsupported Git proof object format")
        oid_length=40 if fmt=="sha1" else 64
        def valid_oid(v):return isinstance(v,str) and bool(re.fullmatch("[0-9a-f]{"+str(oid_length)+"}",v))
        require(valid_oid(commit) and valid_oid(proof["rootTree"]),"Git proof object format mismatch")
        paths,ids=proof["treePaths"],proof["blobOids"]
        names={"WorldGenerator.server.luau","GameConfig.luau"}
        require(isinstance(paths,dict) and isinstance(ids,dict) and set(paths)==names and set(ids)==names,"Git proof source paths mismatch")
        for name,depth in (("WorldGenerator.server.luau",3),("GameConfig.luau",4)):
            chain=paths[name]
            require(isinstance(chain,list) and len(chain)==depth and all(valid_oid(v) for v in chain) and len(set(chain))==depth and chain[0]==proof["rootTree"] and valid_oid(ids[name]),"invalid Git proof tree chain")
        require(paths["WorldGenerator.server.luau"][1]==paths["GameConfig.luau"][1],"Git proof shared src tree mismatch")

    parts=j.get("parts")
    require(isinstance(parts,list) and 0<len(parts)<=MAX_PARTS,"parts must contain 1.."+str(MAX_PARTS)+" items")
    require(type(j.get("totalParts")) is int and j["totalParts"]==len(parts),"part count mismatch")
    require(isinstance(j.get("rooms"),list) and type(j.get("roomCount")) is int and 1<=j["roomCount"]<=1000 and len(j["rooms"])==j["roomCount"],"room count mismatch")
    seen_rooms=set()
    for i,room in enumerate(j["rooms"]):
        label="room["+str(i)+"]"
        require(isinstance(room,dict) and set(room)=={"id","tier","name","center","halfW","halfD"},label+" fields invalid")
        tier=room["tier"]
        require(type(tier) is int and 1<=tier<=5,label+" tier invalid")
        rid=text_field(room["id"],label+".id",32)
        require(re.fullmatch(r"T"+str(tier)+r"_R[1-9][0-9]*",rid) and rid not in seen_rooms,label+" id invalid or duplicate");seen_rooms.add(rid)
        text_field(room["name"],label+".name")
        finite_vector(room["center"],3,label+".center",-100_000,100_000)
        finite_vector([room["halfW"],room["halfD"]],2,label+".halfW/halfD",1e-5,100_000)
    unknown=sorted({str(p.get("shape"))[:80] for p in parts if isinstance(p,dict) and (not isinstance(p.get("shape"),str) or p.get("shape") not in MESH)})
    require(not unknown,"unsupported shapes (no image generated): "+", ".join(unknown))
    ntri=0; visible=0
    for i,p in enumerate(parts):
        label="part["+str(i)+"]"
        require(isinstance(p,dict),label+" is not an object")
        require(p.get("class")=="Part",label+" unsupported part class (no image generated)")
        path=text_field(p.get("path"),label+".path",480)
        require(path.startswith("CloneWorld/ActiveTower/"),label+" outside expected generated source tree")
        text_field(p.get("material"),label+".material",64)
        cf=finite_vector(p.get("cframe"),12,label+".cframe",-100_000,100_000)
        require(np.all(np.abs(cf[3:])<=1.002),label+" rotation coefficients out of range")
        R=cf[3:].reshape(3,3)
        require(np.allclose(R@R.T,np.eye(3),rtol=0,atol=.003) and abs(float(np.linalg.det(R))-1)<.005,label+" rotation not a proper orthonormal matrix")
        pos=finite_vector(p.get("position"),3,label+".position",-100_000,100_000)
        require(np.allclose(pos,cf[:3],rtol=0,atol=.01),label+" position/CFrame mismatch")
        finite_vector(p.get("size"),3,label+".size",1e-5,100_000)
        finite_vector(p.get("color"),3,label+".color",0,1)
        a=p.get("transparency")
        require(type(a) in (int,float) and math.isfinite(a) and 0<=a<=1,label+".transparency out of range")
        if a<1:
            visible+=1;ntri+=len(MESH[p["shape"]][1])
        require(ntri<=MAX_TRIANGLES,"geometry triangle budget exceeded")
    require(visible>0,"snapshot has no visible parts")
    return j

def set_memory_limit():
    soft,hard=resource.getrlimit(resource.RLIMIT_AS)
    limit=min(MAX_ADDRESS_SPACE,soft if soft>=0 else MAX_ADDRESS_SPACE,hard if hard>=0 else MAX_ADDRESS_SPACE)
    resource.setrlimit(resource.RLIMIT_AS,(limit,hard))
    return limit

def validate_dimensions(w,h,ss):
    require(type(w) is int and type(h) is int and 320<=w<=MAX_DIMENSION and 240<=h<=MAX_DIMENSION,"dimensions must be 320..2048 x 240..2048")
    require(type(ss) is int and ss in (1,2) and w*h*ss*ss<=MAX_PIXELS,"supersampled pixel budget exceeds 4 million")

# Proper rotation from Roblox Y-up to a right-handed Z-up coordinate system.
B=np.array([[1,0,0],[0,0,-1],[0,1,0]])
def norm(v):return v/np.linalg.norm(v)
def point_geometry(part):
    v,tri=MESH[part["shape"]];cf=np.array(part["cframe"],dtype=np.float64);R=cf[3:].reshape(3,3);pos=B@cf[:3]
    xyz=(v*np.array(part["size"]))@R.T@B.T+pos
    return xyz,tri,pos

def camera(parts, direction, w,h):
    d=norm(np.asarray(direction)); right=norm(np.cross([0,0,1],d));up=np.cross(d,right);axes=np.stack([right,up,d],axis=1)
    geoms=[];mn=np.array([np.inf,np.inf]);mx=-mn
    for p in parts:
        if p["transparency"]>=1:continue
        xyz,tri,center=point_geometry(p)
        proj=xyz@axes;mn=np.minimum(mn,proj[:,:2].min(axis=0));mx=np.maximum(mx,proj[:,:2].max(axis=0))
        geoms.append((p,xyz,tri,center,proj))
    require(bool(geoms),"selection has no visible parts");span=np.maximum(mx-mn,1e-8);scale=.90*min(w/span[0],h/span[1]);mid=(mx+mn)*.5
    return d,geoms,scale,mid

def render(parts,w,h,ss,direction):
    validate_dimensions(w,h,ss)
    w*=ss;h*=ss
    d,geoms,scale,mid=camera(parts,direction,w,h)
    # Per-pixel orthographic z-buffer; depth +toward camera.
    rgb=np.empty((h,w,3),np.float32);rgb[:]=np.array([103,117,137],np.float32)
    z=np.full((h,w),-np.inf,np.float32)
    light=norm(np.array([-0.5,-0.7,1.2]))
    opaque=[];clear=[];ntri=0;work_pixels=0
    def bounds(tr):
        x0=max(0,int(math.floor(tr[:,0].min())));x1=min(w-1,int(math.ceil(tr[:,0].max())))
        y0=max(0,int(math.floor(tr[:,1].min())));y1=min(h-1,int(math.ceil(tr[:,1].max())))
        return x0,x1,y0,y1
    for p,xyz,tri,center,proj in geoms:
        xy=(proj[:,:2]-mid)*scale
        xy[:,0]+=w/2;xy[:,1]=h/2-xy[:,1]
        points=np.column_stack((xy,proj[:,2]))
        world=xyz[tri];normal=np.cross(world[:,1]-world[:,0],world[:,2]-world[:,0]);length=np.linalg.norm(normal,axis=1)
        normal/=np.maximum(length,1e-12)[:,None]
        # Orient normals away from part centre to tolerate primitive winding.
        normal*=np.where(np.einsum("ij,ij->i",normal,world.mean(axis=1)-center)<0,-1,1)[:,None]
        front=(normal@d>1e-8)&(length>1e-12)
        base=np.array(p["color"],dtype=np.float64)*255
        brightness=(.54+.44*np.maximum(normal@light,0))
        if p["material"]=="Neon":brightness=np.maximum(brightness,.95)
        if p["material"]=="Metal":brightness+=.12*np.maximum(normal@norm(light+d),0)**12
        cols=np.clip(base[None,:]*brightness[:,None],0,255).astype(np.float32)
        for tr,col in zip(points[tri[front]],cols[front]):
            ntri+=1
            box=bounds(tr);x0,x1,y0,y1=box
            # This is the exact clipped rectangle visited by draw(), including
            # transparent layers and occluded triangles, not unique screen pixels.
            work_pixels+=max(0,x1-x0+1)*max(0,y1-y0+1)
            require(work_pixels<=MAX_RASTER_WORK_PIXELS,"projected raster work/overdraw budget exceeded")
            if p["transparency"]<=.001:opaque.append((tr,col,box))
            else:clear.append((float(tr[:,2].mean()),tr,col,box,1-p["transparency"]))
    def draw(tr,col,box,alpha=1.):
        x0,x1,y0,y1=box
        if x0>x1 or y0>y1:return
        a,b,c=tr;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-8:return
        yy,xx=np.ogrid[y0:y1+1,x0:x1+1];xx=xx+.5;yy=yy+.5
        u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
        v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den
        t=1-u-v
        dep=u*a[2]+v*b[2]+t*c[2]
        zv=z[y0:y1+1,x0:x1+1];rv=rgb[y0:y1+1,x0:x1+1]
        mask=(u>=-1e-6)&(v>=-1e-6)&(t>=-1e-6)&(dep>zv+1e-5)
        if alpha>=.999:
            zv[mask]=dep[mask];rv[mask]=col
        else:rv[mask]=rv[mask]*(1-alpha)+col*alpha
    for tr,col,box in opaque:draw(tr,col,box)
    # Approximate transparent ordering, depth-tested against opaque parts.
    for _,tr,col,box,a in sorted(clear,key=lambda x:x[0]):draw(tr,col,box,a)
    img=Image.fromarray(np.clip(rgb+.5,0,255).astype(np.uint8))
    if ss>1:img=img.resize((w//ss,h//ss),Image.Resampling.LANCZOS)
    return img,{"visibleParts":len(geoms),"rasterizedTriangles":ntri,"opaqueTriangles":len(opaque),"transparentTriangles":len(clear),"projectedWorkPixels":work_pixels,"projectedWorkLimitPixels":MAX_RASTER_WORK_PIXELS}

def fit_label(draw,options,font_name,max_size,min_size,box):
    """Draw the first text variant that fits at the largest legible size."""
    x,y,right,bottom=box
    for size in range(max_size,min_size-1,-1):
        try:font=ImageFont.truetype(font_name,size)
        except OSError:font=ImageFont.load_default(size=size)
        for text in options:
            left,top,r,b=draw.textbbox((0,0),text,font=font)
            tw,th=r-left,b-top
            if tw<=right-x and th<=bottom-y:
                draw.text((x-left,y-top),text,font=font,fill=(236,216,154) if font_name.endswith("Bold.ttf") else "white")
                return {"text":text,"bbox":[x,y,x+tw,y+th],"fontSize":size}
    raise ValueError("caption cannot fit within output canvas")

def annotate(img,doc,focus,selected):
    w,h=img.size;canvas=Image.new("RGB",(w,h+104),(16,22,32));canvas.paste(img,(0,73));d=ImageDraw.Draw(canvas)
    world=doc["name"].upper()
    title=world+" | ALL GENERATED PARTS" if focus=="all" else world+" | TIER 1 GEOMETRY"
    short_title="GENERATED STATIC PARTS" if focus=="all" else "TIER 1 | STATIC GEOMETRY"
    provenance="offline PRNG" if "offline" in doc["rng"] else "snapshot"
    scope="all generated parts" if focus=="all" else "room + walls + harbor subset"
    detail=f"{selected:,} selected parts · {scope} · seed {doc['seed']} ({provenance})"
    short_detail=f"{selected:,} parts | "+("offline seed " if provenance=="offline PRNG" else "seed ")+str(doc["seed"])
    footer=f"INDEPENDENT CPU PREVIEW | commit {doc['commit'][:7]} | NOT ROBLOX PIXELS"
    short_footer="CPU PREVIEW | NOT ROBLOX PIXELS"
    labels=[
        fit_label(d,[title,short_title],"DejaVuSans-Bold.ttf",25,11,(20,8,w-20,38)),
        fit_label(d,[detail,short_detail],"DejaVuSans.ttf",18,10,(20,42,w-20,65)),
        fit_label(d,[footer,short_footer],"DejaVuSans.ttf",18,10,(20,h+77,w-20,h+100))]
    require("NOT ROBLOX PIXELS" in labels[2]["text"],"required non-native disclaimer did not fit")
    return canvas,labels

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("snapshot",type=pathlib.Path);ap.add_argument("out",type=pathlib.Path)
    ap.add_argument("--focus",choices=["all","tier1"],default="all")
    ap.add_argument("--width",type=int,default=1200);ap.add_argument("--height",type=int,default=800);ap.add_argument("--ss",type=int,choices=[1,2],default=1)
    ap.add_argument("--expect-schema",choices=SCHEMAS,default=SCHEMAS[0])
    ap.add_argument("--expect-commit",required=True)
    ap.add_argument("--expect-sha256",required=True)
    ap.add_argument("--expect-rng",choices=RNGS,default=RNGS[0])
    args=ap.parse_args();st=time.monotonic()
    def timeout(_signum,_frame):raise TimeoutError("preview wall-clock deadline exceeded")
    signal.signal(signal.SIGALRM,timeout)
    signal.setitimer(signal.ITIMER_REAL,MAX_WALL_SECONDS)
    validate_dimensions(args.width,args.height,args.ss)
    memory_limit=set_memory_limit()
    require(args.out.suffix.lower()==".png","output must have .png extension")
    receipt=args.out.with_suffix(".receipt.json")
    require(not args.out.exists() and not receipt.exists(),"output or receipt already exists; use a fresh output path")
    with args.snapshot.open("rb") as f:raw=f.read(MAX_BYTES+1)
    j=validate(raw,args.expect_schema,args.expect_commit,args.expect_sha256,args.expect_rng)
    def tier1(p):return "/Geometry/T1_R" in p["path"] or ("/Geometry/MazeWalls/" in p["path"] and p["path"].endswith("_T1")) or "/Geometry/HarborPromenade/" in p["path"]
    selected=j["parts"] if args.focus=="all" else [p for p in j["parts"] if tier1(p)]
    require(bool(selected),"No geometry selected")
    img,stats=render(selected,args.width,args.height,args.ss,(1,-1,.65) if args.focus=="all" else (.7,-.6,1.8))
    elapsed=time.monotonic()-st
    w,h=img.size;canvas,labels=annotate(img,j,args.focus,len(selected))
    buffer=io.BytesIO();canvas.save(buffer,format="PNG");png=buffer.getvalue()
    result={"schema":"minimal-static-preview-v5","status":"rendered-approximation","sourceProvenance":j["provenance"],"commit":j.get("commit"),"seed":j.get("seed"),"sourceSchema":j.get("schema"),
        "sourceSha256":hashlib.sha256(raw).hexdigest(),"sourceRng":j.get("rng"),"focus":args.focus,"selectedParts":len(selected),
        "viewportWidth":w,"viewportHeight":h,"pngWidth":canvas.width,"pngHeight":canvas.height,"labels":labels,"supersampling":args.ss,**stats,"renderSeconds":round(elapsed,3),"totalSeconds":round(time.monotonic()-st,3),
        "peakRSSMiB":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),"addressSpaceLimitMiB":round(memory_limit/2**20,1),"wallDeadlineSeconds":MAX_WALL_SECONDS,"pngBytes":len(png),"pngSha256":hashlib.sha256(png).hexdigest(),"limitations":["independent software renderer, not Roblox pixels","anchored static parts only; no client/UI/gameplay/assets","shim allowlisted nongeometry properties are not simulated","flat material and approximate transparency"]}
    signal.setitimer(signal.ITIMER_REAL,0)
    # Exclusive creation prevents stale images; remove only our own incomplete files.
    created=[]
    try:
        with args.out.open("xb") as f:created.append(args.out);f.write(png)
        with receipt.open("x") as f:created.append(receipt);json.dump(result,f,indent=2)
    except (OSError,ValueError,MemoryError):
        for path in created:path.unlink(missing_ok=True)
        raise
    print(json.dumps(result))
if __name__=="__main__":
    try:main()
    except (ValueError,OSError,OverflowError,MemoryError) as exc:
        print("preview rejected: "+str(exc),file=sys.stderr);sys.exit(2)
    finally:signal.setitimer(signal.ITIMER_REAL,0)
