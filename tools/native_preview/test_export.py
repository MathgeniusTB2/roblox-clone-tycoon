import contextlib,hashlib,json,os,pathlib,subprocess,sys,tempfile,time,unittest,zlib
from unittest.mock import patch
import export
def fixture_env(home):
 return {"PATH":"/usr/bin:/bin","HOME":str(home),"GIT_CONFIG_GLOBAL":"/dev/null","GIT_CONFIG_NOSYSTEM":"1","GIT_TERMINAL_PROMPT":"0","GIT_ALLOW_PROTOCOL":"","GIT_PROTOCOL_FROM_USER":"0","LC_ALL":"C.UTF-8"}
@contextlib.contextmanager
def repository(fmt):
 with tempfile.TemporaryDirectory() as temp:
  repo=pathlib.Path(temp);env=fixture_env(repo)
  exe=os.environ.get("PREVIEW_TEST_GIT","git")
  if exe!="git" and export.file_sha(pathlib.Path(exe))!=os.environ.get("PREVIEW_TEST_GIT_SHA256"):raise ValueError("test Git checksum mismatch")
  def run(cmd,timeout=10,cwd=None):
   if cmd[0]=="git":cmd=[exe,*cmd[1:]]
   return subprocess.run(cmd,cwd=cwd or repo,env=env,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout).stdout
  def git(*args,input=None):
   if input is not None:return subprocess.run([exe,*args],cwd=repo,env=env,input=input,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10).stdout
   return run(["git",*args])
  git("init","-q","--object-format="+fmt);git("config","user.email","fixture@example.invalid");git("config","user.name","Fixture")
  original={}
  for name,path in export.FILES.items():
   target=repo/path;target.parent.mkdir(parents=True,exist_ok=True)
   original[name]=b"return { name = 'Amber' }" if name=="GameConfig.luau" else b"-- original generator"
   target.write_bytes(original[name])
  git("add",".");git("commit","-qm","original");commit=git("rev-parse","HEAD").decode().strip()
  yield repo,env,run,git,commit,original

@contextlib.contextmanager
def corrupt_object(repo,git,commit,kind):
 path=export.FILES["GameConfig.luau"]
 blob=git("rev-parse",commit+":"+path).decode().strip()
 if kind=="blob":
  oid=blob;original=git("cat-file",kind,oid);bad=original.replace(b"Amber",b"Purple")
 elif kind=="commit":
  oid=commit;original=git("cat-file",kind,oid);bad=original.replace(b"original",b"changed")
 else:
  # Corrupt a nested selected tree, not just root; keep a well-formed raw tree.
  oid=git("rev-parse",commit+":src/ReplicatedStorage/Shared").decode().strip()
  original=git("cat-file",kind,oid)
  replacement=git("hash-object","-w","--stdin",input=b"return { name = 'Purple' }").decode().strip()
  bad=original.replace(bytes.fromhex(blob),bytes.fromhex(replacement))
 assert original!=bad
 object_path=repo/".git"/"objects"/oid[:2]/oid[2:]
 saved=object_path.read_bytes();mode=object_path.stat().st_mode&0o777
 # This is a freshly created disposable fixture; Git stores loose objects read-only.
 object_path.chmod(mode|0o200)
 try:
  object_path.write_bytes(zlib.compress(kind.encode()+b" "+str(len(bad)).encode()+b"\0"+bad))
  yield oid,bad
 finally:
  object_path.write_bytes(saved);object_path.chmod(mode)

