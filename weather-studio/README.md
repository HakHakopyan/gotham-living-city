# Weather Studio 0.1.0-dev
Standalone research project, Godot 4.5.1. Open project.godot and run F6/F5 (main scene via F5).
Headless tests from repository root:
```sh
godot --headless --path weather-studio --editor --import --quit
godot --headless --path weather-studio --script res://tests/test_weather.gd
```
W01 prototype uses bounded seeded CPU reference particles and MultiMesh, lit by host lamps. Three depth layers arise from world positions, not yet independently controlled. No actual cinematic capture, GPU particle implementation, clouds, rain, thunder, accumulation or phone benchmark yet. No runtime integration; S01 gate unchanged. Future host adapter supplies visibility, camera anchor, lighting and surface state.
