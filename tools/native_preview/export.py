#!/usr/bin/env python3
"""Export reviewed, exact committed WorldGenerator code through a local Lune-only shim. Not a security sandbox: run only trusted source in a credential-free worker."""
import argparse,contextlib,hashlib,json,os,pathlib,re,resource,signal,stat,subprocess,sys,tempfile,time
COMMIT=re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
SHA=re.compile(r"[0-9a-f]{64}")
VERSION="0.11.2"
INPUT_SCHEMA="tycoon-offline-geometry-v4"
SHIM_PROFILE="static-part-property-allowlist-v2"
MAX_LUNE_BYTES=64*1024*1024
MAX_LUNE_HASH_SECONDS=5
LUNE_HASH_CHUNK=1024*1024
MAX_GIT_OBJECT_BYTES=2*1024*1024
MAX_GIT_TOTAL_BYTES=12*1024*1024
MAX_GIT_OBJECTS=20
MAX_GIT_TREE_ENTRIES=20_000
MAX_GIT_SECONDS=10
MAX_GIT_CONFIG_BYTES=64*1024
MAX_PACK_ENTRIES=4096
FILES={"WorldGenerator.server.luau":"src/ServerScriptService/WorldGenerator.server.luau","GameConfig.luau":"src/ReplicatedStorage/Shared/GameConfig.luau"}
def sha(blob):return hashlib.sha256(blob).hexdigest()
def file_sha(path,copy_to=None):
 """Hash a bounded regular executable, optionally staging the exact bytes safely."""
 started=time.monotonic()
 def timeout(_sig,_frame):raise TimeoutError("Lune checksum wall-clock deadline exceeded")
 prev_handler=signal.getsignal(signal.SIGALRM)
 signal.signal(signal.SIGALRM,timeout)
 prev_timer=signal.setitimer(signal.ITIMER_REAL,MAX_LUNE_HASH_SECONDS)
 try:
  # NONBLOCK prevents a FIFO open from hanging. NOFOLLOW rejects symlink
  # substitution; fstat checks the opened object, not a racy path lookup.
  fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
  with os.fdopen(fd,"rb") as f:
   before=os.fstat(f.fileno())
   if not stat.S_ISREG(before.st_mode):raise ValueError("Lune path must be a regular file")
   if not 0<before.st_size<=MAX_LUNE_BYTES:raise ValueError("Lune executable byte-size limit exceeded")
   if copy_to is not None and not before.st_mode&0o111:raise ValueError("Lune source must be executable")
   h=hashlib.sha256();count=0
   destination=copy_to.open("xb") if copy_to is not None else contextlib.nullcontext(None)
   with destination as out:
    # At most fstat size+1; reject growth before allocating or copying more.
    while count<=before.st_size:
     if time.monotonic()-started>=MAX_LUNE_HASH_SECONDS:raise TimeoutError("Lune checksum wall-clock deadline exceeded")
     blob=f.read(min(LUNE_HASH_CHUNK,before.st_size+1-count))
     if not blob:break
     count+=len(blob)
     if count>before.st_size:raise ValueError("Lune executable grew while hashing")
     h.update(blob)
     if out is not None:out.write(blob)
   after=os.fstat(f.fileno())
   if count!=before.st_size or (after.st_size,after.st_mtime_ns,after.st_ctime_ns)!=(before.st_size,before.st_mtime_ns,before.st_ctime_ns):
    raise ValueError("Lune executable changed while hashing")
   return h.hexdigest()
 finally:
  signal.setitimer(signal.ITIMER_REAL,0)
  signal.signal(signal.SIGALRM,prev_handler)
  if prev_timer[0]>0:
   signal.setitimer(signal.ITIMER_REAL,max(1e-6,prev_timer[0]-(time.monotonic()-started)),prev_timer[1])
def limit_process():
 for kind,cap in [(resource.RLIMIT_AS,768*1024*1024),(resource.RLIMIT_CPU,60),(resource.RLIMIT_FSIZE,16*1024*1024)]:
  soft,hard=resource.getrlimit(kind)
  n=min(cap,soft if soft>=0 else cap,hard if hard>=0 else cap)
  resource.setrlimit(kind,(n,hard))
