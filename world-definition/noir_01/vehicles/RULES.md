# Vehicles — Noir_01

- **Canonical node:** `vehicles`
- **Status:** Existing root board roles preserved; local rules are a documented candidate, not an expansion of approval.
- **Form:** Recognizable functional land, rail, water and air transport; keep real scale and silhouette appropriate to the approved fictional world.
- **Materials:** Painted metal, rubber, restrained chrome and tinted glass; marine and aviation materials where appropriate.
- **Reusable components:** Shared body, cab, wheel/track and lighting interfaces; branch by primary role, not running gear.
- **Visual reference:** Preserve the existing vehicles-v1, conditional vehicles-v2 and candidate vehicles-v3 boards exactly as recorded in [category references](../category-references.md). No new root board replaces them.
- **Art lock:** inherit the complete ancestor chain ([World lock](../visual-direction-lock.md)) and 3403.webp; broad deliberate pigment, deep indigo shadows, local amber light, lilac distance, broken wet highlights. No photoreal grain, plastic, toy proportions or global purple filter.
- **Review:** representative silhouettes and consistent front/rear/side/three-quarter views for individual types; day, lilac dusk, rainy night, snow, thunderstorm, morning fog; missing evidence NOT_RUN. Shared GRAC/DAG/CAS; no new scene placement or APK.

## Mandatory generation and motion rules — all Vehicles (owner decision, 03.12.2026)

These rules are inherited by every civilian and military, ground, rail, water, air and animal-drawn descendant. They govern new Noir_01 candidate authoring, not a claim that the engine already implements them. Keep the approved primary reference and existing world geometry. Do not copy previous off-style finished models into this library as accepted assets. Reuse neutral components only after checking their actual form and appearance against the target; create new geometry/materials where needed. An isolated diagnostic bake may test a candidate against its own available original and ancestors; production adoption stays BLOCKED_REFERENCE until the complete chain is approved. No new placements, gameplay, engineering design of weapons, or stage promotion.

### V01 — Minimal meaningful moving decomposition

- Bake static detail into the largest useful coherent module. Do not split bolts, bearings, individual engine internals or tiny suspension pieces merely because they exist on a real machine. Painted color planes, silhouette, ground contact and visible movement matter more than mechanical complexity.
- A normal four-wheel road vehicle or wheeled tractor starts with **Body, FrontAxle, RearAxle**. Body includes fixed cab shell, hood, lamps, exhaust pipe and chassis detail; required front entry doors remain separate articulated modules (V08). Each axle is a reusable assembly of a beam and wheel instances; each wheel is one baked tire+rim mesh with a rotation pivot. An axle assembly can move vertically and tilt as one unit, while wheel instances rotate independently (and steer where applicable). Never rotate the fixed axle beam with the wheel spin or bake both steering wheels into a single immovable mesh.
- Use the fewest independent transform groups that deliver the visible action. Add an articulation joint, attachment pivot, lift, door, rotor, or other movable part only if it is required by the type's silhouette or visible behavior; front entry doors specified in V08 are mandatory. No generic requirement to implement every effect for every type.
- A tracked vehicle uses body plus left/right running-gear groups, not a fictitious pair of road axles. Bake the track outline, wheels/rollers and broad tread texture; animate belt phase and visible rollers procedurally. Do not simulate every link, tooth or suspension arm. Keep a plausible continuous ground contact and separate left/right signed travel.
- Preserve stable part IDs, local transforms, axes, rest pose, contact points and attachment sockets through Definition -> GRAC/DAG -> prepared asset -> Godot. Author distances in cm and convert to m at the established GLB/runtime boundary; rotations/rates carry explicit units. Validate finite values, nonzero normalized axes, positive radii, bounded travel and no missing/duplicate bindings. A static export that destroys a required pivot is a failed candidate, not an accepted optimization.

### V02 — Reusable data and interfaces

The following are proposed semantic capabilities, not new compilers, mandatory class names or claims of existing implementation. Use the existing generic contracts and composition boundary; do not make a per-vehicle generator or introduce concrete world IDs in shared runtime code.

