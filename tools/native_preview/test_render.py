import copy, hashlib, json, pathlib, signal, subprocess, sys, tempfile, time, unittest
from PIL import Image
from unittest.mock import patch
import numpy as np
import render

COMMIT="a"*40
RNG=render.RNGS[0]
def part(position=None,color=None,shape="Block"):
 p=position or [0.,0.,0.]
 return {"class":"Part","path":"CloneWorld/ActiveTower/Geometry/T1_R1/P","position":p,"cframe":[*p,1,0,0,0,1,0,0,0,1],"size":[2,2,2],"color":color or [1,0,0],"transparency":0,"material":"SmoothPlastic","shape":shape}
def proof(fmt="sha1"):
 n=40 if fmt=="sha1" else 64
 root="d"*n;src="e"*n
 return {"objectFormat":fmt,"rootTree":root,"treePaths":{"WorldGenerator.server.luau":[root,src,"f"*n],"GameConfig.luau":[root,src,"1"*n,"2"*n]},"blobOids":{"WorldGenerator.server.luau":"3"*n,"GameConfig.luau":"4"*n}}
def fixture(fmt="sha1"):
 commit="a"*(40 if fmt=="sha1" else 64)
 return {"schema":render.SCHEMAS[0],"commit":commit,"rng":RNG,"seed":42,"name":"Fixture","provenance":{"kind":"offline-worldgenerator-lune","shimProfile":render.SHIM_PROFILE,"scope":"generated-static-anchored-parts-only","commit":commit,"seed":42,"luneVersion":"0.11.2","luneSha256":"a"*64,"sourceSha256":{"WorldGenerator.server.luau":"b"*64,"GameConfig.luau":"c"*64},"gitProof":proof(fmt)},"parts":[part()],"totalParts":1,"rooms":[{"id":"T1_R1","tier":1,"name":"Fixture Room","center":[0,0,0],"halfW":4,"halfD":4}],"roomCount":1}
