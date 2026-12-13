extends Node3D
const A3Visual = preload("res://a3_visual.gd")
const VehicleAsset = preload("res://vehicle_asset.gd")
var using_hd_model := false
var glass_material: StandardMaterial3D
var head_material: StandardMaterial3D
var tail_material: StandardMaterial3D
var headlights: Array[SpotLight3D] = []
var lights_on := false
var tint_index := 0
var paint_finish := 0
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
var race_state := 0 # 0 ready, 1 countdown, 2 racing, 3 finished
const DISTANCES := [200, 400, 1000]
const ROLL_SPEEDS := [0, 50, 80, 100, 120]
const START_Z := 2.1 # front bumper crosses the line at z = 0
var distance_index := 1
var roll_index := 0
var countdown := 3.0
var elapsed := 0.0
var distance_done := 0.0
var speed := 0.0
var shift_left := 0.0
var trap_speed := 0.0
var settings_label: Label
var finish_line: MeshInstance3D
var heading := 0.0
var gear := 0
var rpm := IDLE
var steer := 0.0
var camera_mode := 0
var peak_torque := 235.0
const CG_HEIGHT := 0.53
const FRONT_WEIGHT := 0.60
const GRIP := 1.05
const LAUNCH_RPM := 3500.0
var awd := true
var launch_control := true
var acceleration_filtered := 0.0
var wheel_slip := 0.0
var boost := 0.0
var body_visual: Node3D
var smoke: Array[CPUParticles3D] = []
var test_controls := Vector2(-1, -1) # negative means normal player input
var shift_duration := 0.18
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
	_reset_car()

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
	var curb := _material(Color(0.50, 0.51, 0.53))
	_box(self, Vector3(140, 0.3, 1500), Vector3(0, -0.21, -525), grass)
	_box(self, Vector3(13, 0.08, 1500), Vector3(0, -0.035, -525), asphalt)
	for side in [-1.0, 1.0]:
		_box(self, Vector3(0.16, 0.015, 1500), Vector3(side * 6.1, 0.012, -525), line)
		_box(self, Vector3(0.32, 0.52, 1500), Vector3(side * 6.9, 0.24, -525), curb)
	for i in range(188):
		_box(self, Vector3(0.14, 0.015, 3), Vector3(0, 0.012, 220 - i * 8), line)
	_box(self, Vector3(12, 0.02, 0.35), Vector3(0, 0.022, 0), line)
	finish_line = _box(self, Vector3(12, 0.025, 0.45), Vector3(0, 0.025, -400), line)
	for i in range(1, 11):
		_box(self, Vector3(1.0, 0.02, 0.18), Vector3(-5.3, 0.018, -100.0 * i), line)