| Capability | Responsibility |
|---|---|
| Wheel / Axle | Reusable wheel mesh, axle assembly, pivot and steering/contact binding |
| RotaryMotion | Signed rotation/phase driven by actual travel or a powered shaft |
| GroundContact | Bounded terrain contact query and support samples |
| BodyMotion / MechanicalMotion | Separate ground response, engine vibration, body lean and damped transient |
| TrackMotion | Independent left/right belt phase and roller rotation |
| Articulation / Attachment | Optional hitch, steering or working part with bounded motion |
| ExhaustEffect | Optional emitter socket, load/idle profile, wind and lifetime |
| Lighting / Weather / Audio | Existing shared consumers, only when supported and visible; no new per-type engine |

Definition describes only the applicable capabilities, exact prepared refs, local pivots/sockets, support geometry, radii, travel limits, motion ranges, drive state mapping and optional effect settings. Presets may vary visual or motion intensity, never invalidate functional shape. Store immutable prepared part resources in CAS, reuse exact shared meshes/materials, and keep mutable pose, phase, speed, load, engine state and effects out of cached geometry. Bake static pigment/wear/AO within a part; avoid contact shadows across moving joints baked into another part. Use runtime state for weather and emission, not a full scene rebake. Prepared GLB nodes or separate GLBs may be used according to existing supported handoff; preserve transform ownership and validate actual import before claiming support.

### V03 — Ground response and convincing motion

- For each visible ground-contact group sample support height under the appropriate wheel/track positions along the actual path. Reuse the world surface query; bounded ray/height sampling is sufficient for a decorative vehicle. No rigid-body simulation per vehicle is required. A stone or curb must be represented by the sampled surface/collision data before it can affect motion; do not pretend a decorative normal map is a physical obstacle.
- For rigid axles derive center height and roll from the left/right contact targets (limited by travel, tilt and clearance); independent wheel travel is optional when a type actually needs it. For longitudinal support, derive body height and pitch from front/rear or multiple support groups. Keep wheel-ground contact more direct than body motion; body follows a damped target rather than teleporting with the samples. Clamp unreachable travel and avoid ground penetration/visible float, preserve rest offsets. For a stone under one wheel the axle tilts and body follows with a smaller, delayed roll; when the rear crosses, repeat with its own samples. If the surface is outside the permitted traversal envelope, existing path/obstacle policy must stop or avoid it rather than stretching parts.
- Wheel rotation increment is signed traveled distance / effective rolling radius (radians), using each wheel's path where steering makes distances differ. Use accumulated phase, not speed alone; stop at rest and reverse consistently. Do not spin stationary wheels because the engine is running. Track phases follow signed left/right travel; no scrolling unrelated to actual movement. Keep steering separate from spin.
- Use a deterministic bounded time step or analytic update independent of frame rate. Preserve phase on LOD transitions, clamp extreme dt, settle after stop, avoid per-frame unseeded noise and random jumps. Visual-only vibration must not move collision/contact geometry or make the vehicle slide.
- No heavy physical suspension per decorative vehicle. Use a simple damped spring or equivalent bounded interpolation for body height/lean, with separate pitch/roll from support and acceleration. Calibrate per type; not a universal suspension model for all machines.

### V04 — Mechanical liveliness (procedural, not a detailed engine simulation)

Combine three visually distinct layers on the body/visible powered parts: (1) small continuous engine vibration, (2) slower load/surface-dependent sway or lean, (3) brief damped transient at start/stop or obstacle. Maintain a continuous seeded phase; amplitude and frequency respond smoothly to engine on/off, normalized RPM/load and motion state. Never apply a global camera shake or random movement to a parked engine-off vehicle.

