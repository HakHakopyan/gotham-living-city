extends Node3D
## Low-poly architectural roof modules built from real tapered geometry.
const Profiles = preload("res://city/architecture_profiles.gd")
var roof_mat: StandardMaterial3D
var trim_mat: StandardMaterial3D
var clock_mat: StandardMaterial3D
var hand_mat: StandardMaterial3D
var hands: Array[Node3D] = []

func _ready() -> void:
	roof_mat = _mat(Color("#343a42"), 0.7)
	trim_mat = _mat(Color("#77716b"), 0.86)
	clock_mat = _mat(Color("#d4bb88"), 0.8)
	clock_mat.emission_enabled = true
	clock_mat.emission = Color("#d5a96f")
	clock_mat.emission_energy_multiplier = 0.55
	hand_mat = _mat(Color("#26262c"), 0.85)

func decorate(building: Node3D, id: String, w: float, d: float, h: float) -> void:
	var style: String = String(Profiles.profile(id).get("style", "flat"))
	match style:
		"gabled":
			_taper(building, Vector3(0, h + 0.3, 0), Vector2(w * 0.94, d * 0.94), Vector2(0.4, d * 0.9), 5.2, roof_mat)
		"mansard":
			_taper(building, Vector3(0, h + 0.3, 0), Vector2(w * 0.95, d * 0.95), Vector2(w * 0.59, d * 0.59), 4.1, roof_mat)
			_box(building, Vector3(0, h + 4.65, 0), Vector3(w * 0.6, 0.5, d * 0.6), trim_mat)
		"clock":
			_box(building, Vector3(0, h + 2.8, 0), Vector3(10, 5, 10), trim_mat)
			_taper(building, Vector3(0, h + 5.3, 0), Vector2(10.5,10.5), Vector2(0.3,0.3), 6.5, roof_mat)
			for angle: float in [0.0, PI * 0.5, PI, PI * 1.5]:
				_clock_face(building, h + 2.8, angle)
		"crown":
			_taper(building, Vector3(0, h + 0.3, 0), Vector2(w * 0.9, d * 0.9), Vector2(w * 0.56, d * 0.56), 3.0, trim_mat)
			_box(building, Vector3(0, h + 4.7, 0), Vector3(w * 0.54, 2.8, d * 0.54), roof_mat)
			_taper(building, Vector3(0, h + 6.1, 0), Vector2(8,8), Vector2(0.25,0.25), 5.9, roof_mat)
		"stepped":
			_box(building, Vector3(0, h + 2.1, 0), Vector3(w * 0.76, 3.6, d * 0.76), roof_mat)
			_box(building, Vector3(0, h + 5.1, 0), Vector3(w * 0.45, 2.4, d * 0.45), trim_mat)
		_:
			_box(building, Vector3(0, h + 0.6, 0), Vector3(w * 0.98, 0.6, d * 0.98), roof_mat)
			_box(building, Vector3(-3, h + 1.7, 2), Vector3(5, 2, 4), trim_mat)
	for sign_value: float in [-1.0, 1.0]:
		_box(building, Vector3(sign_value * w * 0.26, h + 0.8, -d * 0.31), Vector3(0.8, 1.5, 0.8), trim_mat)

func _clock_face(parent: Node3D, y: float, angle: float) -> void:
	var face := Node3D.new()
	face.rotation.y = angle
	face.position = Vector3(0, y, 0) + Basis(Vector3.UP, angle) * Vector3(0,0,5.08)
	parent.add_child(face)
	var disk := CylinderMesh.new()
	disk.top_radius = 1.7
	disk.bottom_radius = 1.7
	disk.height = 0.12
	disk.radial_segments = 24
	disk.material = clock_mat
	var node := MeshInstance3D.new()
	node.mesh = disk
	node.rotation.x = PI * 0.5
	face.add_child(node)
	for i: int in range(12):
		var a: float = float(i) * TAU / 12.0
		var mark := _box(face, Vector3(sin(a)*1.4, cos(a)*1.4, 0.09), Vector3(0.09,0.21,0.05), hand_mat)
		mark.rotation.z = -a
	for length: float in [0.82, 1.25]:
		var pivot := Node3D.new()
		face.add_child(pivot)
		_box(pivot, Vector3(0,length*0.5,0.13), Vector3(0.11,length,0.07), hand_mat)
		hands.append(pivot)

func set_hour(hour: float) -> void:
	for i: int in range(hands.size()):
		hands[i].rotation.z = -hour * TAU / 12.0 if i % 2 == 0 else -fposmod(hour, 1.0) * TAU

func _mat(c: Color, roughness: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = roughness
	return m

func _box(parent: Node3D, p: Vector3, size: Vector3, material: Material) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.position = p
	parent.add_child(node)
	return node

func _taper(parent: Node3D, p: Vector3, lower: Vector2, upper: Vector2, height: float, mat: Material) -> void:
	var a: Array[Vector3] = [Vector3(-lower.x/2,0,-lower.y/2),Vector3(lower.x/2,0,-lower.y/2),Vector3(lower.x/2,0,lower.y/2),Vector3(-lower.x/2,0,lower.y/2)]
	var b: Array[Vector3] = [Vector3(-upper.x/2,height,-upper.y/2),Vector3(upper.x/2,height,-upper.y/2),Vector3(upper.x/2,height,upper.y/2),Vector3(-upper.x/2,height,upper.y/2)]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_material(mat)
	for i: int in range(4):
		var j: int = (i+1)%4
		for v: Vector3 in [a[i],a[j],b[j],a[i],b[j],b[i]]:
			st.add_vertex(v)
	for v: Vector3 in [b[0],b[1],b[2],b[0],b[2],b[3]]:
		st.add_vertex(v)
	st.generate_normals()
	var node := MeshInstance3D.new()
	node.mesh = st.commit()
	node.position = p
	parent.add_child(node)
