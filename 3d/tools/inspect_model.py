import bpy
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[1] / "asset_work"
source = root / "source.glb"
if not source.exists():
    archive = root / "source.zip"
    if not archive.exists():
        print("No downloaded model; inventory skipped.")
        raise SystemExit(0)
    unpack = root / "unpacked"
    unpack.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        if sum(i.file_size for i in z.infolist()) > 750 * 1024 * 1024:
            raise ValueError("Unpacked asset exceeds limit")
        for i in z.infolist():
            if not (unpack / i.filename).resolve().is_relative_to(unpack.resolve()):
                raise ValueError("Unsafe archive path")
        z.extractall(unpack)
    candidates = sorted(unpack.rglob("*.gltf"))
    if len(candidates) != 1:
        raise ValueError("Expected one glTF scene")
    source = candidates[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
objects = []
for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    obj.data.calc_loop_triangles()
    objects.append({
        "name": obj.name,
        "dimensions_m": list(obj.dimensions),
        "location": list(obj.matrix_world.translation),
        "triangles": len(obj.data.loop_triangles),
        "materials": [s.material.name if s.material else None for s in obj.material_slots],
    })
report = {"objects": objects, "triangles": sum(o["triangles"] for o in objects)}
report["required_materials_present"] = {
    key: any(key in o["materials"] for o in objects)
    for key in ["TL_PAINT","TL_GLASS","TL_HEAD","TL_TAIL"]
}
(root / "inventory.json").write_text(json.dumps(report, indent=2))
print("Inventory complete. Geometry and mapping require review before installation.")
