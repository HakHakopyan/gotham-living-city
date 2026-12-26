# Roadmap

> Long-term feature direction (original prototype version labels are historical, not the current release sequence). For the mandatory current implementation order, acceptance gates and repeat validation, follow [DEVELOPMENT_STAGES.md](docs/DEVELOPMENT_STAGES.md) and [STAGE_VALIDATION.md](docs/STAGE_VALIDATION.md). Do not begin city expansion or simulation milestones before the working live-wallpaper prototype is accepted.

Current engineering track (S01 only): GRAC → prepared resource registry → profile-first CI → measured validation. See [CURRENT_STATE](docs/CURRENT_STATE.md). This track does not advance the product stage or approve the artwork.

- v0.1: Android wallpaper lifecycle feasibility spike; fixed city block, camera paths, day/night lighting.
- v0.2: Rain, fog, lightning and adaptive graphics.
- v0.3: Traffic, citizens, police and fictional crime events.
- v0.4: Versioned saves, event consequences and bounded offline simulation.
- v0.5: Opt-in local routine adaptation.
- v0.6: Android integration and experimental Glyph Matrix support.
- v1.0: Device profiling, thermal and battery tests, release packaging.

Acceptance: stable geography across sessions, no rendering while invisible, graceful low-power fallback, reproducible simulation tests. Battery target <=3 percentage points additional daily drain under a defined test workload, not a measured result.