func _make_car() -> void:
	car = CharacterBody3D.new()
	car.motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	add_child(car)
	car.position = Vector3(-3.0, 0.02, START_Z)
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(1.72, 1.35, 4.15)
	collision.shape = shape
	car.add_child(collision)
	collision.position.y = 0.73
	paint = _material(Color(0.19, 0.38, 0.72), 0.55, 0.22)
	var rubber := _material(Color(0.025, 0.025, 0.027))
	var alloy := _material(Color(0.64, 0.67, 0.70), 0.75, 0.3)
	body_visual = Node3D.new()
	car.add_child(body_visual)
	body_visual.position.y = CG_HEIGHT
	var visual := Node3D.new()
	body_visual.add_child(visual)
	visual.position.y = -CG_HEIGHT
	var materials := VehicleAsset.load_body(visual, paint)
	using_hd_model = not materials.is_empty()
	if not using_hd_model:
		materials = A3Visual.build(visual, paint)
	glass_material = materials["glass"]
	head_material = materials["head"]
	tail_material = materials["tail"]
	for side in [-1.0, 1.0]:
		var lamp := SpotLight3D.new()
		visual.add_child(lamp)
		lamp.position = Vector3(side * 0.48, 0.68, -2.13)
		lamp.rotation_degrees.x = -3.0
		lamp.light_color = Color(0.86, 0.92, 1.0)
		lamp.light_energy = 3.5
		lamp.spot_range = 52.0
		lamp.spot_angle = 24.0
		lamp.spot_attenuation = 0.65
		lamp.visible = lights_on
		headlights.append(lamp)
		for z in [-WHEELBASE * 0.5, WHEELBASE * 0.5]:
			var hub := Node3D.new()
			car.add_child(hub)
			hub.position = Vector3(side * 0.79, WHEEL_RADIUS, z)
			if z < 0:
				front_hubs.append(hub)
			var spin := Node3D.new()
			hub.add_child(spin)
			wheels.append(spin)
			A3Visual.build_wheel(spin, float(side), alloy, rubber)
	for side in [-1.0, 1.0]:
		var fx := CPUParticles3D.new()
		car.add_child(fx)
		fx.position = Vector3(side * 0.79, 0.12, -WHEELBASE * 0.5)
		fx.emitting = false
		fx.amount = 40
		fx.lifetime = 0.8
		fx.local_coords = false
		fx.direction = Vector3(0, 0.6, 1)
		fx.spread = 45
		fx.gravity = Vector3(0, 0.3, 0)
		fx.initial_velocity_min = 0.8
		fx.initial_velocity_max = 2.0
		fx.scale_amount_min = 0.7
		fx.scale_amount_max = 1.4
		var cloud := SphereMesh.new()
		cloud.radius = 0.13
		cloud.height = 0.26
		var mat := _material(Color(0.75, 0.77, 0.8, 0.27))
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		cloud.material = mat
		fx.mesh = cloud
		smoke.append(fx)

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
	var menu := HBoxContainer.new()
	layer.add_child(menu)
	menu.position = Vector2(24, 155)
	menu.add_theme_constant_override("separation", 10)
	_add_button(menu, "Distance", _next_distance)
	_add_button(menu, "Départ", _next_roll)
	_add_button(menu, "Lancer", _start)
	_add_button(menu, "Reset", _reset_car)
	_add_button(menu, "Caméra", _next_camera)
	_add_button(menu, "Peinture", _next_paint)
	var tuning := HBoxContainer.new()
	layer.add_child(tuning)
	tuning.position = Vector2(24, 268)
	_add_button(tuning, "Launch ON/OFF", _toggle_launch)
	_add_button(tuning, "AWD/FWD", _toggle_drive)
	_add_button(tuning, "Couple +", _next_torque)
	_add_button(tuning, "Finition", _next_finish)
	_add_button(tuning, "Vitres", _next_tint)
	_add_button(tuning, "Phares", _toggle_lights)
	settings_label = Label.new()
	layer.add_child(settings_label)
	settings_label.position = Vector2(24, 225)
	settings_label.add_theme_font_size_override("font_size", 21)
	settings_label.add_theme_color_override("font_outline_color", Color.BLACK)
	settings_label.add_theme_constant_override("outline_size", 6)
	var bottom := HBoxContainer.new()
	layer.add_child(bottom)
	bottom.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	bottom.offset_top = -126
	bottom.offset_bottom = -18
	for title in ["RAPPORT -", "RAPPORT +", "FREIN", "GAZ"]:
		var panel := PanelContainer.new()
		panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
		panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bottom.add_child(panel)
		var label := Label.new()
		label.text = title
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		label.add_theme_font_size_override("font_size", 26)
		panel.add_child(label)
	bottom.mouse_filter = Control.MOUSE_FILTER_IGNORE

func _add_button(parent: HBoxContainer, title: String, action: Callable) -> void:
	var button := Button.new()
	button.text = title
	button.custom_minimum_size = Vector2(130, 58)
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_font_size_override("font_size", 22)
	parent.add_child(button)
	button.pressed.connect(action)

func _toggle_launch() -> void:
	if race_state == 0 or race_state == 3: launch_control = not launch_control