def git_source(repo,commit,run):
 """Authenticate selected raw commit, traversed trees and exact blobs by Git OID."""
 deadline=time.monotonic()+MAX_GIT_SECONDS
 def git(*args):
  remaining=deadline-time.monotonic()
  if remaining<=0:raise TimeoutError("Git selected-object verification deadline exceeded")
  # No replace refs, object fetching, traversal outside the selected tree paths,
  # or implicit revision-to-path resolution of unverified object bytes.
  return run(["git","--no-replace-objects","-c","protocol.allow=never","-C",str(repo),*args],timeout=min(5,remaining))
 # Portable to Debian 12 Git 2.39: reject partial/shallow and external
 # object stores before any object lookup, and deny every transport in the
 # sanitized child environment. --no-lazy-fetch is unavailable on old Git.
 gitdir=repo/".git"
 def real_dir(path):
  try:return stat.S_ISDIR(path.lstat().st_mode)
  except FileNotFoundError:return False
 if not all(real_dir(x) for x in (gitdir,gitdir/"objects")):raise ValueError("standalone local Git checkout required")
 for name in ("commondir","gitdir","config.worktree","shallow","objects/info/alternates","objects/info/http-alternates"):
  if os.path.lexists(gitdir/name):raise ValueError("unsupported shallow/worktree/alternate Git repository: "+name)
 for name in ("objects/info","objects/pack"):
  d=gitdir/name
  if os.path.lexists(d) and not real_dir(d):raise ValueError("unsupported linked Git object directory")
 config=gitdir/"config";st=config.lstat()
 if not stat.S_ISREG(st.st_mode) or not 0<st.st_size<=MAX_GIT_CONFIG_BYTES:raise ValueError("invalid local Git config")
 # Parse only key names, explicitly no includes, and no repo discovery cwd.
 remaining=deadline-time.monotonic()
 if remaining<=0:raise TimeoutError("Git selected-object verification deadline exceeded")
 keys=run(["git","--no-replace-objects","-c","protocol.allow=never","config","--file",str(config),"--no-includes","--name-only","--null","--list"],cwd="/",timeout=min(5,remaining))
 for key in keys.decode("utf-8").lower().split("\0"):
  if key.startswith(("include.","includeif.","extensions.partialclone","extensions.worktreeconfig")) or (key.startswith("remote.") and key.endswith((".promisor",".partialclonefilter"))) or key in ("core.hookspath","core.fsmonitor","core.sshcommand","core.alternaterefscommand"):
   raise ValueError("unsupported Git local configuration key: "+key)
 pack=gitdir/"objects/pack"
 if pack.exists():
  with os.scandir(pack) as files:
   for i,f in enumerate(files):
    if i>=MAX_PACK_ENTRIES or time.monotonic()>=deadline:raise ValueError("Git pack inspection limit exceeded")
    if f.name.endswith(".promisor") or f.is_symlink():raise ValueError("unsupported Git promisor/linked pack")
 fmt=git("rev-parse","--show-object-format=storage").decode("ascii").strip()
 if fmt not in ("sha1","sha256"):raise ValueError("unsupported Git object format")
 oid_bytes=20 if fmt=="sha1" else 32
 def valid_oid(oid):return isinstance(oid,str) and bool(re.fullmatch("[0-9a-f]{"+str(oid_bytes*2)+"}",oid))
 if not valid_oid(commit):raise ValueError("commit length does not match Git object format")
 # Explicitly reject alternates rather than traversing another object store.
 # Missing selected objects in a partial clone fail locally (no lazy fetching).
 for name in ("alternates","http-alternates"):
  path=pathlib.Path(os.fsdecode(git("rev-parse","--path-format=absolute","--git-path","objects/info/"+name).rstrip(b"\n")))
  if not path.is_absolute() or os.path.lexists(path):raise ValueError("Git alternate object stores are unsupported")
 verified={};trees={};total=0
 def object_bytes(oid,kind):
  nonlocal total
  if not valid_oid(oid):raise ValueError("invalid "+kind+" object ID")
  if oid in verified:
   previous,data=verified[oid]
   if previous!=kind:raise ValueError("Git object type mismatch")
   return data
  if len(verified)>=MAX_GIT_OBJECTS:raise ValueError("Git selected-object count limit exceeded")
  actual=git("cat-file","-t",oid).decode("ascii").strip()
  if actual!=kind:raise ValueError("Git object type mismatch: expected "+kind)
  size=int(git("cat-file","-s",oid))
  if not 0<size<=MAX_GIT_OBJECT_BYTES or total+size>MAX_GIT_TOTAL_BYTES:raise ValueError("Git selected-object byte limit exceeded")
  data=git("cat-file",kind,oid)
  if len(data)!=size:raise ValueError("Git object size mismatch: "+kind)
  # Git IDs cover the raw type/size header and body, not a pretty-printed object.
  h=hashlib.new(fmt);h.update(kind.encode("ascii")+b" "+str(size).encode("ascii")+b"\0");h.update(data)
  if h.hexdigest()!=oid:raise ValueError("Git "+kind+" object hash mismatch: "+oid)
  total+=size;verified[oid]=(kind,data)
  return data
 raw_commit=object_bytes(commit,"commit")
 headers=raw_commit.split(b"\n\n",1)[0].split(b"\n")
 root_lines=[line[5:] for line in headers if line.startswith(b"tree ")]
 if len(root_lines)!=1 or not headers[0].startswith(b"tree "):raise ValueError("invalid Git commit tree header")
 root=root_lines[0].decode("ascii")
 if not valid_oid(root):raise ValueError("invalid Git root tree ID")
 def entries(oid):
  if oid in trees:return trees[oid]
  raw=object_bytes(oid,"tree");i=0;result={}
  while i<len(raw):
   if len(result)>=MAX_GIT_TREE_ENTRIES:raise ValueError("Git tree entry limit exceeded")
   if time.monotonic()>=deadline:raise TimeoutError("Git selected-object verification deadline exceeded")
   space=raw.find(b" ",i,min(i+8,len(raw)))
   if space<0:raise ValueError("invalid Git tree mode")
   end=raw.find(b"\0",space+1,min(space+1026,len(raw)))
   if end<0 or end+1+oid_bytes>len(raw):raise ValueError("invalid Git tree entry")
   mode=raw[i:space];name=raw[space+1:end];child=raw[end+1:end+1+oid_bytes].hex()
   if mode not in (b"40000",b"100644",b"100755",b"120000",b"160000") or not name or b"/" in name or name in (b".",b"..") or name in result:
    raise ValueError("malformed or duplicate Git tree entry")
   result[name]=(mode,child);i=end+1+oid_bytes
  trees[oid]=result
  return result
 blobs={};blob_oids={};tree_paths={}
 for name,path in FILES.items():
  current=root;chain=[];components=path.split("/")
  for idx,component in enumerate(components):
   chain.append(current)
   entry=entries(current).get(component.encode("ascii"))
   if entry is None:raise ValueError("selected source path missing from verified Git tree: "+path)
   mode,child=entry
   if idx<len(components)-1:
    if mode!=b"40000":raise ValueError("selected source ancestor is not a Git tree: "+path)
    current=child
   else:
    if mode not in (b"100644",b"100755"):raise ValueError("selected source is not a regular Git blob: "+path)
    blobs[name]=object_bytes(child,"blob");blob_oids[name]=child;tree_paths[name]=chain
 proof={"objectFormat":fmt,"rootTree":root,"treePaths":tree_paths,"blobOids":blob_oids}
 return blobs,proof
