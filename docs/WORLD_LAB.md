# World Lab — isolated visual validation

World Lab is a bounded diagnostic environment, not a second production generator or a new approved stage. Use the active world Definition, exact prepared inputs and capture contract from [CURRENT_STATE](CURRENT_STATE.md). Never revive a retired content fixture as an artistic target.

## Diagnostic loop

```mermaid
flowchart TD
    A["Approved world contract"] --> B["GRAC preview / prepared inputs"]
    B --> C["Existing diagnostic scene / Godot"]
    C --> D["Actual views + motion + all conditions"]
    D --> E["Technical receipt + visual review"]
    E -->|REWORK| B
    E -->|Candidate| F["Required acceptance gates"]
```

- Use approved geometry, camera-independent light/weather, stable IDs and exact resource identities. Existing capture tools and explicit job configuration only.
- Review neutral geometry and appearance, then complete canonical weather/time conditions, relevant transitions, close/distant and all-sided views and movement. For A/B fix geometry, camera, actor/weather state, toolchain and all unrelated inputs.
- Isolate light/material/atmosphere effects where needed; actual PNGs and metadata are mandatory. Do not infer reflected geometry or mobile performance from conceptual or desktop evidence.
- Missing/corrupt resource = BLOCKED_ASSET; missing reference = BLOCKED_REFERENCE. An incomplete render or untested state is NOT_RUN/BLOCKED, not PASS.
- No new renderer, duplicated compiler, new geography, app or release without explicit scope approval. [Art Standard](WORLD_LAB_ART_STANDARD.md), [Art Pipeline](ART_PIPELINE.md), [stage gates](DEVELOPMENT_STAGES.md) and [World Authoring](WORLD_AUTHORING.md) remain mandatory.

Historical laboratory commands and experiments remain in Git and [STAGE_VALIDATION](STAGE_VALIDATION.md); the current executable paths are in [COMMANDS](COMMANDS.md) and CURRENT_STATE.
