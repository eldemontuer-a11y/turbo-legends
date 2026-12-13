import hashlib
import json
import urllib.request
from pathlib import Path
from PIL import Image

out = Path(__file__).resolve().parents[1] / "asset_work" / "ai_a3"
out.mkdir(parents=True, exist_ok=True)
url = "https://upload.wikimedia.org/wikipedia/commons/4/47/Audi_A3_Facelift.JPG"
req = urllib.request.Request(url, headers={"User-Agent":"TurboLegends3D/0.1 (https://github.com/eldemontuer-a11y/turbo-legends)"})
with urllib.request.urlopen(req,timeout=60) as res:
    data = res.read(10 * 1024 * 1024)
if hashlib.sha1(data).hexdigest() != "55c6991423190c381120e11d025b0347c8acf926":
    raise ValueError("Reference checksum changed")
original = out / "reference.jpg"
original.write_bytes(data)
# Crop around the main vehicle, reduce other parked cars in the background.
im = Image.open(original).convert("RGB")
w,h = im.size
im.crop((int(w*.03),int(h*.12),int(w*.97),int(h*.94))).save(out/"reference_crop.png")
(out/"ATTRIBUTION.txt").write_text(
    "Reference: Audi A3 Facelift.JPG by Thomas doerfer (22 January 2008)\n"
    "Source: https://commons.wikimedia.org/wiki/File:Audi_A3_Facelift.JPG\n"
    "License: CC BY-SA 3.0 https://creativecommons.org/licenses/by-sa/3.0/\n"
    "Changes: cropping, automatic background removal and experimental 3D reconstruction.\n"
    "Distribute reference-derived candidate under CC BY-SA 3.0; review trademarks separately.\n"
    "Reconstruction engine: TripoSR (MIT), https://github.com/VAST-AI-Research/TripoSR\n"
    "Experimental whole-car mesh only; not an approved game body.\n")
