class_name RuntimeComponent
extends Node3D

func component_id() -> StringName:
	return &""

func api_major() -> int:
	return 1

func component_start(_context: ComponentWorldContext, _events: ComponentEventBus) -> bool:
	return false

func component_tick(_delta: float, _context: ComponentWorldContext) -> void:
	pass

func component_stop() -> void:
	pass