func _toggle_drive() -> void:
	if race_state == 0 or race_state == 3: awd = not awd

func _next_torque() -> void:
	if race_state == 0 or race_state == 3:
		peak_torque = 235.0 if peak_torque >= 535.0 else peak_torque + 100.0

func _next_distance() -> void:
	if race_state == 1 or race_state == 2: return
	distance_index = (distance_index + 1) % DISTANCES.size()
	_reset_car()

func _next_roll() -> void:
	if race_state == 1 or race_state == 2: return
	roll_index = (roll_index + 1) % ROLL_SPEEDS.size()
	_reset_car()

func _next_camera() -> void:
	camera_mode = (camera_mode + 1) % 3

func _next_finish() -> void:
	paint_finish = (paint_finish + 1) % 3
	paint.metallic = [0.55, 0.05, 0.85][paint_finish]
	paint.roughness = [0.22, 0.76, 0.12][paint_finish]

func _next_tint() -> void:
	tint_index = (tint_index + 1) % 3
	glass_material.albedo_color = [Color(0.075,0.11,0.15), Color(0.16,0.22,0.26), Color(0.018,0.022,0.028)][tint_index]

func _toggle_lights() -> void:
	lights_on = not lights_on
	for lamp in headlights:
		lamp.visible = lights_on
	head_material.emission_enabled = lights_on
	head_material.emission = Color(0.74,0.83,1.0)
	head_material.emission_energy_multiplier = 1.6
	tail_material.emission_enabled = lights_on
	tail_material.emission = Color(0.55,0.015,0.02)

func _next_paint() -> void:
	paint.albedo_color = Color.from_hsv(randf(), 0.75, 0.7)

func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			fingers[event.index] = event.position
			var v: Vector2 = event.position / get_viewport().get_visible_rect().size
			if v.y > 0.80 and v.x < 0.25: _shift(-1)
			elif v.y > 0.80 and v.x < 0.50: _shift(1)
		else:
			fingers.erase(event.index)
	elif event is InputEventScreenDrag:
		fingers[event.index] = event.position
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_C: _next_camera()
			KEY_R: _reset_car()
			KEY_P: _next_paint()
			KEY_H: _toggle_lights()
			KEY_T: _next_tint()
			KEY_F: _next_finish()
			KEY_SPACE: _start()
			KEY_M: _next_distance()
			KEY_L: _next_roll()
			KEY_E: _shift(1)
			KEY_Q, KEY_A: _shift(-1)

func _reset_car() -> void:
	race_state = 0
	countdown = 3.0
	elapsed = 0.0
	distance_done = 0.0
	speed = 0.0
	trap_speed = 0.0
	shift_left = 0.0
	acceleration_filtered = 0.0
	wheel_slip = 0.0
	boost = 0.0
	body_visual.rotation.x = 0.0
	for fx in smoke: fx.emitting = false
	car.position = Vector3(-3.0, 0.02, START_Z + float(ROLL_SPEEDS[roll_index]) / 3.6 * 3.0)
	car.velocity = Vector3.ZERO
	gear = 0
	rpm = IDLE
	finish_line.position.z = -float(DISTANCES[distance_index])

func _start() -> void:
	if race_state == 1 or race_state == 2: return
	var staged_rpm := rpm
	_reset_car()
	rpm = staged_rpm
	race_state = 1
	speed = float(ROLL_SPEEDS[roll_index]) / 3.6
	# Select the lowest gear below 5000 RPM for rolling starts.
	while gear < GEARS.size() - 1 and _coupled_rpm(speed) > 5000.0:
		gear += 1

func _shift(direction: int) -> void:
	if race_state != 2 or shift_left > 0.0: return
	var next_gear := clampi(gear + direction, 0, GEARS.size() - 1)
	if next_gear == gear: return
	var next_rpm := speed / WHEEL_RADIUS * 60.0 / TAU * float(GEARS[next_gear]) * FINAL_DRIVE
	if direction < 0 and next_rpm > REDLINE: return
	gear = next_gear
	shift_left = shift_duration

