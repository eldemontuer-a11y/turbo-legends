extends RefCounted
# GLB prepared in Blender: meters, -Z forward, Y up, centered between axles.
# Body only: wheels remain managed by the driving simulation.
const BODY_PATH := "res://assets/a3_8l/body.glb"
const REQUIRED := ["paint", "glass", "head", "tail"]

static func load_body(parent: Node3D, paint: StandardMaterial3D) -> Dictionary:
	if not ResourceLoader.exists(BODY_PATH, "PackedScene"):
		return {}
	var packed := ResourceLoader.load(BODY_PATH, "PackedScene") as PackedScene
	if packed == null: return {}
	var instance := packed.instantiate() as Node3D
	if instance == null: return {}
	var result := bind_materials(instance, paint)
	if result.is_empty():
		instance.free()
		push_warning("A3 GLB lacks separated TL_PAINT / TL_GLASS / TL_HEAD / TL_TAIL surfaces; using fallback.")
		return {}
	parent.add_child(instance)
	return result

static func bind_materials(root: Node3D, paint: StandardMaterial3D) -> Dictionary:
	var groups := {"paint": [], "glass": [], "head": [], "tail": []}
	var nodes: Array[Node] = [root]
	while not nodes.is_empty():
		var node: Node = nodes.pop_back()
		for child in node.get_children(): nodes.append(child)
		if not node is MeshInstance3D: continue
		var mesh_node := node as MeshInstance3D
		if mesh_node.mesh == null: continue
		# Explicit material names only: never guess from color or recolor whole meshes.
		for index in range(mesh_node.mesh.get_surface_count()):
			var mat := mesh_node.mesh.surface_get_material(index)
			if mat == null: continue
			var name_key := mat.resource_name.to_upper()
			for key in REQUIRED:
				if name_key == "TL_" + String(key).to_upper():
					groups[key].append([mesh_node, index, mat])
	for key in REQUIRED:
		if groups[key].is_empty(): return {}
	var result := {"paint": paint}
	for key in REQUIRED:
		var entries: Array = groups[key]
		var first: Material = entries[0][2]
		if not first is StandardMaterial3D: return {}
		if key != "paint":
			result[key] = first.duplicate() as StandardMaterial3D
	# All checks above happen before modifying surfaces.
	for key in REQUIRED:
		for entry in groups[key]:
			var target: MeshInstance3D = entry[0]
			target.set_surface_override_material(int(entry[1]), result[key])
	return result