For a **wheeled agricultural tractor** only, initial artistic tuning targets: 2–5 mm visible body vibration (0.2–0.5 cm); 5–9 Hz visual frequency, kept below the effective sampling limit; 0.5–2 degrees of body sway; approximately 0.3–0.8 s perceptual settling after a small bump. These are exploratory values, not verified physics, not a mandatory default for cars, trains or ships. Tune against actual normal-distance Godot frames at the mobile frame cadence; avoid aliasing, jitter, toy-like bouncing and exaggerated flex. Use lower amplitude/smoother motion for passenger vehicles, heavier slower response for large machines. Optional exhaust-pipe secondary motion must be subtle and preserve socket alignment; the pipe can stay rigid on the body if no visible gain.

| State | Visible result |
|---|---|
| Engine off / parked | No powered vibration or new exhaust; residual response settles |
| Idle | Wheels stationary; small engine vibration and optional periodic exhaust |
| Moving / reversing | Contact, spin/track phase, body motion and direction agree |
| Acceleration / load | Bounded lean and increased effect only where applicable |
| Uneven surface | Contact follows support, short body transient decays without clipping |
| Stop / restart | Smooth settle, bounded start pulse, no stale particles or phase reset |

### V05 — Effects, style and mobile budget

- Emit smoke/steam only for appropriate powerplants and operating states; the emitter follows the actual exhaust socket, even when the body tilts. Rate/opacity respond to load, engine pulses and weather wind. Use sparse broad painterly puffs, soft edges, controlled indigo/gray pigment, not photoreal soot or opaque clouds. Existing particles dissipate when emission stops. Electric, pedal and passive vehicles do not get fake engine exhaust. Dust/spray/snow depend on surface and weather, not a fixed always-on trail.
- Lamps and other visible effects use shared lighting/weather/material interfaces and explicit states. Audio is optional and separate from visual acceptance; no forced wallpaper sound or new audio pipeline.
- Preserve large painted forms, selective edge accents, recognizable scale and the established Noir_01 light/material rules. Do not bake weather, camera-dependent highlights, detailed moving mechanical shadows or exhaust into the base texture. Use static baked material wear only where it supports the silhouette.
- Bounded emitter counts/lifetimes, shared meshes/materials, distance-based visual simplification and off-screen effect suspension. Far LOD may simplify treads, wheel spokes, vibration or particles while preserving motion silhouette and phase; no simulation of hidden microscopic parts. Never claim mobile performance before measurement on the target device.

### V06 — Family-specific minimums (only relevant capabilities)

| Family | Minimal visible decomposition and behavior |
|---|---|
| Wheeled road / agricultural / construction | Body, actual axle/wheel assemblies (not always two), steering, contact, lean; optional hitch or work pivot |
| Tracked | Body, left/right running gear, belt phase, bounded support and rocking; optional work part |
| Rail | Body and actual bogies/wheelsets; path/rail-constrained motion, signed wheel phase, optional steam/exhaust; no road-style steering |
| Water | Hull and any visibly needed rudder/propeller; buoyancy-like bounded heave/roll/pitch and optional wake; no ground contacts unless amphibious/grounded |
| Air | Fuselage and required visible rotor/propeller/control groups or landing gear; smooth flight lean/attitude and state-dependent effects, no road suspension in flight |
| Personal mobility / animal-drawn | Wheels plus steering/frame/hitch where visible; rider/animal locomotion belongs to the corresponding existing actor system; no fake engine effects |
| Trailers / implements | Passive wheel/contact and hitch articulation; optional powered work motion only when driven by the appropriate state |

Civilian and military transport share the same neutral interfaces, no additional placement, combat mechanics, or real weapon design specifications.

### V07 — Bake and validation gate

For the first small diagnostic batch use only available node-specific originals, explicitly label candidate/missing ancestor approvals, and inspect them before authoring. Prefer a tracked field tractor plus a genuinely reference-backed wheeled vehicle if available; do not silently substitute generic boards for a missing leaf reference. Scope a few models, not the entire taxonomy. Keep the existing street unchanged; isolated diagnostic slots only.

