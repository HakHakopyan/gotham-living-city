extends Node3D
const Layout = preload("res://city/district_layout.gd")

func _ready() -> void:
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color("#898078")
	stone.roughness = 0.85
	stone.cull_mode = BaseMaterial3D.CULL_DISABLED
	var glass := StandardMaterial3D.new()
	glass.albedo_color = Color("#172a34")
	glass.metallic = 0.35
	glass.roughness = 0.35
	glass.cull_mode = BaseMaterial3D.CULL_DISABLED
	var arch: Array[Transform3D] = []
	for b: Dictionary in Layout.buildings():
		if String(b["id"]) == "old_01" and ResourceLoader.exists("res://assets/generated/old_01.glb"):
			continue
		var x: float = float(b["x"])
		var z: float = float(b["z"])
		var w: float = float(b["w"])
		var d: float = float(b["d"])
		arch.append(Transform3D(Basis.IDENTITY, Vector3(x,0.31,z+d/2+0.12)))
		arch.append(Transform3D(Basis(Vector3.UP,PI), Vector3(x,0.31,z-d/2-0.12)))
		arch.append(Transform3D(Basis(Vector3.UP,PI/2), Vector3(x+w/2+0.12,0.31,z)))
		arch.append(Transform3D(Basis(Vector3.UP,-PI/2), Vector3(x-w/2-0.12,0.31,z)))
	_batch("PortalStone", _portal_mesh(stone, true), arch)
	_batch("PortalGlazing", _portal_mesh(glass, false), arch)

func _portal_mesh(material: Material, trim: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_material(material)
	var inner: float = 1.28
	var outer: float = 1.58
	var spring: float = 2.5
	var z: float = 0.05 if trim else 0.0
	if trim:
		_quad(st,Vector3(-outer,0,z),Vector3(-inner,0,z),Vector3(-inner,spring,z),Vector3(-outer,spring,z))
		_quad(st,Vector3(inner,0,z),Vector3(outer,0,z),Vector3(outer,spring,z),Vector3(inner,spring,z))
	else:
		_quad(st,Vector3(-inner,0,z),Vector3(inner,0,z),Vector3(inner,spring,z),Vector3(-inner,spring,z))
	for i: int in range(12):
		var a: float = float(i)*PI/12.0
		var b: float = float(i+1)*PI/12.0
		var p := Vector3(cos(a),sin(a),0)
		var q := Vector3(cos(b),sin(b),0)
		var c := Vector3(0,spring,z)
		if trim:
			_quad(st,c+p*inner,c+p*outer,c+q*outer,c+q*inner)
		else:
			for v: Vector3 in [c,c+p*inner,c+q*inner]:
				st.set_normal(Vector3.BACK)
				st.add_vertex(v)
	return st.commit()

func _quad(st: SurfaceTool,a: Vector3,b: Vector3,c: Vector3,d: Vector3) -> void:
	for v: Vector3 in [a,b,c,a,c,d]:
		st.set_normal(Vector3.BACK)
		st.add_vertex(v)

func _batch(label: String, mesh: Mesh, transforms: Array[Transform3D]) -> void:
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = mesh
	batch.instance_count = transforms.size()
	for i: int in range(transforms.size()):
		batch.set_instance_transform(i, transforms[i])
	var node := MultiMeshInstance3D.new()
	node.name = label
	node.multimesh = batch
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
