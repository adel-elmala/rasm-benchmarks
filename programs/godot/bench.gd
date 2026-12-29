# The scene in Godot: Godot --path programs/godot -- <root> <scene.json> <out folder>
# It draws into a viewport of the scene's size. Godot has no windowless run that draws, so a small window shows nothing.
extends Node

# Degrees that turn Godot's environment to where three.js has it.
const ENVIRONMENT_TURN := 90.0

var s: Dictionary
var out: String
var camera: Camera3D
var walks: Array[AnimationPlayer] = []
var viewport: SubViewport
var step := -1
var wall := 0
var cpu := 0.0
var picture := 0
var wait := 0
var import_ms := 0.0
var states: Array[GLTFState] = []


func load_model(path: String) -> GLTFDocument:
	var document := GLTFDocument.new()
	states.append(GLTFState.new())
	if document.append_from_file(path, states.back()) != OK:
		push_error("cannot load " + path)
		get_tree().quit(1)
	return document


# The import's defaults for a mesh: simpler meshes for far away, with its angles, and a mesh for shadow maps, whose vertices are welded by position.
# An animated mesh is simplified in its rest pose, and gets no mesh for shadow maps, as in the import.
func import_mesh(mesh: Mesh, lods: bool, shadow: bool, pose: Array) -> ArrayMesh:
	var importer := ImporterMesh.from_mesh(mesh)
	if lods:
		importer.generate_lods(60.0, 25.0, pose)
	var result := importer.get_mesh()
	if not shadow:
		return result
	var welded := ImporterMesh.new()
	for i in importer.get_surface_count():
		var arrays := importer.get_surface_arrays(i)
		var first := {}
		var positions := PackedVector3Array()
		var remap := PackedInt32Array()
		for position: Vector3 in arrays[Mesh.ARRAY_VERTEX]:
			var index: int = first.get(position, -1)
			if index < 0:
				index = positions.size()
				first[position] = index
				positions.append(position)
			remap.append(index)
		var to_welded := func(indices: PackedInt32Array) -> PackedInt32Array:
			for k in indices.size():
				indices[k] = remap[indices[k]]
			return indices
		var simpler := {}
		for k in importer.get_surface_lod_count(i):
			simpler[importer.get_surface_lod_size(i, k)] = to_welded.call(importer.get_surface_lod_indices(i, k))
		var depth := []
		depth.resize(Mesh.ARRAY_MAX)
		depth[Mesh.ARRAY_VERTEX] = positions
		depth[Mesh.ARRAY_INDEX] = to_welded.call(arrays[Mesh.ARRAY_INDEX])
		welded.add_surface(Mesh.PRIMITIVE_TRIANGLES, depth, [], simpler, null, "", importer.get_surface_format(i) & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	result.shadow_mesh = welded.get_mesh()
	return result


# Where each bone of a mesh's skin is at rest. Empty for a mesh without one.
func rest_pose(node: MeshInstance3D) -> Array:
	var pose := []
	var skeleton := node.get_node_or_null(node.skeleton) as Skeleton3D
	if node.skin and skeleton:
		for i in node.skin.get_bind_count():
			var bone := node.skin.get_bind_bone(i)
			if bone < 0:
				bone = skeleton.find_bone(node.skin.get_bind_name(i))
			pose.append(skeleton.get_bone_global_rest(bone) * node.skin.get_bind_pose(i) if bone >= 0 else Transform3D())
	return pose


func vec(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


# The CPU time of all threads, in ms.
func process_cpu() -> float:
	var text: Array = []
	OS.execute("ps", ["-o", "cputime=", "-p", str(OS.get_process_id())], text)
	var total := 0.0
	for part: String in (text[0] as String).strip_edges().split(":"):
		total = total * 60.0 + part.to_float()
	return total * 1000.0


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var root := args[0]
	s = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	out = args[2]
	viewport = SubViewport.new()
	viewport.size = Vector2i(int(s.width), int(s.height))
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.own_world_3d = true
	viewport.positional_shadow_atlas_size = 0
	add_child(viewport)
	# The window shows nothing and is never presented: with it, each frame waited for the display, also with vsync off.
	RenderingServer.viewport_attach_to_screen(get_viewport().get_viewport_rid(), Rect2(), DisplayServer.INVALID_WINDOW_ID)
	RenderingServer.viewport_set_update_mode(get_viewport().get_viewport_rid(), RenderingServer.VIEWPORT_UPDATE_DISABLED)

	if s.has("places"):
		# Each object is a node with one of the shared meshes, as a game would place them. Its reader of glTF files is slow with this many nodes.
		var shapes: Array[Mesh] = []
		for place: Array in JSON.parse_string(FileAccess.get_file_as_string(root + "/" + s.places + "/places.json")):
			while shapes.size() <= int(place[0]):
				var file := load_model(root + "/" + s.places + "/mesh%d.gltf" % shapes.size())
				var shape := file.generate_scene(states.back())
				var node := (shape if shape is MeshInstance3D else shape.find_children("*", "MeshInstance3D", true, false)[0]) as MeshInstance3D
				shapes.append(node.mesh)
				shape.free()
			var object := MeshInstance3D.new()
			object.mesh = shapes[int(place[0])]
			object.transform = Transform3D(Basis(Quaternion(place[4], place[5], place[6], place[7])), Vector3(place[1], place[2], place[3]))
			viewport.add_child(object)
	else:
		var document := load_model(root + "/" + s.model)
		for place: Array in s.get("characters", [[0, 0, 0]]):
			var model := document.generate_scene(states.back()) as Node3D
			viewport.add_child(model)
			model.position = vec(place)
			if s.has("characters"):
				var walk := model.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
				walk.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
				walk.play(walk.get_animation_list()[0])
				walks.append(walk)
	# What the editor's import makes of each mesh, once: a file loaded by a program gets none of it, so it is made here, and its time is not counted.
	var import_start := Time.get_ticks_usec()
	var imported := {}
	for node in viewport.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = node.mesh
		if not imported.has(mesh):
			var pose := rest_pose(node)
			imported[mesh] = import_mesh(mesh, not args.has("--no-lods"), pose.is_empty() and not args.has("--no-shadow-meshes"), pose)
		mesh = imported[mesh]
		node.mesh = mesh
		for i in mesh.get_surface_count():
			var material := mesh.surface_get_material(i) as BaseMaterial3D
			if material:
				material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	import_ms = (Time.get_ticks_usec() - import_start) / 1000.0

	var panorama := PanoramaSkyMaterial.new()
	panorama.panorama = ImageTexture.create_from_image(Image.load_from_file(root + "/" + s.environment))
	var sky := Sky.new()
	sky.sky_material = panorama
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	var environment := Environment.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = sky
	environment.sky_rotation = Vector3(0.0, deg_to_rad(args[args.find("--turn") + 1].to_float() if args.has("--turn") else ENVIRONMENT_TURN), 0.0)
	panorama.energy_multiplier = s.environmentIntensity	# the background's own multiplier darkens the light from the sky twice
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	var world := WorldEnvironment.new()
	world.environment = environment
	viewport.add_child(world)

	var sun := DirectionalLight3D.new()
	var direction := vec(s.sun.direction).normalized()
	viewport.add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, direction, Vector3.UP if absf(direction.y) < 0.99 else Vector3.BACK)
	sun.light_color = Color(s.sun.color[0], s.sun.color[1], s.sun.color[2]).linear_to_srgb()
	sun.light_energy = s.sun.intensity / PI # Godot's energy already holds the pi of the diffuse term
	sun.light_specular = 1.0
	sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	sun.shadow_enabled = s.shadow.cascades > 0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = s.shadow.distance

	for l: Dictionary in s.get("lights", []):
		var light := OmniLight3D.new()
		light.position = vec(l.position)
		light.light_color = Color(l.color[0], l.color[1], l.color[2]).linear_to_srgb()
		light.light_energy = l.intensity / PI
		light.omni_range = l.range
		light.omni_attenuation = 2.0 # the square of the distance
		light.light_specular = 1.0
		viewport.add_child(light)

	camera = Camera3D.new()
	camera.fov = s.fovY
	camera.near = s.near
	camera.far = s.far
	viewport.add_child(camera)
	camera.make_current()
	set_camera(0.0)


func info(type: int, what: int) -> int:
	return RenderingServer.viewport_get_render_info(viewport.get_viewport_rid(), type, what)


func set_camera(t: float, seconds := 0.0) -> void:
	for i in walks.size():
		walks[i].seek(fmod(seconds + i * 0.137, walks[i].current_animation_length), true)
	var keys: Array = s.camera
	var at := t * (keys.size() - 1)
	var i := mini(int(at), keys.size() - 2)
	var f := at - i
	camera.look_at_from_position(vec(keys[i].eye).lerp(vec(keys[i + 1].eye), f), vec(keys[i].target).lerp(vec(keys[i + 1].target), f), Vector3.UP)


# One call per frame. step counts the frames: the warm-up below 0, then the measured ones, then the pictures.
func _process(_delta: float) -> void:
	if s.is_empty() or camera == null:
		return
	if step == -1:
		if wait == 0:
			viewport.get_texture().get_image()
			s["loadMs"] = Time.get_unix_time_from_system() * 1000.0 - OS.get_environment("BENCH_START").to_float() - import_ms
		wait += 1
		if wait <= int(s.warmupFrames):
			return
		viewport.get_texture().get_image()
		cpu = process_cpu()
		wall = Time.get_ticks_usec()
		step = 0
	if step < int(s.frames):
		set_camera(float(step) / (s.frames - 1), step / 60.0)
		step += 1
		return
	if step == int(s.frames):
		viewport.get_texture().get_image() # waits for the GPU
		var ms := (Time.get_ticks_usec() - wall) / 1000.0
		cpu = process_cpu() - cpu
		var result := {"engine": "Godot", "version": Engine.get_version_info().string + " (" + RenderingServer.get_current_rendering_driver_name() + ")", "note": "%d draws, %d triangles, %d in the shadow maps" % [info(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME), info(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME), info(RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)],
			"frames": s.frames, "gpuMs": [], "wallMsPerFrame": ms / s.frames, "processCpuMsPerFrame": cpu / s.frames, "threadCpuMsPerFrame": null, "loadMs": s.loadMs}
		FileAccess.open(out + "/result.json", FileAccess.WRITE).store_string(JSON.stringify(result))
		step += 1
		wait = 0
	if picture == s.pictures.size():
		get_tree().quit()
		return
	set_camera(s.pictures[picture])
	wait += 1
	if wait > 10:
		viewport.get_texture().get_image().save_png(out + "/picture%d.png" % picture)
		picture += 1
		wait = 0
