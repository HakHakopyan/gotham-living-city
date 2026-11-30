class_name RuntimeComponentHost
extends Node3D

var context := ComponentWorldContext.new()
var events := ComponentEventBus.new()
var _components: Array[RuntimeComponent] = []
var _ids: Dictionary = {}
var _running: bool = false
var _transition: bool = false

func register_component(component: RuntimeComponent) -> bool:
	if _running or _transition or not is_instance_valid(component) or component.get_parent() != null:
		return false
	var id := component.component_id()
	if id == &"" or component.api_major() != 1 or _ids.has(id):
		return false
	_ids[id] = true
	_components.append(component)
	add_child(component)
	return true

func start() -> bool:
	if _running or _transition:
		return false
	_transition = true
	var started: Array[RuntimeComponent] = []
	for component in _components:
		if not component.component_start(context, events):
			component.component_stop()
			started.reverse()
			for previous in started:
				previous.component_stop()
			_transition = false
			return false
		started.append(component)
	_running = true
	_transition = false
	return true

func _process(delta: float) -> void:
	tick(delta)

func tick(delta: float) -> void:
	if not _running or _transition or not context.visible or not is_finite(delta) or delta <= 0.0:
		return
	_transition = true
	var bounded := minf(delta, 0.1)
	context.simulation_seconds += bounded
	for component in _components:
		component.component_tick(bounded, context)
	_transition = false

func stop() -> void:
	if not _running or _transition:
		return
	_transition = true
	_running = false
	for i in range(_components.size() - 1, -1, -1):
		_components[i].component_stop()
	_transition = false

func _exit_tree() -> void:
	stop()
