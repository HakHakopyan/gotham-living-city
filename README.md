# Gotham — Living City

Persistent cinematic 3D city for Android live wallpapers, targeting Nothing Phone (3). Godot 4 / GDScript.

## Design
Fixed city geometry and stable object IDs; dynamic weather, lighting, camera routes, citizens, traffic and fictional crime events. Persistent world state and opt-in local routine adaptation. Original or licensed assets only; no affiliation with DC.

## Development on MacBook M2
Install Apple Silicon Godot 4, open project.godot and press F5 (Godot 4.4+). For Android install matching export templates, Android SDK and compatible JDK. Pin tool versions after the wallpaper integration spike.

## Performance
Stop rendering when invisible, use bounded simulation catch-up, LOD, instancing and adaptive frame rate. Target 24–30 FPS and measure battery impact on real hardware. Android WallpaperService and Glyph Matrix integration require validation.

## Status
First desktop city preview; not yet tested and not a working Android wallpaper or APK. See [preview instructions](docs/preview.md). See AGENTS.md and ROADMAP.md. Never commit secrets or personal routine data. License pending owner decision.