class ExactGit(unittest.TestCase):
 def test_clean_sha1_and_sha256(self):
  for fmt in ("sha1","sha256"):
   with self.subTest(fmt=fmt),repository(fmt) as (repo,env,run,git,commit,original):
    blobs,proof=export.git_source(repo,commit,run);self.assertEqual(blobs,original)
    self.assertEqual(proof["objectFormat"],fmt)
    self.assertEqual(proof["rootTree"],git("rev-parse",commit+"^{tree}").decode().strip())
    for name,path in export.FILES.items():
     self.assertEqual(proof["blobOids"][name],git("rev-parse",commit+":"+path).decode().strip())
     self.assertEqual(len(proof["treePaths"][name]),len(path.split("/")))
 def test_blob_and_commit_replace_refs(self):
  with repository("sha1") as (repo,env,run,git,commit,original):
   path=export.FILES["WorldGenerator.server.luau"]
   orig_blob=git("rev-parse",commit+":"+path).decode().strip()
   alt=b"altered blob";alt_blob=git("hash-object","-w","--stdin",input=alt).decode().strip()
   git("replace",orig_blob,alt_blob)
   self.assertEqual(git("cat-file","blob",commit+":"+path),alt)
   self.assertEqual(export.git_source(repo,commit,run)[0],original)
   (repo/path).write_bytes(b"altered commit");git("add",".");git("commit","-qm","altered")
   new_commit=git("rev-parse","HEAD").decode().strip();git("replace",commit,new_commit)
   self.assertEqual(git("cat-file","blob",commit+":"+path),b"altered commit")
   self.assertEqual(export.git_source(repo,commit,run)[0],original)
 def test_valid_zlib_wrong_oid_commit_tree_blob(self):
  for fmt in ("sha1","sha256"):
   with repository(fmt) as (repo,env,run,git,commit,original):
    for kind in ("commit","tree","blob"):
     with self.subTest(fmt=fmt,kind=kind),corrupt_object(repo,git,commit,kind) as (oid,bad):
      # Reproduce Git's ordinary cat-file accepting substituted, valid zlib bytes.
      self.assertEqual(git("cat-file",kind,oid),bad)
      with self.assertRaisesRegex(ValueError,"Git "+kind+" object hash mismatch"):
       export.git_source(repo,commit,run)
    self.assertEqual(export.git_source(repo,commit,run)[0],original)
 def test_alternates_and_missing_objects_fail_closed(self):
  with repository("sha1") as (repo,env,run,git,commit,original):
   alternates=repo/".git"/"objects"/"info"/"alternates";alternates.touch()
   with self.assertRaisesRegex(ValueError,"alternate Git repository"):export.git_source(repo,commit,run)
   alternates.unlink()
   oid=git("rev-parse",commit+":"+export.FILES["GameConfig.luau"]).decode().strip()
   (repo/".git"/"objects"/oid[:2]/oid[2:]).unlink()
   with self.assertRaises((ValueError,subprocess.CalledProcessError)):export.git_source(repo,commit,run)
 def test_partial_shallow_promisor_and_includes_fail_closed(self):
  with repository("sha1") as (repo,env,run,git,commit,original):
   config=repo/".git/config";saved=config.read_bytes()
   for suffix in (b'\n[remote "origin"]\n promisor = true\n',b'\n[remote "origin"]\n partialclonefilter = blob:none\n',b'\n[extensions]\n partialClone = origin\n',b'\n[include]\n path = /nonexistent\n',b'\n[core]\n hooksPath = /nonexistent\n'):
    with self.subTest(suffix=suffix):
     config.write_bytes(saved+suffix)
     try:
      with self.assertRaisesRegex(ValueError,"unsupported Git local configuration key"):export.git_source(repo,commit,run)
     finally:config.write_bytes(saved)
   for path in (repo/".git/shallow",repo/".git/objects/pack/fake.promisor"):
    path.touch()
    try:
     with self.assertRaisesRegex(ValueError,"shallow|promisor"):export.git_source(repo,commit,run)
    finally:path.unlink()
   # A local protocol is enough to test transport denial; never contact network.
   exe=os.environ.get("PREVIEW_TEST_GIT","git")
   r=subprocess.run([exe,"-c","protocol.file.allow=always","ls-remote",repo.as_uri()],env=env,capture_output=True,text=True,timeout=3)
   self.assertNotEqual(r.returncode,0);self.assertIn("not allowed",r.stderr)
 def test_selected_work_budgets(self):
  with repository("sha1") as (repo,env,run,git,commit,original):
   for attr,pattern in [("MAX_GIT_OBJECT_BYTES","byte limit"),("MAX_GIT_TOTAL_BYTES","byte limit"),("MAX_GIT_OBJECTS","count limit"),("MAX_GIT_TREE_ENTRIES","entry limit")]:
    with self.subTest(attr=attr),patch.object(export,attr,0),self.assertRaisesRegex(ValueError,pattern):
     export.git_source(repo,commit,run)
   with patch.object(export,"MAX_GIT_SECONDS",0),self.assertRaisesRegex(TimeoutError,"deadline"):
    export.git_source(repo,commit,run)

