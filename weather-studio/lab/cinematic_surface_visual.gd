class_name CinematicSurfaceVisual
extends RefCounted
var material: ShaderMaterial
func _init(target: MeshInstance3D, color: Color) -> void:
	material = ShaderMaterial.new()
	material.shader = preload("res://addons/weather_studio/shaders/snow_surface.gdshader")
	material.set_shader_parameter("base_color",color)
	target.material_override = material
func apply(snapshot: Dictionary) -> void:
	material.set_shader_parameter("snow_amount",clampf(float(snapshot.get("snow_water_equivalent_mm",0.0))/8.0,0.0,1.0))
	material.set_shader_parameter("wet_amount",clampf(float(snapshot.get("surface_water_mm",0.0))/0.03,0.0,1.0))
