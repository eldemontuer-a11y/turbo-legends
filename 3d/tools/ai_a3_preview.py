import bpy
import json
from pathlib import Path
from mathutils import Vector

work = Path(__file__).resolve().parents[1] / "asset_work" / "ai_a3"
source = work / "result" / "0" / "mesh.glb"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    raise RuntimeError("Empty mesh")
points = [o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box]
lo = Vector([min(p[i] for p in points) for i in range(3)])
hi = Vector([max(p[i] for p in points) for i in range(3)])
center = (lo + hi) / 2
size = max(hi - lo)
if size <= 0:
    raise RuntimeError("Invalid bounds")
triangles = 0
for obj in meshes:
    obj.data.calc_loop_triangles()
    triangles += len(obj.data.loop_triangles)
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "VERTEX"
scene.display.shading.show_shadows = True
scene.display.shading.show_cavity = True
scene.display.shading.cavity_type = "BOTH"
scene.display.shading.background_type = "WORLD"
if scene.world is None: scene.world = bpy.data.worlds.new("PreviewWorld")
scene.world.color = (0.18,0.18,0.18)
scene.render.resolution_x = 960
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
cam_data = bpy.data.cameras.new("Preview")
cam = bpy.data.objects.new("Preview",cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.type = "ORTHO"
cam_data.ortho_scale = size * 1.6
for i, direction in enumerate([(1,-1,.55),(-1,-1,.55),(-1,1,.55),(1,1,.55)]):
    cam.location = center + Vector(direction).normalized() * size * 3
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath = str(work / f"angle_{i+1}.png")
    bpy.ops.render.render(write_still=True)
(work/"audit.json").write_text(json.dumps({
    "status":"experimental_candidate",
    "triangles":triangles,"mesh_objects":len(meshes),
    "bounds":list(hi-lo),
    "approved_for_game":False,
    "needs_review":["shape accuracy","orientation","wheel separation","paint/glass/light materials","mobile performance"]
},indent=2))
