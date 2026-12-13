extends Node3D
# First playable vertical slice. A3-inspired dimensions, placeholder geometry.
const MASS := 1380.0
const WHEEL_RADIUS := 0.315
const WHEELBASE := 2.51
const FINAL_DRIVE := 3.94
const GEARS := [3.36, 2.09, 1.47, 1.10, 0.87, 0.70]
const REDLINE := 6500.0
const IDLE := 850.0
var car: CharacterBody3D
var camera: Camera3D
var hud: Label
var touch_hud: Label
var wheels: Array[Node3D] = []
var front_hubs: Array[Node3D] = []
var fingers: Dictionary = {}
var heading := 0.0
var gear := 0
var rpm := IDLE
var steer := 0.0
var camera_mode := 0
var peak_torque := 235.0
var paint: StandardMaterial3D

func _ready() -> void:
	var world := WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color(0.27, 0.48, 0.76)
	sky_material.sky_horizon_color = Color(0.72, 0.79, 0.87)
	sky.sky_material = sky_material
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.83, 0.87, 1.0)
	env.ambient_light_energy = 0.65
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees = Vector3(-48, -30, 0)
	sun.light_energy = 1.2
	sun.shadow_enabled = true
	_make_track()
	_make_car()
	camera = Camera3D.new()
	add_child(camera)
	camera.current = true
	camera.fov = 68
	camera.position = car.position + Vector3(0, 3.4, 6.5)
	camera.look_at(car.position + Vector3.UP)
	_make_hud()

func _material(color: Color, metallic: float = 0.0, roughness: float = 0.75) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.metallic = metallic
	m.roughness = roughness
	return m

func _box(parent: Node3D, size: Vector3, pos: Vector3, material: Material) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	instance.mesh = mesh
	instance.material_override = material
	parent.add_child(instance)
	instance.position = pos
	return instance

func _make_track() -> void:
	var grass := _material(Color(0.23, 0.35, 0.19))
	var asphalt := _material(Color(0.13, 0.14, 0.16))
	var line := _material(Color(0.92, 0.91, 0.82))
	_box(self, Vector3(700, 0.3, 700), Vector3(0, -0.21, 0), grass)
	# Straight test runway and a 12 m wide oval circuit.
	_box(self, Vector3(15, 0.08, 270), Vector3(0, -0.035, -85), asphalt)
	for i in range(32):
		_box(self, Vector3(0.14, 0.015, 3), Vector3(0, 0.012, 44 - i * 8), line)
	var points: Array[Vector3] = []
	for i in range(96):
		var a := TAU * float(i) / 96.0
		points.append(Vector3(90.0 + 80.0 * cos(a), 0.0, -65.0 + 130.0 * sin(a)))
	for i in range(points.size()):
		var p := points[i]
		var q := points[(i + 1) % points.size()]
		var mid := (p + q) * 0.5
		var segment := _box(self, Vector3(12, 0.07, p.distance_to(q) + 1.0), mid + Vector3(0, -0.03, 0), asphalt)
		segment.look_at(q + Vector3(0, -0.03, 0), Vector3.UP)
		var side := (q - p).normalized().cross(Vector3.UP)
		for s in [-1.0, 1.0]:
			var edge := _box(self, Vector3(0.15, 0.014, p.distance_to(q) + 0.3), mid + side * 5.7 * s + Vector3(0, 0.012, 0), line)
			edge.rotation.y = segment.rotation.y

