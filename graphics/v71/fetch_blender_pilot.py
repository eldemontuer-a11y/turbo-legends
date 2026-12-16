import json,shutil,sys
from pathlib import Path
import objaverse
# Candidate 2021 C8 Stingray, must pass metadata checks before downloading.
uid="790c40ccff6843eab0b7b4bd18421ff8"
out=Path("blender_drafts");out.mkdir(exist_ok=True)
report={"id":"eu_87","uid":uid,"status":"blocked"}
try:
    if uid not in set(objaverse.load_uids()):raise ValueError("Candidate not included in Objaverse 1.0")
    a=objaverse.load_annotations([uid])[uid]
    name=a.get("name","");license=a.get("license","")
    report.update(name=name,license=license,source=a.get("viewerUrl"),author=a.get("user",{}).get("displayName"))
    if not all(x in name.lower() for x in ("corvette","c8","stingray")):raise ValueError("Model title does not match")
    if license not in {"by","cc0"}:raise ValueError("License not in CC BY/CC0 allowlist")
    # Attribution is recorded; visual identity and underlying rights still need review.
    p=objaverse.load_objects(uids=[uid],download_processes=1).get(uid)
    if not p:raise ValueError("GLB not downloaded")
    Path("source_tmp").mkdir(exist_ok=True);shutil.copyfile(p,"source_tmp/eu_87.glb")
    report["status"]="source_downloaded_draft"
except Exception as exc:
    report["error"]=str(exc)
finally:
    (out/"source_report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if report["status"]!="source_downloaded_draft":sys.exit(2)