func _coupled_rpm(v: float) -> float:
	return v / WHEEL_RADIUS * 60.0 / TAU * float(GEARS[gear]) * FINAL_DRIVE

func _controls() -> Vector2:
	if test_controls.x >= 0.0: return test_controls
	var t := 1.0 if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_Z) or Input.is_physical_key_pressed(KEY_UP) else 0.0
	var b := 1.0 if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN) else 0.0
	var size := get_viewport().get_visible_rect().size
	for p in fingers.values():
		var v: Vector2 = p / size
		if v.y > 0.80:
			if v.x >= 0.75: t = 1.0
			elif v.x >= 0.50: b = 1.0
	return Vector2(t, b)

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
	var controls := _controls()
	var throttle := controls.x
	var brake := controls.y
	var active_dt := dt
	var traveled := 0.0
	var old_speed_frame := speed
	var rev_limit := LAUNCH_RPM if launch_control and roll_index == 0 else REDLINE
	var target_boost := throttle * clampf((rpm - 1400.0) / 1600.0, 0.0, 1.0)
	boost = move_toward(boost, target_boost, dt * (2.5 if target_boost > boost else 5.0))
	if race_state == 0:
		rpm = move_toward(rpm, IDLE + throttle * (rev_limit - IDLE), dt * 5000.0)
	elif race_state == 1:
		var step := minf(dt, countdown)
		countdown -= step
		traveled = speed * step
		car.position.z -= traveled
		if roll_index == 0:
			rpm = move_toward(rpm, IDLE + throttle * (rev_limit - IDLE), step * 5000.0)
		else:
			rpm = clampf(_coupled_rpm(speed), IDLE, REDLINE)
		if countdown <= 0.000001:
			countdown = 0.0
			car.position.z = START_Z
			race_state = 2
			active_dt = maxf(0.0, dt - step)
		else:
			active_dt = 0.0
	if race_state == 2 and active_dt > 0.0:
		var previous_speed := speed
		var previous_distance := distance_done
		var ratio := float(GEARS[gear]) * FINAL_DRIVE
		var coupled := _coupled_rpm(speed)
		# Approximate clutch slip on launch, then direct RPM-wheel coupling.
		var launch_rpm := lerpf(1700.0, LAUNCH_RPM if launch_control else 4200.0, throttle)
		if gear == 0 and speed < 6.0:
			launch_rpm = maxf(launch_rpm, rpm - active_dt * 3500.0)
		var target_rpm := maxf(coupled * (1.0 + wheel_slip), launch_rpm if gear == 0 and throttle > 0.0 else IDLE)
		rpm = clampf(move_toward(rpm, target_rpm, active_dt * 16000.0), IDLE, REDLINE)
		var engine_force := _torque_at(rpm) * (0.55 + 0.45 * boost) * ratio * 0.88 / WHEEL_RADIUS * throttle
		if shift_left > 0.0 or coupled >= REDLINE or brake > 0.0:
			engine_force = 0.0
		shift_left = maxf(0.0, shift_left - active_dt)
		# Load moves rearwards during acceleration; FWD loses available traction.
		var front_normal := clampf(MASS * 9.81 * FRONT_WEIGHT - MASS * acceleration_filtered * CG_HEIGHT / WHEELBASE, 0.0, MASS * 9.81)
		var driven_normal := MASS * 9.81 if awd else front_normal
		var capacity := GRIP * driven_normal
		var slip_target := clampf((engine_force - capacity) / maxf(capacity, 1.0), 0.0, 1.5)
		wheel_slip = move_toward(wheel_slip, slip_target, active_dt * 4.0)
		var sliding_grip := lerpf(1.0, 0.78, clampf(wheel_slip, 0.0, 1.0))
		engine_force = minf(engine_force, capacity * sliding_grip)
		var drag := 0.40 * speed * speed + (125.0 if speed > 0.01 else 0.0)
		speed = maxf(0.0, speed + ((engine_force - drag) / MASS - brake * 9.0) * active_dt)
		var step_distance := (previous_speed + speed) * 0.5 * active_dt
		var finish := float(DISTANCES[distance_index])
		distance_done += step_distance
		if distance_done >= finish:
			var fraction := clampf((finish - previous_distance) / maxf(step_distance, 0.00001), 0.0, 1.0)
			elapsed += active_dt * fraction
			trap_speed = lerpf(previous_speed, speed, fraction) * 3.6
			traveled += finish - previous_distance
			distance_done = finish
			speed = trap_speed / 3.6
			race_state = 3
		else:
			elapsed += active_dt
			traveled += step_distance
		car.position.z = START_Z - distance_done
	elif race_state == 3:
		# Coast and brake in the run-off zone; freeze timing at the finish.
		var old_speed := speed
		speed = move_toward(speed, 0.0, (5.0 + brake * 4.0) * dt)
		var step_distance := (old_speed + speed) * 0.5 * dt
		car.position.z -= step_distance
		traveled += step_distance
		rpm = clampf(_coupled_rpm(speed), IDLE, REDLINE)
	if race_state != 2:
		wheel_slip = move_toward(wheel_slip, 0.0, dt * 5.0)
	var measured_accel := (speed - old_speed_frame) / maxf(dt, 0.0001)
	if race_state == 0 or race_state == 1: measured_accel = 0.0
	acceleration_filtered = lerpf(acceleration_filtered, measured_accel, 1.0 - exp(-10.0 * dt))
	# Nose rises under acceleration, dips under braking; wheels remain on the road.
	var pitch := clampf(acceleration_filtered * 0.006, -0.07, 0.10)
	body_visual.rotation.x = lerpf(body_visual.rotation.x, pitch, 1.0 - exp(-9.0 * dt))
	for wheel in wheels:
		var driven: bool = awd or wheel.get_parent().position.z < 0.0
		var spin_distance := traveled * (1.0 + wheel_slip if driven else 1.0)
		wheel.rotate_x(-spin_distance / WHEEL_RADIUS)
	for fx in smoke:
		fx.emitting = race_state == 2 and wheel_slip > 0.20 and throttle > 0.0
	var target := car.position + Vector3(0, 3.2, 6.5)
	var look_target := car.position + Vector3(0, 0.9, -2.0)
	if camera_mode == 1:
		target = car.position + Vector3(0, 1.55, -1.65)
		look_target = target + Vector3(0, 0, -20.0)
	elif camera_mode == 2:
		target = car.position + Vector3(6.5, 1.8, 1.0)
		look_target = car.position + Vector3(0, 0.8, 0)
	camera.position = camera.position.lerp(target, 1.0 - exp(-10.0 * dt))
	camera.look_at(look_target, Vector3.UP)
	var state_text := "PRÊT — Lancer / Espace"
	if race_state == 1: state_text = str(ceili(countdown))
	elif race_state == 2: state_text = "GO | %.3f s | %.1f m" % [elapsed, distance_done]
	elif race_state == 3: state_text = "ARRIVÉE | %.3f s | %.1f km/h" % [elapsed, trap_speed]
	hud.text = "TURBO LEGENDS 3D | DRAG\nA3 1.8T | %03d km/h | Rapport %d\n%04d tr/min | %s" % [roundi(speed * 3.6), gear + 1, roundi(rpm), state_text]
	var mode := "arrêté" if roll_index == 0 else "lancé à %d km/h" % ROLL_SPEEDS[roll_index]
	settings_label.text = "%d m | Départ %s | %s | LC %s | %.0f Nm\nPatinage %.0f %% | Turbo %.0f %%" % [DISTANCES[distance_index], mode, "AWD" if awd else "FWD", "ON" if launch_control else "OFF", peak_torque, wheel_slip * 100.0, boost * 100.0]