func _make_car() -> void:
	car = CharacterBody3D.new()
	car.motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	add_child(car)
	car.position = Vector3(0, 0.02, 25)
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(1.72, 1.35, 4.15)
	collision.shape = shape
	car.add_child(collision)
	collision.position.y = 0.73
	paint = _material(Color(0.19, 0.38, 0.72), 0.55, 0.22)
	var glass := _material(Color(0.075, 0.12, 0.17), 0.2, 0.18)
	var rubber := _material(Color(0.025, 0.025, 0.027))
	var alloy := _material(Color(0.64, 0.67, 0.70), 0.75, 0.3)
	_box(car, Vector3(1.70, 0.52, 4.10), Vector3(0, 0.64, 0), paint)
	_box(car, Vector3(1.46, 0.46, 2.03), Vector3(0, 1.08, 0.30), glass)
	_box(car, Vector3(1.48, 0.09, 1.85), Vector3(0, 1.34, 0.30), paint)
	_box(car, Vector3(1.47, 0.18, 0.12), Vector3(0, 0.51, -2.05), rubber)
	for side in [-1.0, 1.0]:
		_box(car, Vector3(0.43, 0.17, 0.07), Vector3(side * 0.59, 0.78, -2.07), _material(Color(0.93, 0.95, 1.0), 0.1, 0.2))
		_box(car, Vector3(0.40, 0.16, 0.07), Vector3(side * 0.59, 0.78, 2.07), _material(Color(0.75, 0.035, 0.025), 0.1, 0.3))
		for z in [-WHEELBASE * 0.5, WHEELBASE * 0.5]:
			var hub := Node3D.new()
			car.add_child(hub)
			hub.position = Vector3(side * 0.79, WHEEL_RADIUS, z)
			if z < 0:
				front_hubs.append(hub)
			var spin := Node3D.new()
			hub.add_child(spin)
			wheels.append(spin)
			_cylinder(spin, WHEEL_RADIUS, 0.23, rubber, 0.0)
			_cylinder(spin, 0.21, 0.24, alloy, 0.0)
			_box(spin, Vector3(0.245, 0.045, 0.33), Vector3.ZERO, alloy)

func _cylinder(parent: Node3D, radius: float, width: float, material: Material, x: float) -> void:
	var node := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = width
	mesh.radial_segments = 24
	node.mesh = mesh
	node.material_override = material
	parent.add_child(node)
	node.rotation.z = PI / 2.0
	node.position.x = x

func _make_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Label.new()
	layer.add_child(hud)
	hud.position = Vector2(24, 18)
	hud.add_theme_font_size_override("font_size", 25)
	hud.add_theme_color_override("font_outline_color", Color.BLACK)
	hud.add_theme_constant_override("outline_size", 7)
	touch_hud = Label.new()
	layer.add_child(touch_hud)
	touch_hud.add_theme_font_size_override("font_size", 21)
	touch_hud.add_theme_color_override("font_outline_color", Color.BLACK)
	touch_hud.add_theme_constant_override("outline_size", 6)
	touch_hud.text = "GAUCHE      DROITE                       FREIN       GAZ"
	touch_hud.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	touch_hud.offset_top = -74
	touch_hud.offset_bottom = -18
	touch_hud.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER

func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			fingers[event.index] = event.position
			var size := get_viewport().get_visible_rect().size
			if event.position.y < size.y * 0.22 and event.position.x > size.x * 0.7:
				camera_mode = (camera_mode + 1) % 2
		else:
			fingers.erase(event.index)
	elif event is InputEventScreenDrag:
		fingers[event.index] = event.position
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_C:
			camera_mode = (camera_mode + 1) % 2
		if event.physical_keycode == KEY_R:
			_reset_car()
		if event.physical_keycode == KEY_P:
			paint.albedo_color = Color.from_hsv(randf(), 0.75, 0.7)

func _reset_car() -> void:
	car.position = Vector3(0, 0.02, 25)
	car.velocity = Vector3.ZERO
	heading = 0
	gear = 0
	rpm = IDLE

func _controls() -> Vector3:
	var t := 1.0 if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_Z) or Input.is_physical_key_pressed(KEY_UP) else 0.0
	var b := 1.0 if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN) else 0.0
	var s := float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)) - float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_Q) or Input.is_physical_key_pressed(KEY_LEFT))
	var size := get_viewport().get_visible_rect().size
	for p in fingers.values():
		var v: Vector2 = p / size
		if v.y > 0.58:
			if v.x < 0.19: s -= 1.0
			elif v.x < 0.40: s += 1.0
			elif v.x > 0.80: t = 1.0
			elif v.x > 0.58: b = 1.0
	return Vector3(clampf(s, -1, 1), t, b)

