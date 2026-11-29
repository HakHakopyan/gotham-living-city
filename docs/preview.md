# City preview (v0.1 work in progress)

Use Godot 4.4 or newer for Apple Silicon; the exact version remains to be validated. Open project.godot and press F6 with city/preview.tscn open, or F5 to run the project. Keys 1/2/3/4 select dawn/noon/dusk/midnight; 0 restores the system clock; Space pauses camera motion.

The nine-building block is a fixed, versioned blockout using original primitive meshes and batched windows. The camera follows a continuous 96-second exterior route. The current atmosphere uses distance fog, ambient light, directional light and window emission. Frame cap: 30 FPS. No rain, agents, persistent saves, WallpaperService or Glyph integration yet. Desktop pause notifications stop script processing only, not a proven render suspension. Battery and thermal performance are unmeasured.

From the project directory, with Godot installed:

```sh
godot --headless --path . --script res://tests/preview_checks.gd
godot --headless --path . --quit-after 120
```

On macOS use /Applications/Godot.app/Contents/MacOS/Godot if godot is not on PATH. The checks have not been executed in the authoring environment. Verify mobile renderer startup and camera framing on actual hardware. Keep prod unchanged until reviewed. Next milestone: Android wallpaper lifecycle feasibility spike before investing in detailed assets.
