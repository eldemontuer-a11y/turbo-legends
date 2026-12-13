extends RefCounted
# Original procedural approximation, not a licensed or scanned Audi model.
# Coordinates in metres: -Z forward, Y up. Keep body, glass and wheels separate.

static func material(color: Color, metal: float = 0.0, rough: float = 0.5) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.metallic = metal
	m.roughness = rough
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

static func mesh_node(parent: Node3D, mesh: Mesh, m: Material, pos: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = m
	parent.add_child(node)
	node.position = pos
	return node

static func box(parent: Node3D, size: Vector3, pos: Vector3, m: Material) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return mesh_node(parent, mesh, m, pos)

static func quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, outward: Vector3) -> void:
	var vertices := [a, b, c, a, c, d]
	if (b - a).cross(c - a).dot(outward) > 0.0:
		vertices = [a, c, b, a, d, c]
	for v in vertices:
		st.add_vertex(v)

static func surface(parent: Node3D, panels: Array, m: Material) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for p in panels:
		quad(st, p[0], p[1], p[2], p[3], p[4])
	st.generate_normals()
	return mesh_node(parent, st.commit(), m)

static func sample(z: float) -> Vector3:
	# half-width, bonnet/belt height, shoulder height
	var stations := [
		Vector4(-2.10, 0.67, 0.65, 0.58),
		Vector4(-2.02, 0.78, 0.76, 0.70),
		Vector4(-1.75, 0.85, 0.83, 0.77),
		Vector4(-1.25, 0.87, 0.87, 0.81),
		Vector4(-0.75, 0.86, 0.91, 0.84),
		Vector4(0.10, 0.85, 0.94, 0.86),
		Vector4(0.90, 0.86, 0.96, 0.88),
		Vector4(1.40, 0.87, 0.97, 0.88),
		Vector4(1.86, 0.83, 0.95, 0.86),
		Vector4(2.06, 0.72, 0.87, 0.77)]
	for i in range(stations.size() - 1):
		var a: Vector4 = stations[i]
		var b: Vector4 = stations[i+1]
		if z <= b.x:
			var t := clampf((z-a.x)/(b.x-a.x),0.0,1.0)
			return Vector3(lerpf(a.y,b.y,t),lerpf(a.z,b.z,t),lerpf(a.w,b.w,t))
	var last: Vector4 = stations[-1]
	return Vector3(last.y,last.z,last.w)

static func sill(z: float) -> float:
	var y := 0.32
	for axle in [-1.255, 1.255]:
		var dz := absf(z - float(axle))
		if dz < 0.38:
			y = maxf(y, 0.315 + sqrt(maxf(0.0, 0.38*0.38-dz*dz)))
	return y