func _torque_at(engine_rpm: float) -> float:
	# Approximate 180 hp turbo curve, not a measured ARY dyno map.
	var fraction := 0.55
	if engine_rpm < 2200:
		fraction = lerpf(0.45, 1.0, clampf((engine_rpm - IDLE) / (2200 - IDLE), 0, 1))
	elif engine_rpm < 4700:
		fraction = 1.0
	else:
		fraction = lerpf(1.0, 0.76, clampf((engine_rpm - 4700) / 1800, 0, 1))
	return peak_torque * fraction

func _physics_process(dt: float) -> void:
	var input := _controls()
	var forward := Vector3(-sin(heading), 0, -cos(heading))
	var right := Vector3(cos(heading), 0, -sin(heading))
	var speed := car.velocity.dot(forward)
	var lateral := car.velocity.dot(right)
	var ratio: float = GEARS[gear] * FINAL_DRIVE
	var wheel_rpm := absf(speed) / WHEEL_RADIUS * 60.0 / TAU
	rpm = clampf(maxf(wheel_rpm * ratio, IDLE + input.y * 700.0), IDLE, REDLINE)
	if rpm >= 6100 and gear < GEARS.size() - 1:
		gear += 1
	elif rpm < 1700 and gear > 0:
		gear -= 1
	ratio = GEARS[gear] * FINAL_DRIVE
	rpm = clampf(maxf(wheel_rpm * ratio, IDLE + input.y * 700.0), IDLE, REDLINE)
	var engine_force := _torque_at(rpm) * ratio * 0.88 / WHEEL_RADIUS * input.y
	if rpm >= REDLINE: engine_force = 0.0
	# Simplified planar grip, aerodynamic drag and braking.
	var traction := MASS * 9.81 * 0.78
	engine_force = minf(engine_force, traction)
	var drag := 0.40 * speed * absf(speed) + 125.0 * signf(speed)
	var acceleration := (engine_force - drag) / MASS
	speed = maxf(0.0, speed + acceleration * dt)
	speed = move_toward(speed, 0, input.z * 9.0 * dt)
	var steering_limit := lerpf(0.48, 0.10, clampf(speed / 40.0, 0, 1))
	steer = move_toward(steer, -input.x * steering_limit, 3.5 * dt)
	var yaw_rate := speed / WHEELBASE * tan(steer)
	# Limit yaw by available lateral acceleration, rather than snapping sideways.
	yaw_rate = clampf(yaw_rate, -8.0 / maxf(speed, 1), 8.0 / maxf(speed, 1))
	var previous_heading := heading
	heading += yaw_rate * dt
	var old_velocity := forward * speed + right * lateral
	forward = Vector3(-sin(heading), 0, -cos(heading))
	right = Vector3(cos(heading), 0, -sin(heading))
	lateral = move_toward(old_velocity.dot(right), 0, 7.0 * dt)
	car.velocity = forward * maxf(0.0, old_velocity.dot(forward)) + right * lateral
	car.rotation.y = heading
	car.move_and_slide()
	for hub in front_hubs: hub.rotation.y = steer
	for wheel in wheels: wheel.rotate_x(-speed * dt / WHEEL_RADIUS)
	if absf(car.position.x) > 320 or absf(car.position.z) > 320: _reset_car()
	var target := car.position + Vector3(0, 3.2, 0) - forward * 6.5
	var look_target := car.position + Vector3(0, 0.9, 0) + forward * 2.0
	if camera_mode == 1:
		target = car.position + Vector3(0, 1.55, 0) + forward * 1.65
		look_target = target + forward * 20.0
	camera.position = camera.position.lerp(target, 1.0 - exp(-8.0 * dt))
	camera.look_at(look_target, Vector3.UP)
	var hp := _torque_at(rpm) * rpm * input.y / 7023.5
	hud.text = "TURBO LEGENDS 3D | PROTOTYPE\nA3 1.8T | %03d km/h | Rapport %d\n%04d tr/min | %.0f ch moteur estimés\nC : caméra / R : reset / P : peinture\nMobile : caméra en haut à droite" % [roundi(car.velocity.length() * 3.6), gear + 1, roundi(rpm), hp]
