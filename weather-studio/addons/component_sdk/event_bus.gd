class_name ComponentEventBus
extends RefCounted

signal published(topic: StringName, schema: int, payload: Dictionary)

func publish(topic: StringName, schema: int, payload: Dictionary) -> bool:
	if topic == &"" or schema < 1:
		return false
	published.emit(topic, schema, payload.duplicate(true))
	return true
