import json,shutil,sys,re
from pathlib import Path
import objaverse
uid="8568d9d14a994b9cae59499f0dbed21e"
source="https://sketchfab.com/3d-models/free-1975-porsche-911-930-turbo-"+uid
out=Path("blender_drafts");out.mkdir(exist_ok=True)
report={"id":"pilot_porsche930","uid":uid,"status":"blocked","source":source,"rights_status":"draft_only_vehicle_design_rights_pending","source_review":"Lionsharp Studios describes original mid-poly modeling; CC Attribution declared. Porsche design rights explicitly reserved.","rejected_sources":["790c40ccff6843eab0b7b4bd18421ff8"]}
try:
    if uid not in set(objaverse.load_uids()):raise ValueError("Candidate not included in Objaverse 1.0")
    a=objaverse.load_annotations([uid])[uid]
    name=a.get("name","");license=a.get("license","");user=a.get("user") or {}
    report.update(name=name,license=license,author=user.get("displayName"),username=user.get("username"))
    if not all(x in name.lower() for x in ("porsche","930","turbo")):raise ValueError("Model title does not match")
    if license not in {"by","cc0"}:raise ValueError("License not in allowlist")
    if "lionsharp" not in json.dumps(user).lower():raise ValueError("Uploader not confirmed")
    desc=a.get("description","") or ""
    if re.search(r"ripped|extracted from|converted from|forza|gran turismo|project cars|csr2|assetto corsa|need for speed",desc,re.I):raise ValueError("Potential third-party game source")
    p=objaverse.load_objects(uids=[uid],download_processes=1).get(uid)
    if not p:raise ValueError("GLB not downloaded")
    Path("source_tmp").mkdir(exist_ok=True);shutil.copyfile(p,"source_tmp/pilot_porsche930.glb")
    report["status"]="source_downloaded_draft"
except Exception as exc:
    report["error"]=str(exc)
finally:
    (out/"source_report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if report["status"]!="source_downloaded_draft":sys.exit(2)
