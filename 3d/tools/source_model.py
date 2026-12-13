import json
import os
import pathlib
import re
import sys
import urllib.request
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "asset_work"
OUT.mkdir(exist_ok=True)
TOKEN = os.environ.get("SKETCHFAB_ACCESS_TOKEN", "").strip()
UID = os.environ.get("MODEL_UID", "92ad1307f3d045d181ee9d9d940d2814")
if not re.fullmatch(r"[a-fA-F0-9]{32}", UID):
    sys.exit("Invalid model UID")

def api(path, auth=False):
    headers = {"User-Agent": "TurboLegendsAssetPipeline/1.0"}
    if auth:
        headers["Authorization"] = "Bearer " + TOKEN
    with urllib.request.urlopen(urllib.request.Request(
        "https://api.sketchfab.com/v3/models/" + UID + path,
        headers=headers), timeout=45) as response:
        return json.load(response)

meta = api("")
license_info = meta.get("license") or {}
license_url = str(license_info.get("url", ""))
p = urlparse(license_url)
allowed = p.hostname in ("creativecommons.org", "www.creativecommons.org") and bool(
    re.fullmatch(r"/(?:licenses/by/[1-4]\.0|publicdomain/zero/1\.0)/?", p.path)
)
report = {
    "uid": UID, "title": meta.get("name"),
    "author": (meta.get("user") or {}).get("displayName"),
    "source": meta.get("viewerUrl"),
    "license": license_info,
    "downloadable": meta.get("isDownloadable"),
    "allowed_license": allowed,
    "status": "metadata_checked",
}
def save():
    (OUT / "source.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
save()
if not allowed or not report["downloadable"]:
    report["status"] = "blocked_license_or_download"
    save()
    sys.exit("Model not verified as downloadable CC BY/CC0")
if not TOKEN:
    report["status"] = "awaiting_official_oauth"
    save()
    print("Metadata verified; official download requires SKETCHFAB_ACCESS_TOKEN.")
    sys.exit(0)

links = api("/download", auth=True)
kind = "glb" if links.get("glb", {}).get("url") else "gltf"
entry = links.get(kind, {})
url = entry.get("url")
if not url or urlparse(url).scheme != "https":
    sys.exit("No supported official download")
limit = 250 * 1024 * 1024
target = OUT / ("source.glb" if kind == "glb" else "source.zip")
try:
    with urllib.request.urlopen(url, timeout=90) as response, target.open("wb") as file:
        total = 0
        while chunk := response.read(1024 * 1024):
            total += len(chunk)
            if total > limit:
                raise ValueError("Asset exceeds download size limit")
            file.write(chunk)
except Exception:
    target.unlink(missing_ok=True)
    sys.exit("Official asset download failed (URL intentionally omitted)")
report["status"] = "downloaded"
report["format"] = kind
save()
print("Official download completed; provenance stored in source.json")
