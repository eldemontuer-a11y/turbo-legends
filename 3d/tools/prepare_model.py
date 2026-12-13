import bpy
import json
from pathlib import Path
from mathutils import Vector

base = Path(__file__).resolve().parents[1]
work = base / "asset_work"
mapping_file = base / "assets/a3_8l/mapping.json"
report_file = work / "preparation.json"
required = {"TL_PAINT","TL_GLASS","TL_HEAD","TL_TAIL"}
def stop(reason):
    report_file.write_text(json.dumps({"status":"needs_review","reason":reason},indent=2))
    print("Preparation blocked:",reason)
    raise SystemExit(0)

source = work / "source.glb"
if not source.exists():
    files = sorted((work / "unpacked").rglob("*.gltf"))
    if len(files) != 1: stop("No imported source")
    source = files[0]
if not mapping_file.exists():
    stop("Explicit wheel, material and orientation mapping required after inventory")
cfg = json.loads(mapping_file.read_text())
if not cfg.get("approved"): stop("Mapping not approved")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
wheel_names = set(cfg.get("wheel_objects",[]))
material_map = cfg.get("materials",{})
if len(wheel_names) < 4 or not wheel_names.issubset({o.name for o in meshes}):
    stop("Wheel object list incomplete or invalid")
if not required.issubset(set(material_map.values())):
    stop("Required material groups missing")
if not set(material_map).issubset({m.name for m in bpy.data.materials}):
    stop("Unknown material mapping")
# Freeze imported transforms before removing any hierarchy.
for obj in meshes:
    matrix = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = matrix
for obj in meshes:
    if obj.name in wheel_names:
        bpy.data.objects.remove(obj, do_unlink=True)
for old,new in material_map.items():
    material = bpy.data.materials.get(old)
    if material:
        if bpy.data.materials.get(new) and old != new:
            stop("Multiple source materials mapped to one name; consolidate explicitly")
        material.name = new
# Explicit mapping measured in Blender coordinates: +Y forward and Z up.
scale = float(cfg.get("scale",1.0))
if not 0.0001 <= scale <= 10000.0: stop("Invalid scale")
from mathutils import Matrix
from math import radians
rotation = Matrix.Rotation(radians(float(cfg.get("yaw_degrees",0))),4,"Z")
origin = Vector(cfg.get("origin",[0,0,0]))
transform = Matrix.Scale(scale,4) @ rotation @ Matrix.Translation(-origin)
remaining = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for obj in remaining:
    obj.matrix_world = transform @ obj.matrix_world
bpy.context.view_layer.update()
points = [o.matrix_world @ Vector(v) for o in remaining for v in o.bound_box]
if not points: stop("Empty body")
size = [max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
if not (1.45 <= size[0] <= 1.95 and 3.8 <= size[1] <= 4.5 and 1.0 <= size[2] <= 1.6):
    stop("Body dimensions outside A3 envelope: "+str(size))
if abs(min(p.z for p in points)) > 0.5: stop("Ground origin invalid")
triangles = 0
for obj in remaining:
    obj.data.calc_loop_triangles()
    triangles += len(obj.data.loop_triangles)
if triangles > 150000: stop("Triangle budget exceeded; optimization needs review")
present = {slot.material.name for o in remaining for slot in o.material_slots if slot.material}
if not required.issubset(present): stop("Required materials missing on final body")
bpy.ops.object.select_all(action="DESELECT")
for obj in remaining: obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(work/"body.glb"),export_format="GLB",use_selection=True)
report_file.write_text(json.dumps({"status":"candidate_ready","dimensions_m":size,"triangles":triangles,"requires_visual_approval":True},indent=2))
print("Candidate body.glb exported; visual approval required before inclusion.")