class ChecksumBoundary(unittest.TestCase):
 def test_regular_pinned_copy(self):
  with tempfile.TemporaryDirectory() as temp:
   t=pathlib.Path(temp);binary=t/"source";staged=t/"staged"
   data=b"example executable bytes";binary.write_bytes(data);binary.chmod(0o700)
   self.assertEqual(export.file_sha(binary,staged),hashlib.sha256(data).hexdigest())
   self.assertEqual(staged.read_bytes(),data)
 def test_nonregular_and_sparse_oversize_no_copy(self):
  with tempfile.TemporaryDirectory() as temp:
   t=pathlib.Path(temp);target=t/"copy"
   fifo=t/"fifo";os.mkfifo(fifo)
   regular=t/"file";regular.write_bytes(b"test")
   symlink=t/"link";symlink.symlink_to(regular)
   sparse=t/"oversize";sparse.touch();os.truncate(sparse,4*1024**3)
   for bad in [t,fifo,symlink,sparse]:
    with self.subTest(path=bad.name):
     start=time.monotonic()
     with self.assertRaises((ValueError,OSError)):export.file_sha(bad,target)
     self.assertLess(time.monotonic()-start,2)
     self.assertFalse(target.exists())
   # Verify the production CLI fails before running Lune/Git and emits no snapshot.
   out=t/"snapshot.json"
   r=subprocess.run([sys.executable,str(pathlib.Path(export.__file__)),"--repo",str(t/"absent"),"--commit","a"*40,"--lune",str(sparse),"--lune-sha256","b"*64,"--out",str(out)],capture_output=True,text=True,timeout=3)
   self.assertEqual(r.returncode,2,r.stderr);self.assertIn("byte-size limit",r.stderr);self.assertFalse(out.exists())
 def test_checksum_wall_deadline(self):
  with tempfile.TemporaryDirectory() as temp:
   p=pathlib.Path(temp)/"source";p.write_bytes(b"test");p.chmod(0o700)
   with patch.object(export,"MAX_LUNE_HASH_SECONDS",.01),patch.object(export.os,"fstat",side_effect=lambda *args:time.sleep(.2)):
    with self.assertRaisesRegex(TimeoutError,"checksum wall-clock deadline"):export.file_sha(p)

@unittest.skipUnless(os.environ.get("PREVIEW_TEST_LUNE"),"set PREVIEW_TEST_LUNE and PREVIEW_TEST_LUNE_SHA256 for pinned native shim tests")
class Shim(unittest.TestCase):
 def test_cli_corrupt_selected_objects_produce_no_snapshot(self):
  lune=pathlib.Path(os.environ["PREVIEW_TEST_LUNE"]).resolve()
  expected=os.environ.get("PREVIEW_TEST_LUNE_SHA256","")
  self.assertEqual(export.file_sha(lune),expected)
  for fmt in ("sha1","sha256"):
   with repository(fmt) as (repo,env,run,git,commit,original):
    for kind in ("commit","tree","blob"):
     with self.subTest(fmt=fmt,kind=kind),corrupt_object(repo,git,commit,kind):
      output=repo/"snapshot.json"
      cmd=[sys.executable,str(pathlib.Path(export.__file__)),"--repo",str(repo),"--commit",commit,"--lune",str(lune),"--lune-sha256",expected,"--out",str(output)]
      if os.environ.get("PREVIEW_TEST_GIT"):cmd.extend(["--git",os.environ["PREVIEW_TEST_GIT"],"--git-sha256",os.environ["PREVIEW_TEST_GIT_SHA256"]])
      r=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=12)
      self.assertEqual(r.returncode,2,r.stderr);self.assertIn("Git "+kind+" object hash mismatch",r.stderr)
      self.assertFalse(output.exists())
 def test_unknown_property_read_write_and_class_rejected(self):
  lune=pathlib.Path(os.environ["PREVIEW_TEST_LUNE"]).resolve()
  expected=os.environ.get("PREVIEW_TEST_LUNE_SHA256","")
  self.assertEqual(export.file_sha(lune),expected,"test Lune must be explicitly checksum-pinned")
  cases=[('local p=Instance.new("Part"); p.FakeProperty=123',"Unsupported offline property write"),
         ('local p=Instance.new("Part"); print(p.FakeProperty)',"Unsupported or unset offline property read"),
         ('Instance.new("MeshPart")',"Unsupported offline instance class"),
         ('local p=Instance.new("Part"); p:FireClient(nil)',"RemoteEvent method")]
  for code,expected_error in cases:
   with self.subTest(code=code),tempfile.TemporaryDirectory() as temp:
    t=pathlib.Path(temp);env=fixture_env(t)
    (t/"WorldGenerator.server.luau").write_text(code)
    (t/"GameConfig.luau").write_text("return { WORLD_GEN = { ROTATION_SECONDS=600 } }")
    (t/"provenance.json").write_text(json.dumps({"kind":"offline-worldgenerator-lune","shimProfile":export.SHIM_PROFILE,"scope":"generated-static-anchored-parts-only","commit":"a"*40,"seed":42}))
    (t/"export_world.luau").write_bytes(pathlib.Path(export.__file__).with_name("export_world.luau").read_bytes())
    r=subprocess.run([str(lune),"run","export_world.luau"],cwd=t,env=env,capture_output=True,text=True,timeout=5)
    self.assertNotEqual(r.returncode,0);self.assertIn(expected_error,r.stdout+r.stderr)
    self.assertFalse((t/"snapshot.json").exists())
if __name__=="__main__":unittest.main()
