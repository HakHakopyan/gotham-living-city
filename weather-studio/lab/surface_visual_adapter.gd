class_name WeatherLabSurfaceVisual
extends RefCounted
## Lab-owned visual material only. Not a production material contract.
var material: StandardMaterial3D
var base_color: Color
func _init(target: MeshInstance3D, color: Color) -> void:
	base_color = color
	material = StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.85
	target.material_override = material
func apply(snapshot: Dictionary) -> void:
	var snow := clampf(float(snapshot.get("snow_water_equivalent_mm",0.0))/8.0,0.0,1.0)
	var wet := clampf(float(snapshot.get("surface_water_mm",0.0))/0.03,0.0,1.0)
	material.albedo_color = base_color.lerp(base_color.darkened(0.45),wet).lerp(Color(0.79,0.86,0.94),snow)
	material.roughness = lerpf(lerpf(0.85,0.18,wet),0.92,snow)
