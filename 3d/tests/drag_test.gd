extends SceneTree

const Asset = preload("res://vehicle_asset.gd")
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		printerr("TEST FAIL: " + message)

func _run() -> void:
	_test_asset_materials()
	var game = load("res://main.tscn").instantiate()
	root.add_child(game)
	game.set_physics_process(false)
	var old_glass: Color = game.glass_material.albedo_color
	var old_paint: Color = game.paint.albedo_color
	game._next_paint()
	check(game.glass_material.albedo_color == old_glass, "paint does not modify glass")
	var new_paint: Color = game.paint.albedo_color
	game._next_tint()
	check(game.paint.albedo_color == new_paint, "tint does not modify paint")
	check(game.glass_material.albedo_color != old_glass, "tint changes glass")
	game._toggle_lights()
	check(game.headlights.size() == 2 and game.headlights[0].visible, "headlight beams enabled")
	game._toggle_lights()
	check(not game.headlights[0].visible, "headlight beams disabled")
	check(game.wheels.size() == 4, "four separate wheels")
	game.test_controls = Vector2(1, 0)
	var dt := 1.0 / 60.0
	for d in range(3):
		for rolling in [0, 3]:
			game.distance_index = d
			game.roll_index = rolling
			game._start()
			for i in range(180):
				game._physics_process(dt)
			check(game.race_state == 2, "GO after 3 seconds")
			check(absf(game.car.position.z - game.START_Z) < 0.02, "bumper at start line")
			check(absf(game.speed * 3.6 - float(game.ROLL_SPEEDS[rolling])) < 0.02, "correct rolling speed")
			for i in range(60 * 100):
				if game.rpm > 6000.0:
					game._shift(1)
				game._physics_process(dt)
				if game.race_state == 3: break
			check(game.race_state == 3, "race finishes")
			check(absf(game.distance_done - float(game.DISTANCES[d])) < 0.001, "finish distance")
			check(game.elapsed > 0.0 and game.trap_speed > 0.0, "valid results")
			var finish_time: float = game.elapsed
			game._physics_process(dt)
			check(game.elapsed == finish_time, "frozen finish time")
			game._reset_car()
	game.roll_index = 0
	game.awd = false
	game.peak_torque = 535.0
	game._start()
	var max_slip := 0.0
	for i in range(300):
		game._physics_process(dt)
		max_slip = maxf(max_slip, game.wheel_slip)
	check(max_slip > 0.1, "high torque FWD produces wheelspin")
	game.queue_free()
	await process_frame
	print("Drag regression failures: ", failures)
	quit(0 if failures == 0 else 1)

func _test_asset_materials() -> void:
	var model := Node3D.new()
	var paint := StandardMaterial3D.new()
	for name_key in ["TL_PAINT","TL_GLASS","TL_HEAD","TL_TAIL","TRIM"]:
		var part := MeshInstance3D.new()
		var mesh := BoxMesh.new()
		var mat := StandardMaterial3D.new()
		mat.resource_name = name_key
		mesh.material = mat
		part.mesh = mesh
		model.add_child(part)
	var groups := Asset.bind_materials(model,paint)
	check(not groups.is_empty(), "HD asset explicit surface groups")
	if not groups.is_empty():
		check(model.get_child(0).get_surface_override_material(0) == paint, "only paint mapped to paint material")
		check(model.get_child(1).get_surface_override_material(0) == groups["glass"], "glass mapped independently")
		check(model.get_child(4).get_surface_override_material(0) == null, "trim untouched")
	var incomplete := Node3D.new()
	check(Asset.bind_materials(incomplete,paint).is_empty(), "invalid asset rejected")
	incomplete.free()
	model.free()