1. Record exact source/reference identities, Definition revision, selected part split, reuse plan and expected visible behavior. Inspect actual new neutral geometry and all sides, proportions, material slots, pivots, rest pose and clearances.
2. Bake new candidate meshes/materials using existing GRAC/DAG/CAS and supported prepared GLB handoff. Test cold/warm reuse and verify resource digests, node/socket mapping, units and import; do not create an alternate compiler. Missing motion contract = BLOCKED_CAPABILITY until supported; do not report an animated model from static GLB.
3. Render actual comparable Godot Mobile/Vulkan views (front/rear/side/three-quarter, normal viewing distance), with reference comparison and existing weather/time matrix. Capture bounded motion for idle, engine off, start, forward/reverse, stop, turn and one-wheel/front/rear obstacle where relevant; test settling, contact error, correct signed phase, effect socket and no inappropriate emissions. Other families use equivalent relevant motion (rail, water, air, work attachment). Check at target frame cadence and multiple dt/LOD states; report missing scenarios as NOT_RUN.
4. Diagnose failures independently: silhouette/proportions, pigment/material bake, prepared export/import, missing pivot/part interface, motion/contact, effects, runtime presentation. Record actual frame and motion evidence hashes and exact input/toolchain; mark REWORK/CANDIDATE/BLOCKED as appropriate. Do not infer artistic acceptance or phone performance from CI, concept sheets, diagrams, static frames or synthetic tests. Keep owner approval and physical-device gates unchanged.

No full-size authoring images are assembly or runtime inputs. Actual authored/baked resources, not the reference pixels, are used by Asset Factory/Render Agent. Storage Manager's compact reference/render comparison is a review aid; no source-original retrieval required on phone.

### V08 — Front entry doors and future driver access (owner-approved scope, 03.12.2026)

For newly authored vehicles with enclosed driver/front-passenger cabins, every front entry door present in the selected type must open and close independently. Conventional two-sided cars use front_left_door and front_right_door; a single-entry cab, sliding door, open vehicle, or other access design follows its actual type and reference. Do not invent a second door or convert sliding access into a swing hinge. No requirement to animate rear doors, bonnet, trunk, windows or interior controls at this stage.

- Preserve a real doorway aperture and a simple opaque/readable cabin interior proxy (floor/back/inner shell as needed); an open door must not reveal solid exterior panels across the opening, empty world through the entire cabin, or disconnected glass. No detailed dashboard, pedals, upholstery, fully modeled seats or instrument mechanisms required now.
- Bake each door as a reusable coherent leaf including its outer/inner broad material planes, frame, window and handle where visible. Do not split trim into tiny moving pieces. Attach it to the body, not the axle; preserve its own stable ID, rest transform and local pivot/axis, or a bounded slide direction and travel. Door and body share the appropriate material/pigment rules. Do not bake across the movable joint.
- The Definition records actual door IDs, entry side, motion type, closed/open limits, local attachment transform and aperture/clearance envelope. Reserve driver_entry_side, driver_seat_anchor, driver_head_clearance and steering_area_anchor as semantic data for later character access; use explicit local coordinate/units and type-appropriate placement. These are authoring contract requirements, not a claim that the current schema/runtime implements these exact fields. No seat animation, character interaction, IK, or boarding logic required now.
- Use the existing/proposed generic bounded articulation capability: closed, opening, open, closing; clamped travel, smooth reversible progress, stable rest pose, no per-door physics simulation. Body vibration/terrain motion carries the doors and their pivots together. Doors remain closed in normal motion unless explicitly commanded for a controlled review. No automatic door operation or new gameplay.
- Before accepting a bake candidate, inspect actual closed/open/intermediate views on every required entry door, verify pivot/slide, local axes, seam and contact clearance, aperture and simple interior, frame/glass alignment, material consistency, independent operation where applicable and repeated open/close without drift. Verify prepared export/import preserves articulation and inherited body transforms; capture actual Godot motion, not just concept art or metadata. Missing implementation/evidence is BLOCKED_CAPABILITY/NOT_RUN; never silently flatten required doors into a static mesh.
- Later, only when needed, replace the proxy with a more detailed interior and use the reserved access anchors for boarding, seating and steering animation. Keep this future work outside the current bake scope.

This decision extends generation rules, not production placement or approval of any reference or finished asset. Existing art, mobile-performance and device gates remain binding.
