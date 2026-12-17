"""Isolated npm install and seven independent probes of the coffee clip (one check, six renders)."""
import datetime,hashlib,json,os,platform,re,shutil,statistics,subprocess,tempfile,time
from pathlib import Path
import psutil

src = Path(__file__).resolve().parent
scratch = src.parents[2]/"runs"/"bench"
scratch.mkdir(exist_ok=True,parents=True)
root = Path(tempfile.mkdtemp(prefix="gm-",dir=scratch))
print(root,flush=True)
for f in ["input.html","package.json","package-lock.json"]:
    shutil.copy2(src/f,root/f)
os.chdir(root)
for key in ("NODE_PATH","NODE_OPTIONS"):
    os.environ.pop(key,None)
os.environ["TEMP"]=os.environ["TMP"]=str(root)
node = ["node","--no-global-search-paths"]
npm = shutil.which("npm.cmd") or shutil.which("npm")
gm = node+["node_modules/givemotion/src/cli.js"]
def run(*args):
    return subprocess.check_output(args,encoding="utf8").strip()
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
subprocess.run([npm,"ci","--ignore-scripts","--no-audit","--no-fund","--prefer-offline"],check=True)
package=Path(run(*node,"-p","require.resolve('givemotion/package.json')"))
if package.resolve() != (root/"node_modules/givemotion/package.json").resolve():
    raise RuntimeError("unexpected package source")
doctor=run(*gm,"doctor")
print(doctor.encode("ascii","replace").decode(),flush=True)
check=json.loads(run(*gm,"check","input.html","--json"))
if not check["ok"]: raise RuntimeError(check)
report=dict(
    utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    source_sha=sha("input.html"),lock_sha=sha("package-lock.json"),
    platform=platform.platform(),logical_cpu=psutil.cpu_count(),ram_bytes=psutil.virtual_memory().total,
    python=platform.python_version(),psutil=psutil.__version__,node=run("node","-v"),npm=run(npm,"--version"),
    chrome=re.search(r'Google Chrome for Testing [\d.]+',doctor)[0] if 'Google Chrome for Testing' in doctor else "check doctor output",
    ffmpeg=run("ffmpeg","-version").splitlines()[0],ffprobe=run("ffprobe","-version").splitlines()[0],
    gm=json.loads(package.read_text())["version"],installation=str(package.relative_to(root).as_posix()),
    check={k:check[k] for k in ("ok","errors","warnings")},runs=[])
for i,w in enumerate((1,2,2,1,1,2),1):
    d=root/f"{i}-w{w}"
    d.mkdir()
    shutil.copy2("input.html",d/"input.html")
    cmd=[*node,str(root/gm[-1]),"render","input.html","-o","out.mp4","--workers",str(w),"--no-cache","--no-hardware","--json"]
    with (d/"result.json").open("wb") as out:
        start=time.perf_counter()
        proc=psutil.Popen(cmd,cwd=d,stdout=out)
        peak=0
        samples=0
        while proc.poll() is None:
            try:
                children=proc.children(recursive=True)
            except psutil.NoSuchProcess:
                break
            current=0
            for child in [proc,*children]:
                try: current+=child.memory_info().rss
                except psutil.Error: pass
            peak=max(current,peak)
            samples+=1
            time.sleep(.2)
        if proc.wait()!=0:raise RuntimeError(f"render failed {d}")
        elapsed=time.perf_counter()-start
    file=d/"out.mp4"
    probe=json.loads(run("ffprobe","-v","error","-show_entries","stream=codec_name,width,height,avg_frame_rate,nb_frames,duration","-of","json",file))["streams"]
    if len(probe)!=1 or [probe[0][k] for k in ("codec_name","width","height","avg_frame_rate","nb_frames")]!=["h264",1280,720,"24/1","384"]:
        raise RuntimeError(probe)
    frames=run("ffmpeg","-v","error","-xerror","-i",file,"-map","0:v","-f","hash","-hash","sha256","-")
    row=dict(n=i,workers=w,elapsed_s=round(elapsed,3),peak_rss_mib=round(peak/2**20,1),samples=samples,
             bytes=file.stat().st_size,sha256=sha(file),decoded=frames,streams=probe)
    report["runs"].append(row)
    (root/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(row,flush=True)
for w in (1,2):
    report[f"workers_{w}"]={key:statistics.median(r[key] for r in report["runs"] if r["workers"]==w)
                             for key in ("elapsed_s","peak_rss_mib")}
report["distinct_files"]=len({r["sha256"] for r in report["runs"]})
report["distinct_decoded"]=len({r["decoded"] for r in report["runs"]})
(root/"results.json").write_text(json.dumps(report,indent=2)+"\n")
print(root/"results.json")