class Validation(unittest.TestCase):
 def validate(self,j,**kw):
  raw=json.dumps(j).encode()
  return render.validate(raw,kw.get("schema",render.SCHEMAS[0]),kw.get("commit",COMMIT),kw.get("hash",hashlib.sha256(raw).hexdigest()),kw.get("rng",RNG))
 def test_valid(self):self.assertEqual(self.validate(fixture()),fixture())
 def test_legacy_rejected(self):
  for schema in ("tycoon-offline-geometry-v1","tycoon-offline-geometry-v2","tycoon-offline-geometry-v3"):
   j=fixture();j["schema"]=schema
   with self.assertRaisesRegex(ValueError,"schema"):self.validate(j)
 def test_sha256_commit_proof(self):
  j=fixture("sha256");self.assertEqual(self.validate(j,commit="a"*64),j)
  j["provenance"]["gitProof"]["objectFormat"]="sha1"
  with self.assertRaisesRegex(ValueError,"format mismatch"):self.validate(j,commit="a"*64)
 def test_git_proof_integrity_metadata(self):
  for mode in ("missing","depth","duplicate","wrongroot","sharedsrc","blobwidth"):
   j=fixture();p=j["provenance"]["gitProof"]
   if mode=="missing":del j["provenance"]["gitProof"]
   elif mode=="depth":p["treePaths"]["GameConfig.luau"].pop()
   elif mode=="duplicate":p["treePaths"]["GameConfig.luau"][2]=p["rootTree"]
   elif mode=="wrongroot":p["treePaths"]["GameConfig.luau"][0]="9"*40
   elif mode=="sharedsrc":p["treePaths"]["GameConfig.luau"][1]="8"*40
   else:p["blobOids"]["GameConfig.luau"]="9"*64
   with self.subTest(mode=mode),self.assertRaisesRegex(ValueError,"Git proof|source provenance"):self.validate(j)
 def test_wrong_commit(self):
  with self.assertRaisesRegex(ValueError,"commit mismatch"):self.validate(fixture(),commit="b"*40)
 def test_wrong_hash(self):
  with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):self.validate(fixture(),hash="0"*64)
 def test_wrong_rng(self):
  with self.assertRaisesRegex(ValueError,"RNG"):self.validate(fixture(),rng=render.RNGS[1])
 def test_wrong_provenance(self):
  j=fixture();j["provenance"]["luneVersion"]="0.0.0"
  with self.assertRaisesRegex(ValueError,"Lune provenance"):self.validate(j)
 def test_source_hashes(self):
  j=fixture();j["provenance"]["sourceSha256"]={}
  with self.assertRaisesRegex(ValueError,"source file hashes"):self.validate(j)
 def test_unexpected_provenance_fields(self):
  j=fixture();j["provenance"]["extra"]="invalid"
  with self.assertRaisesRegex(ValueError,"source provenance"):self.validate(j)
 def test_seed(self):
  j=fixture();j["provenance"]["seed"]=43
  with self.assertRaisesRegex(ValueError,"seed mismatch"):self.validate(j)
 def test_floating_seed_rejected(self):
  for key in ("top","provenance"):
   j=fixture();target=j if key=="top" else j["provenance"];target["seed"]=42.0
   with self.subTest(key=key),self.assertRaisesRegex(ValueError,"seed"):
    self.validate(j)
 def test_rooms(self):
  for invalid in [None,{"tier":1}]:
   j=fixture();j["rooms"]=[invalid]
   with self.subTest(invalid=invalid),self.assertRaisesRegex(ValueError,"room"):
    self.validate(j)
  for field,value in [("tier",1.0),("tier",0),("id","T2_R1"),("name",None),("center",[0,0]),("center",[0,0,100001]),("halfW",0),("halfD",-1)]:
   j=fixture();j["rooms"][0][field]=value
   with self.subTest(field=field,value=value),self.assertRaisesRegex(ValueError,"room"):
    self.validate(j)
  j=fixture();j["rooms"].append(copy.deepcopy(j["rooms"][0]));j["roomCount"]=2
  with self.assertRaisesRegex(ValueError,"duplicate"):self.validate(j)
 def test_wrong_shim_scope(self):
  j=fixture();j["provenance"]["scope"]="engine-rendered"
  with self.assertRaisesRegex(ValueError,"scope"):
   self.validate(j)
 def test_invalid_json(self):
  for raw in [b'not json',b'{"x":1,"x":2}',b'{"x": NaN}',b'{"x":Infinity}']:
   with self.subTest(raw=raw),self.assertRaisesRegex(ValueError,"invalid snapshot JSON"):
    render.validate(raw,render.SCHEMAS[0],COMMIT,hashlib.sha256(raw).hexdigest(),RNG)
 def test_nonfinite_values(self):
  j=fixture();j["parts"][0]["size"][0]=float("inf")
  with self.assertRaisesRegex(ValueError,"nonfinite"):self.validate(j)
 def test_fields(self):
  cases=[("size",[0,1,1],"size"),("color",[2,0,1],"color"),("transparency",-1,"transparency"),("shape","MeshPart","unsupported shapes"),("shape",{},"unsupported shapes"),("position",[2,0,0],"position/CFrame mismatch"),("cframe",[0,0,0,2,0,0,0,1,0,0,0,1],"rotation"),("cframe",[0,0,0,-1,0,0,0,1,0,0,0,1],"orthonormal"),("color",[True,0,1],"color"),("path",None,"path"),("path","other/P","outside expected"),("class","MeshPart","unsupported part class")]
  for field,value,err in cases:
   j=fixture();j["parts"][0][field]=value
   with self.subTest(field=field,value=value),self.assertRaisesRegex(ValueError,err):self.validate(j)
 def test_counts(self):
  j=fixture();j["totalParts"]=2
  with self.assertRaisesRegex(ValueError,"part count"):self.validate(j)
 def test_all_invisible(self):
  j=fixture();j["parts"][0]["transparency"]=1
  with self.assertRaisesRegex(ValueError,"no visible"):self.validate(j)
 def test_budgets(self):
  with patch.object(render,"MAX_BYTES",1),self.assertRaisesRegex(ValueError,"byte|MiB"):self.validate(fixture())
  with patch.object(render,"MAX_PARTS",0),self.assertRaisesRegex(ValueError,"parts must"):self.validate(fixture())
  with patch.object(render,"MAX_TRIANGLES",1),self.assertRaisesRegex(ValueError,"triangle budget"):self.validate(fixture())
  for w,h,ss in [(300,800,1),(1200,800,3),(2048,2048,2),(3000,800,1)]:
   with self.subTest(w=w,h=h,ss=ss),self.assertRaises(ValueError):render.validate_dimensions(w,h,ss)
 def test_zbuffer_order(self):
  direction=np.array([1.,-1.,.65]);direction/=np.linalg.norm(direction)
  a=part([0.,0.,0.],[1,0,0]);b=part((direction*4).tolist(),[0,0,1])
  one,_=render.render([a,b],320,240,1,direction)
  two,_=render.render([b,a],320,240,1,direction)
  self.assertEqual(one.tobytes(),two.tobytes())
  self.assertGreater(one.getpixel((160,120))[2],one.getpixel((160,120))[0])
 def test_overdraw_budget(self):
  # Original independent repro: 200 overlapping 2x2x2 boxes at 1800x1800.
  # It should fail before raster work, at a deterministic budget, not a timeout.
  with tempfile.TemporaryDirectory() as temp:
   temp=pathlib.Path(temp);j=fixture();j["parts"]=[part() for _ in range(200)];j["totalParts"]=200;raw=json.dumps(j).encode()
   src=temp/"in.json";src.write_bytes(raw);out=temp/"preview.png"
   start=time.monotonic()
   res=subprocess.run([sys.executable,str(pathlib.Path(render.__file__)),str(src),str(out),"--width","1800","--height","1800","--expect-commit",COMMIT,"--expect-sha256",hashlib.sha256(raw).hexdigest()],capture_output=True,text=True,timeout=5)
   self.assertEqual(res.returncode,2,res.stderr);self.assertIn("overdraw budget",res.stderr)
   self.assertFalse(out.exists());self.assertFalse(out.with_suffix(".receipt.json").exists())
   self.assertLess(time.monotonic()-start,5)
 def test_wall_deadline_no_outputs(self):
  with tempfile.TemporaryDirectory() as temp:
   temp=pathlib.Path(temp);raw=json.dumps(fixture()).encode()
   src=temp/"in.json";src.write_bytes(raw);out=temp/"preview.png"
   argv=["render.py",str(src),str(out),"--expect-commit",COMMIT,"--expect-sha256",hashlib.sha256(raw).hexdigest()]
   old_handler=signal.getsignal(signal.SIGALRM)
   try:
    with patch.object(render,"MAX_WALL_SECONDS",.01),patch.object(render,"set_memory_limit",return_value=render.MAX_ADDRESS_SPACE),patch.object(render,"validate",side_effect=lambda *args: time.sleep(.2)),patch.object(sys,"argv",argv):
     with self.assertRaisesRegex(TimeoutError,"wall-clock deadline"):render.main()
   finally:
    signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,old_handler)
   self.assertFalse(out.exists());self.assertFalse(out.with_suffix(".receipt.json").exists())
 def test_fitted_receipt_labels_at_review_widths(self):
  for width,height,focus in [(320,240,"all"),(600,400,"tier1"),(1800,500,"all")]:
   with self.subTest(width=width),tempfile.TemporaryDirectory() as temp:
    temp=pathlib.Path(temp);raw=json.dumps(fixture()).encode()
    src=temp/"in.json";src.write_bytes(raw);out=temp/"preview.png"
    res=subprocess.run([sys.executable,str(pathlib.Path(render.__file__)),str(src),str(out),"--width",str(width),"--height",str(height),"--ss","2","--focus",focus,"--expect-commit",COMMIT,"--expect-sha256",hashlib.sha256(raw).hexdigest()],capture_output=True,text=True,timeout=10)
    self.assertEqual(res.returncode,0,res.stderr)
    receipt=json.loads(out.with_suffix(".receipt.json").read_bytes())
    self.assertEqual((receipt["viewportWidth"],receipt["viewportHeight"]),(width,height))
    self.assertEqual(receipt["supersampling"],2)
    self.assertEqual((receipt["pngWidth"],receipt["pngHeight"]),(width,height+104))
    self.assertEqual(receipt["pngSha256"],hashlib.sha256(out.read_bytes()).hexdigest())
    self.assertGreater(receipt["projectedWorkPixels"],0)
    self.assertIn("NOT ROBLOX PIXELS",receipt["labels"][2]["text"])
    self.assertIn("offline",receipt["labels"][1]["text"])
    self.assertNotIn("SUNLIT BASIN",receipt["labels"][0]["text"])
    if focus=="tier1":self.assertIn("TIER 1",receipt["labels"][0]["text"])
    with Image.open(out) as im:
     self.assertEqual((receipt["pngWidth"],receipt["pngHeight"]),im.size)
     for label in receipt["labels"]:
      x,y,r,b=label["bbox"]
      self.assertTrue(20<=x<r<=width-20 and 0<=y<b<=height+104,label)
      colors=im.crop((x,y,r,b)).getcolors(maxcolors=width*(height+104))
      self.assertTrue(colors and len(colors)>1,"label must have visible rendered glyphs")
    self.assertGreaterEqual(receipt["labels"][2]["fontSize"],10)
 def test_long_title_fallback(self):
  j=fixture();j["name"]="W"*160
  im,labels=render.annotate(Image.new("RGB",(320,240)),j,"tier1",1)
  self.assertIn("TIER 1",labels[0]["text"]);self.assertIn("NOT ROBLOX PIXELS",labels[2]["text"])
  self.assertLessEqual(labels[2]["bbox"][2],im.width-20)
 def test_rejected_cli_no_outputs(self):
  with tempfile.TemporaryDirectory() as temp:
   temp=pathlib.Path(temp);j=fixture();j["parts"][0]["shape"]="MeshPart";raw=json.dumps(j).encode()
   src=temp/"in.json";src.write_bytes(raw);out=temp/"preview.png"
   res=subprocess.run([sys.executable,str(pathlib.Path(render.__file__)) ,str(src),str(out),"--expect-commit",COMMIT,"--expect-sha256",hashlib.sha256(raw).hexdigest()],capture_output=True,text=True)
   self.assertEqual(res.returncode,2,res.stderr);self.assertIn("unsupported shapes",res.stderr)
   self.assertFalse(out.exists());self.assertFalse(out.with_suffix(".receipt.json").exists())
if __name__=="__main__":unittest.main()