static func build(parent: Node3D, paint: StandardMaterial3D) -> Dictionary:
	var dark := material(Color(0.025,0.029,0.034),0.0,0.72)
	var glass := material(Color(0.075,0.11,0.15),0.20,0.13)
	var chrome := material(Color(0.61,0.64,0.68),0.85,0.22)
	var head := material(Color(0.82,0.89,0.98),0.22,0.16)
	var tail := material(Color(0.58,0.025,0.032),0.1,0.24)
	var amber := material(Color(0.94,0.45,0.035),0.1,0.25)
	var panels: Array = []
	# Sample the longitudinal profile densely enough to create curved wheel arches.
	for i in range(104):
		var z0 := lerpf(-2.10,2.06,float(i)/104.0)
		var z1 := lerpf(-2.10,2.06,float(i+1)/104.0)
		var a := sample(z0)
		var b := sample(z1)
		for side in [-1.0,1.0]:
			var s := float(side)
			var n := Vector3(s,0.0,0.0)
			var top0 := Vector3(s*a.x*0.87,a.y,z0)
			var top1 := Vector3(s*b.x*0.87,b.y,z1)
			var shoulder0 := Vector3(s*a.x,a.z,z0)
			var shoulder1 := Vector3(s*b.x,b.z,z1)
			var low0 := Vector3(s*a.x*0.96,sill(z0),z0)
			var low1 := Vector3(s*b.x*0.96,sill(z1),z1)
			panels.append([top0,top1,shoulder1,shoulder0,Vector3(s,1,0)])
			panels.append([shoulder0,shoulder1,low1,low0,n])
			# Belt/top surface spans the full width; cabin sits above it.
		panels.append([Vector3(-a.x*0.87,a.y,z0),Vector3(-b.x*0.87,b.y,z1),Vector3(b.x*0.87,b.y,z1),Vector3(a.x*0.87,a.y,z0),Vector3.UP])
	for z in [-2.10,2.06]:
		var zz := float(z)
		var v := sample(zz)
		panels.append([Vector3(-v.x*0.96,0.32,zz),Vector3(v.x*0.96,0.32,zz),Vector3(v.x*0.87,v.y,zz),Vector3(-v.x*0.87,v.y,zz),Vector3(0,0,signf(zz))])
	surface(parent,panels,paint).name = "BodyPaint"
	# Cabin: slanted windshield, hatch glass and separate roof, doors and pillars.
	var front_l := Vector3(-0.70,0.90,-0.86)
	var front_r := Vector3(0.70,0.90,-0.86)
	var roof_fl := Vector3(-0.59,1.37,-0.22)
	var roof_fr := Vector3(0.59,1.37,-0.22)
	var roof_rl := Vector3(-0.59,1.39,1.12)
	var roof_rr := Vector3(0.59,1.39,1.12)
	var back_l := Vector3(-0.68,0.96,1.88)
	var back_r := Vector3(0.68,0.96,1.88)
	surface(parent,[[roof_fl,roof_fr,roof_rr,roof_rl,Vector3.UP]],paint).name = "RoofPaint"
	surface(parent,[[front_l,front_r,roof_fr,roof_fl,Vector3(0,1,-1)],[roof_rl,roof_rr,back_r,back_l,Vector3(0,1,1)]],glass).name = "Windshields"
	for side in [-1.0,1.0]:
		var s := float(side)
		var f := Vector3(s*0.70,0.90,-0.86)
		var rf := Vector3(s*0.59,1.37,-0.22)
		var rr := Vector3(s*0.59,1.39,1.12)
		var rear := Vector3(s*0.68,0.96,1.88)
		var n := Vector3(s,0,0)
		surface(parent,[[f,rf,rr,rear,n]],glass).name = "SideGlass"
		# Wide B pillar and narrow rear pillar on the same sloped plane, slightly offset.
		var lower := f.lerp(rear,0.55) + n*0.008
		var upper := rf.lerp(rr,0.55) + n*0.008
		surface(parent,[[lower+Vector3(0,0,-0.055),upper+Vector3(0,0,-0.055),upper+Vector3(0,0,0.055),lower+Vector3(0,0,0.055),n]],dark)
		# Door handle, mirror base and mirror housing.
		box(parent,Vector3(0.028,0.036,0.17),Vector3(s*0.857,0.84,0.47),dark)
		box(parent,Vector3(0.10,0.07,0.12),Vector3(s*0.75,1.00,-0.59),dark)
		box(parent,Vector3(0.17,0.10,0.20),Vector3(s*0.89,1.02,-0.59),paint)
		# Separate front and rear lamps, corner markers.
		box(parent,Vector3(0.42,0.125,0.06),Vector3(s*0.48,0.68,-2.085),head)
		box(parent,Vector3(0.08,0.10,0.065),Vector3(s*0.68,0.68,-2.055),amber)
		box(parent,Vector3(0.40,0.17,0.07),Vector3(s*0.48,0.77,2.055),tail)
		box(parent,Vector3(0.30,0.045,0.075),Vector3(s*0.48,0.73,2.06),head)
	box(parent,Vector3(0.48,0.145,0.06),Vector3(0,0.68,-2.115),dark)
	for i in range(3):
		box(parent,Vector3(0.45,0.012,0.018),Vector3(0,0.635+float(i)*0.043,-2.15),chrome)
	box(parent,Vector3(0.91,0.10,0.05),Vector3(0,0.45,-2.105),dark)
	box(parent,Vector3(0.48,0.12,0.035),Vector3(0,0.65,2.085),dark)
	box(parent,Vector3(0.44,0.09,0.04),Vector3(0,0.65,2.105),material(Color(0.88,0.88,0.82)))
	box(parent,Vector3(0.92,0.11,0.04),Vector3(0,0.40,2.065),dark)
	var exhaust := CylinderMesh.new()
	exhaust.top_radius = 0.041
	exhaust.bottom_radius = 0.041
	exhaust.height = 0.17
	for x in [-0.56,-0.45]:
		var pipe := mesh_node(parent,exhaust,chrome,Vector3(float(x),0.31,2.04))
		pipe.rotation.x = PI/2.0
	return {"glass":glass,"head":head,"tail":tail}

static func build_wheel(parent: Node3D, side: float, alloy: StandardMaterial3D, rubber: StandardMaterial3D) -> void:
	var tire := TorusMesh.new()
	tire.inner_radius = 0.208
	tire.outer_radius = 0.315
	tire.rings = 32
	tire.ring_segments = 12
	var tread := mesh_node(parent,tire,rubber)
	tread.rotation.z = PI/2.0
	tread.scale.x = 2.0
	var rim := TorusMesh.new()
	rim.inner_radius = 0.181
	rim.outer_radius = 0.213
	rim.rings = 32
	rim.ring_segments = 8
	var ring := mesh_node(parent,rim,alloy,Vector3(side*0.107,0,0))
	ring.rotation.z = PI/2.0
	var disc := CylinderMesh.new()
	disc.top_radius = 0.148
	disc.bottom_radius = 0.148
	disc.height = 0.025
	var brake := mesh_node(parent,disc,material(Color(0.30,0.31,0.32),0.65,0.5))
	brake.rotation.z = PI/2.0
	for i in range(5):
		var a := TAU*float(i)/5.0
		var spoke := box(parent,Vector3(0.025,0.17,0.042),Vector3(side*0.108,cos(a)*0.106,sin(a)*0.106),alloy)
		spoke.rotation.x = a
	var hub := CylinderMesh.new()
	hub.top_radius = 0.051
	hub.bottom_radius = 0.051
	hub.height = 0.035
	var center := mesh_node(parent,hub,alloy,Vector3(side*0.11,0,0))
	center.rotation.z = PI/2.0
