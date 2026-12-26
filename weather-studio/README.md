# Weather Studio 0.1.0-dev
Standalone research project, Godot 4.5.1. Open project.godot and run F6/F5 (main scene via F5).
Headless tests from repository root:
```sh
godot --headless --path weather-studio --editor --import --quit
godot --headless --path weather-studio --script res://tests/test_weather.gd
```
W01 prototype uses bounded seeded CPU reference particles and MultiMesh, lit by host lamps. Three depth layers arise from world positions, not yet independently controlled. No actual cinematic capture, GPU particle implementation, clouds, rain, thunder, accumulation or phone benchmark yet. No runtime integration; S01 gate unchanged. Future host adapter supplies visibility, camera anchor, lighting and surface state.

## City integration
The runtime consumes the existing WeatherState and SurfaceWeatherMemory through `addons/weather_studio/core/city_weather.gd`. One representative exposed-ground store feeds wetness and snow cover; fixed diagnostic presets reset it, live weather transitions and clock refresh preserve it. GPU CinematicSnow remains the rain/snow renderer; the adapter supplies intensity, wind, fog and cloud attenuation. Physical steps are bounded at 0.1 s, material refresh at 0.5 s. `test_city_weather.gd` checks subdivision, rain-stop drying, cold snow, melting, mass conservation and invalid inputs. Individual object contact/accumulation, cloud meshes, lightning and independent volumetric effects remain TODO. No physical Mobile or visual acceptance claimed.
