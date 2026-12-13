import json
import re
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/mintdotgg/free-3d-models/main/catalog.json"
out = Path(__file__).resolve().parents[1] / "asset_work"
out.mkdir(exist_ok=True)
with urllib.request.urlopen(URL, timeout=60) as response:
    raw = response.read(64 * 1024 * 1024 + 1)
if len(raw) > 64 * 1024 * 1024:
    raise ValueError("Catalog size exceeded")
catalog = json.loads(raw)
def records(value):
    if isinstance(value, dict):
        if isinstance(value.get("glbUrl"), str):
            yield value
        else:
            for v in value.values():
                yield from records(v)
    elif isinstance(value,list):
        for v in value:
            yield from records(v)

models = list(records(catalog))
if not models:
    raise ValueError("No GLB entries found; catalog schema changed")
def description(row):
    return " ".join(str(row.get(k, "")) for k in ("name","title","slug","description","tags"))
exact = []
similar = []
for m in models:
    text = description(m)
    item = {k:m[k] for k in ("title","name","slug","url","glbUrl","imageUrl","triangles","license") if k in m}
    if re.search(r"\b(?:audi[\s-]+[as]3|[as]3[\s-]+8l)\b",text,re.I) and re.search(r"\b(?:8l|mk[\s-]*1|first generation)\b",text,re.I):
        exact.append(item)
    elif re.search(r"\b(?:hatchback|compact car|audi)\b",text,re.I):
        similar.append(item)
result = {"source":URL,"catalog_license":"CC0-1.0 as declared by upstream; check each candidate provenance","records":len(models),"a3_8l_candidates":exact,"similar_not_exact":similar[:30],"status":"review_candidates" if exact else "no_exact_name_match"}
(out/"free_catalog.json").write_text(json.dumps(result,indent=2,ensure_ascii=False))
print("Catalog records:",len(models),"Exact name candidates:",len(exact),"Similar:",len(similar))
print("No automatic replacement: visual and material approval required.")
