extends SceneTree

func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var game = load("res://main.tscn").instantiate()
	root.add_child(game)
	game.set_physics_process(false)
	for child in game.get_children():
		if child is CanvasLayer:
			child.hide()
	root.size = Vector2i(1280,720)
	game.camera.position = game.car.position + Vector3(5.5,2.1,-5.7)
	game.camera.fov = 46.0
	game.camera.look_at(game.car.position + Vector3(0,0.65,0))
	for i in range(24):
		await process_frame
	await RenderingServer.frame_post_draw
	var result := root.get_texture().get_image().save_png("res://preview.png")
	quit(0 if result == OK else 1)
