"""Validate benchmark results and strip the machine-local output path from GM reports."""
from pathlib import Path
import hashlib,json,sys

p=Path(sys.argv[1]).resolve()
root=Path(__file__).resolve().parent
report=json.loads((p/"results.json").read_text())
def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()
def require(ok,which):
    if not ok:raise ValueError(which)
require(report["source_sha"]==sha(root/"input.html"),"source")
require(report["lock_sha"]==sha(root/"package-lock.json"),"lock")
require(report["gm"]=="0.1.9","version")
require([r["workers"] for r in report["runs"]]==[1,2,2,1,1,2],"schedule")
require(report["distinct_files"]==report["distinct_decoded"]==1,"hash mismatch across runs")
for r in report["runs"]:
    d=p/f"{r['n']}-w{r['workers']}"
    gm=json.loads((d/"result.json").read_text())
    require(gm["workers"]==r["workers"],"workers")
    require(gm["reusedFrames"]==0 and gm["parts"] is None,"cache")
    require(not gm["pageErrors"] and not gm["warnings"],"browser")
    require(gm["encoder"]=="libx264" and gm["frames"]==384,"format")
    require(sha(d/"input.html")==report["source_sha"],"job source")
    require(r["sha256"]==sha(d/"out.mp4"),"encoded file")
    require(gm["bytes"]==r["bytes"],"file size")
    r["gm_render"]={k:gm[k] for k in ("workers","seconds","renderFps","reusedFrames","capture","encoder","warnings","pageErrors")}
master=root.parent/"wide.mp4"
if master.is_file():
    report["matches_delivered_wide"]=sha(master)==report["runs"][0]["sha256"]
    require(report["matches_delivered_wide"],"delivered file")
(p/"verified.json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
print(p/"verified.json")
for w in (1,2):print(w,report[f"workers_{w}"])