def main():
 p=argparse.ArgumentParser();p.add_argument("--repo",type=pathlib.Path,required=True);p.add_argument("--git",type=pathlib.Path,default=pathlib.Path("/usr/bin/git"));p.add_argument("--git-sha256");p.add_argument("--commit",required=True);p.add_argument("--lune",type=pathlib.Path,required=True);p.add_argument("--lune-sha256",required=True);p.add_argument("--seed",type=int,default=42);p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args()
 if not COMMIT.fullmatch(a.commit) or not SHA.fullmatch(a.lune_sha256):raise ValueError("full commit and trusted Lune SHA-256 required")
 if not 1<=a.seed<=2147483646:raise ValueError("seed outside supported range")
 if a.out.suffix!=".json" or a.out.exists():raise ValueError("new .json output required")
 source_lune=a.lune.absolute();repo=a.repo.resolve()
 if a.git!=pathlib.Path("/usr/bin/git") and not (a.git_sha256 and SHA.fullmatch(a.git_sha256)):raise ValueError("custom Git executable requires trusted SHA-256")
 with tempfile.TemporaryDirectory(prefix="apex-preview-export-") as temp:
  t=pathlib.Path(temp);env={"PATH":"/usr/bin:/bin","HOME":temp,"GIT_CONFIG_GLOBAL":"/dev/null","GIT_CONFIG_NOSYSTEM":"1","GIT_TERMINAL_PROMPT":"0","GIT_OPTIONAL_LOCKS":"0","GIT_NO_LAZY_FETCH":"1","GIT_NO_REPLACE_OBJECTS":"1","GIT_ALLOW_PROTOCOL":"","GIT_PROTOCOL_FROM_USER":"0","LC_ALL":"C.UTF-8"}
  # Execute only the private byte-for-byte copy that passed the trusted hash.
  lune=t/"lune"
  if file_sha(source_lune,lune)!=a.lune_sha256:raise ValueError("Lune binary SHA-256 mismatch")
  lune.chmod(0o700)
  git_exe=a.git
  if a.git_sha256:
   git_exe=t/"git"
   if file_sha(a.git.absolute(),git_exe)!=a.git_sha256:raise ValueError("Git binary SHA-256 mismatch")
   git_exe.chmod(0o700)
  def bounded_command():
   limit_process()
   soft,hard=resource.getrlimit(resource.RLIMIT_FSIZE)
   n=min(MAX_GIT_OBJECT_BYTES+1,soft if soft>=0 else MAX_GIT_OBJECT_BYTES+1,hard if hard>=0 else MAX_GIT_OBJECT_BYTES+1)
   resource.setrlimit(resource.RLIMIT_FSIZE,(n,hard))
  def run(cmd,cwd=None,timeout=20):
   if cmd[0]=="git":cmd=[str(git_exe),*cmd[1:]]
   # File-backed output plus child FSIZE bounds; stdout cannot inflate an
   # unbounded Python pipe even if the queried Git object header is corrupt.
   with tempfile.TemporaryFile(dir=t) as out,tempfile.TemporaryFile(dir=t) as err:
    result=subprocess.run(cmd,cwd=cwd,env=env,stdout=out,stderr=err,timeout=timeout,preexec_fn=bounded_command)
    if result.returncode:
     err.seek(0);raise ValueError("local command failed: "+err.read(3000).decode("utf-8","replace"))
    out.seek(0);data=out.read(MAX_GIT_OBJECT_BYTES+1)
    if len(data)>MAX_GIT_OBJECT_BYTES:raise ValueError("local command output byte limit exceeded")
    return data
  version=run([str(lune),"--version"]).decode().strip()
  if version!="lune "+VERSION:raise ValueError("Lune version mismatch: "+version)
  blobs,git_proof=git_source(repo,a.commit,run)
  hashes={}
  for name,blob in blobs.items():
   (t/name).write_bytes(blob);hashes[name]=sha(blob)
  metadata={"kind":"offline-worldgenerator-lune","shimProfile":SHIM_PROFILE,"scope":"generated-static-anchored-parts-only","commit":a.commit,"seed":a.seed,"sourceSha256":hashes,"gitProof":git_proof,"luneVersion":VERSION,"luneSha256":a.lune_sha256}
  (t/"provenance.json").write_text(json.dumps(metadata))
  (t/"export_world.luau").write_bytes(pathlib.Path(__file__).with_name("export_world.luau").read_bytes())
  with (t/"lune.log").open("wb") as log:
   result=subprocess.run([str(lune),"run","export_world.luau"],cwd=t,env=env,stdout=log,stderr=log,timeout=60,preexec_fn=limit_process)
  if result.returncode:
   with (t/"lune.log").open("rb") as log:log.seek(max(0,(t/"lune.log").stat().st_size-3000));tail=log.read().decode("utf-8","replace")
   raise ValueError("offline Lune failed (exit "+str(result.returncode)+"): "+tail)

  with (t/"snapshot.json").open("rb") as f:raw=f.read(16*1024*1024+1)
  if len(raw)>16*1024*1024:raise ValueError("export exceeded snapshot byte limit")
  j=json.loads(raw)
  if j.get("schema")!=INPUT_SCHEMA or j.get("provenance")!=metadata or type(j["provenance"].get("seed")) is not int or j.get("commit")!=a.commit or type(j.get("seed")) is not int or j.get("seed")!=a.seed or type(j.get("totalParts")) is not int or j.get("totalParts")!=len(j.get("parts",[])):raise ValueError("export metadata mismatch")
  with a.out.open("xb") as f:f.write(raw)
  print(json.dumps({"schema":j["schema"],"commit":a.commit,"seed":a.seed,"snapshotSha256":sha(raw),"totalParts":j["totalParts"],"roomCount":j["roomCount"]}))
if __name__=="__main__":
 try:main()
 except (ValueError,OSError,subprocess.SubprocessError) as e:
  print("export rejected: "+str(e),file=sys.stderr);sys.exit(2)
