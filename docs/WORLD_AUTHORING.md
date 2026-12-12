# World authoring contract — reference-first

This is a universal process; it never selects an artistic style, era, palette, location or asset. All world-specific choices are versioned content in the selected Definition. The active world and task are selected by [CURRENT_STATE](CURRENT_STATE.md); the engine accepts them as inputs, not defaults.

## 1. Before creating or materially changing a world

```mermaid
flowchart TD
    A["World purpose and scope"] --> R["Reference set<br/>positive / negative / category roles"]
    A --> F["Art rules<br/>forms, materials, scale, light, weather"]
    A --> M["Architecture map<br/>modules, data flows, ownership"]
    R --> H{"Human approval"}
    F --> H
    M --> H
    H -->|Approved version| D["Versioned world Definition and contract"]
    H -->|Changes requested| A
    D --> G["Existing generic assembly / runtime"]
    G --> E["Actual evidence / all conditions"]
    E -->|REWORK| D
    E -->|Candidate| V["Required human / device acceptance"]
```

- Establish positive and negative visual references, category-specific roles, provenance, immutable source identities and access to full originals. A concept is not a real engine frame or automatically a licensed production texture.
- Define world-specific form, materials, palette, detail scale, environment, object families and complete canonical weather/time matrix. Keep geometry, appearance and runtime state separately versioned; reuse generic assembly.
- Draw the world architecture map before implementation: system and content boundaries, ownership, data flows, integrations, planned versus implemented paths. Keep the shared [Architecture Map](ARCHITECTURE_MAP.md) independent of any world.
- Obtain recorded approval of the reference set, visual rules and architecture scope from the project owner or a human reviewer explicitly delegated by the owner for that scope. Record role, decision, date, evidence link and exact approved document identities. The agent cannot approve itself or invent delegation. Existing approved architecture scope may be documented without a new approval when boundaries are unchanged; label the diagram as derived documentation rather than claiming that the human inspected its exact bytes. New scope or revised direction requires human approval.
- While approval is pending, allow exploratory concepts and independent authorized technical work only; no promotion of an unapproved direction. An unavailable source is BLOCKED_REFERENCE. Do not request routine approvals for reversible implementation choices inside the approved contract.

## 2. Maintain the contract

Keep the reference registry, art rules, world architecture map and evidence in the selected Definition directory. A structured world-authoring manifest pins them and the active direction invariants. Update the general architecture map only for actual shared architecture changes; update the world map for content-specific changes. Keep historical versions and rejected references for comparison. No silent replacement of approved sources.

### Hierarchical reference library (mandatory)

```mermaid
flowchart TD
    W["World rules and reference"] --> F["Category sheet + local rules"]
    F --> S["Subgroup sheet + local rules"]
    S --> T["Concrete type sheet + local rules"]
    T --> V["Variants / assembly recipes"]
    T --> Q["Review entire ancestor chain"]
```

Every active node, including intermediate groups and leaf types, owns a versioned full-resolution reference sheet and local rules. Store original bytes in its reference directory, with provenance, identity hashes, role, approval and version; keep candidates and rejected examples separate. Root category sheets remain valid across all descendants. Child rules refine, never override the approved ancestor constraints; a conflict requires explicit human resolution. No arbitrary depth limit. Subdivide by semantic function and genuine appearance differences; variants need not become new types. Maintain a world-specific tree/coverage registry pinned in the world contract. Missing or unapproved node/ancestor references block production adoption (BLOCKED_REFERENCE); permitted exploratory reference creation does not grant asset approval. A parent board alone is not evidence that a leaf has its own reference. Inspect the complete chain and validate each accepted asset under the canonical weather/time matrix. Keep the shared compiler, data contracts, material library and runtime independent of the taxonomy.

The existing documentation validator checks the selected `reference_hierarchy` document transitively: its two-space fenced `text` taxonomy trees use a trailing slash for branches; exact local rule tables use `Node document | Git blob` and matching relative `RULES.md` links and Git blob identities. Every tracked local rule in the selected Definition must appear exactly once, belong to the taxonomy and have its ancestor rule pins. Missing node rules remain uncovered; a valid inventory is not proof of approved sheets, complete reference chains or artistic merit. A selected Definition with tracked local rules cannot omit the hierarchy pin. This is a read-only documentation check, not an additional compiler or runtime dependency.

### Multi-view reference completion (mandatory)

Owner decision 2026-12-12. Before modeling or adapting any asset or scene, identify missing visual information that prevents a coherent, view-independent 3D result. If the existing approved references do not determine the shape, proportions, hidden surfaces, construction, or required articulation, first draw the missing reference views rather than guess geometry during assembly.

- Generate a consistent turnaround of the same subject and revision: front, rear, left/right, top and three-quarter views as needed. Use aligned orthographic views and explicit scale or dimensions where form must be resolved. Add bottom, interior, section, detail and open/closed or articulated states only where they clarify required geometry or motion. Simple assets with sufficient existing references need no redundant sheets.
- Preserve the approved ancestor references, visual style, silhouette, proportions, material identities and stable design across all views. For a fixed street or building, preserve the approved layout and placement; use the existing geography as the common reference. Resolve conflicting views before modeling. Generated drawings are design candidates, not measurements of an existing source model or proof of its geometry.
- Save the original supplemental sheets and their version, SHA-256, subject/variant, view labels, provenance and approval scope in the existing node reference registry; update its local rules where needed. Do not silently overwrite an approved sheet or substitute a new artistic direction. Existing approval rules still apply; routine supplementary design work within approved scope requires no redundant approval request, but cannot bypass a missing mandatory approved reference chain.
- Use the resolved multi-view set to guide source-model selection, offline adaptation or authorized custom modeling; compare the actual prepared model from corresponding views before proceeding to scene assembly and required visual acceptance. Missing essential information that remains unresolved is BLOCKED_REFERENCE. Source Asset First, immutable prepared resources and existing technical/art/device gates remain unchanged.

### Break down the reference before authoring

Start each asset with a breakdown of the original reference in the corresponding Definition node. On a shared sheet, mark objects and connect each one to its Definition node. For an individual object, mark the parts that determine its silhouette, assembly, material or behavior. Use the same part ID when it appears in more than one view.

Record the reference identity, view crops, visible part regions and available camera landmarks. For each important part, describe the visible shape, construction and finish. Mark inferred or hidden details and record light, reflections and weather as separate observations. Keep image coordinates tied to the exact reference image. Record physical dimensions with units and a source. Identify candidate measurements and approved size constraints separately. Bind each part to a versioned material variant in the [Material Library](MATERIAL_LIBRARY.md).

Complete the material breakdown for the whole assembly before editing its parts. List each visible finish and the source view used to inspect it. Record hidden materials with their supporting references when they affect the model. Review the assembled silhouette and the relative coverage of the materials before tuning individual colors.

Use the breakdown to compare donor models, brief adaptation and review rendered frames. Fit the review camera to the reference landmarks. Keep that framing across revisions and preserve each candidate's proportions during alignment. Preserve the reference and render identities so a reviewer can point to the same part and view again. The [local Blender authoring tools](examples/reference-review/README.md) resolve the breakdown into a part card, keep object bindings in the scene and run the fixed-camera review from the sidebar.

### Review the whole asset before editing parts

Start with the complete asset and the original reference in at least two distinct views. Compare the outer silhouette, main proportions, major masses, relative placement and support points. Group changes by how they affect the assembly. For example, inspect the chassis, tank and wheels together before deciding where a motorcycle saddle belongs. Apply the same approach to architecture, props, vegetation and characters using their own references and supports.

Keep the review hierarchy with the Definition. Use the same part IDs as the breakdown and give each leaf one parent. For a street fragment, start with the whole scene, then inspect buildings, façades and visible elements such as windows. Select groups in the fixed scene frame to check their relationship to neighbors. Group outlines combine visible member outlines. Use group measurements only when the view aligns and all its members are annotated.

When the outline or several major groups diverge, mark the assembly REWORK. Revise the underlying layout or choose a more suitable source before tuning isolated parts. Moving a small detail to compensate for a discrepancy elsewhere leaves the assembly unresolved. After a layout revision, repeat the whole-object review with the same cameras before refining parts.

A local part comparison records the effect of one edit. Use it as diagnostic evidence alongside the whole-object report. After changing a part that affects the silhouette, proportions, attachment or clearance, review it again in the complete asset. The [assembly review command](examples/reference-review/README.md#review-a-complete-asset) flags groups to inspect. Artistic decisions use the actual views and current reference.

### Iterate on the Blender workbench

Use the shared workbench for objects, façades and street scenes. Start with a complete view of the subject and keep relevant neighbors in the context. Save the starting revision and its diagnostic cameras. After each geometry edit, check the affected parts and neighbors, then use a grayscale sketch and silhouette to review shape, proportions and placement. Capture the affected views. For a change to the overall shape, proportions or placement, start with the whole subject in at least two views before zooming into parts.

When only the candidate changes, reuse the saved baseline frames and cameras and capture a fresh candidate. Refresh the baseline when its inputs or framing change or when it lacks a required view. If either revision is clipped, check both revisions in a shared view that contains them. See the [workbench commands](examples/reference-review/README.md#use-the-authoring-workbench).

Workbench cameras give a consistent before-and-after view. Use the reference-aligned assembly review to judge fidelity to the original. Use neutral light to judge materials and the approved world conditions for acceptance. Measurements, clearances and poses follow the geometry checks below.

For a change to how parts fit together, keep a close-up sketch of the assembly as acceptance evidence. Label the mating parts and compare before and after at the same scale. Add a section through the joint when exterior views hide the fit. Check that the visible edges meet as intended and identify planned contact separately from interference. If the sketch exposes a broken joint or a protruding edge, correct it and repeat the check before accepting the change. See [section sketches](examples/reference-review/README.md#section-sketches).

### Bind parts and check geometry

Before editing a part, bind its Definition ID to the editable source. Use a separate mesh for independently replaceable or moving parts. Use a named face region when a donor mesh needs to stay whole. Save the source mapping once, keep stable IDs across Blender object renames and recheck the region when topology changes. Use material slots for finish assignments and face bindings for geometry selection. Treat ambiguous or missing bindings as work to resolve before editing.

After a geometry edit, check the changed part and its affected neighbors in the offline tool. List any required bounds, clearance limits and intentionally touching surfaces with the asset. Run the inexpensive checks before rendering. Reuse a passing result across reports only when the scene, bindings, check inputs and pose match. Check relevant poses independently when articulation can change the result. A surface check describes the evaluated geometry in one pose. Contained shells require a separate check. Save the exact scene and review inputs with the result.

For buildings, reuse parametric assemblies for recurring openings, stairs, landings and their supports. Check faces intended to share a plane, clearance through openings and the endpoints of every connecting flight on the evaluated geometry. Capture affected joints from a fixed neutral view before the lit scene. Use the [façade authoring paths](ART_PIPELINE.md#build-façade-walls-and-fit-reusable-parts) to build the wall and fit reusable details to it.

Use the [Blender API commands](examples/reference-review/README.md#geometry-checks) for repeated edits and captures. The same geometry checks run before a configured review from the sidebar.

### Compare contours and colors

For a part whose silhouette matters, trace its visible outline in the original reference. Save the outline with the part ID, view and exact source SHA-256. A bounding rectangle helps locate a part. Use the actual outline to measure visible width, height or area. Store several comparable views for depth and thickness. Read physical dimensions and volume from measured 3D geometry with a known scale.

Fit the camera once. Before reporting numbers, check the alignment on landmarks held out of the fit and record their error against the view tolerance. Show qualitative differences for views outside tolerance or without an independent check. Keep occlusions in the masks. Save the model and camera identities, the reference outline, and separate areas visible only in the reference or only on the model. The [Blender contour review](examples/reference-review/README.md#contour-review) implements this local diagnostic.

Use the same part region to compare shadows, midtones, highlights and spatial transitions. Leave out occluders and mixed boundary pixels. To judge whether a color edit moved closer to the reference, use one shared interior region across the reference, the baseline and the candidate. Keep the scene lighting controls fixed between baseline and candidate and record any difference. Compare material samples under fixed neutral light, and inspect appearance under the approved world lighting separately. Pixel colors from a lit illustration describe the image. Base color and surface response come from the versioned material variant. Use the [part review command](examples/reference-review/README.md#review-one-changed-part) to run affected checks, outline comparison and masked palette review together. Report limited or absent color samples when the shared visible region is too small.

When the reference bytes change, invalidate masks, measurements and color samples tied to the old image. When the model, camera or comparison settings change, regenerate the affected comparison. Keep old evidence with its original identities and mark it as historical. Use side-by-side previews and bounding rectangles for qualitative review. Require masks and verified alignment for numeric size or color claims.

### Source Asset First (mandatory)

Owner decision 2026-12-03. Reference-first defines the artistic target; source-first defines how complex geometry is obtained. Both are required. A reference image, an unrelated attractive model or a successful primitive bake is not an acceptable production source.

1. For complex organic and mechanical forms (people, animals, plants, transport and machinery), first search for suitable existing licensed geometry. Evaluate actual downloadable editable bytes, proportions, silhouette, style/era compatibility, topology, normals/UV, texture and polygon cost, and the required rig or moving parts. Select a coherent model or meaningful authored modules; do not generate these forms from an assembly of boxes, cylinders, spheres or other primitives. A simple proxy may be used only for a separately identified technical test and never substituted for a production candidate.
2. Record creator, source URL, exact version/commit or immutable asset ID, SHA-256, license and attribution, modification and redistribution permissions, and source/derived inventory. A repository's code license does not establish a model's license. Unknown, incompatible or unavailable rights/bytes = BLOCKED_ASSET; do not download through unauthorized channels or publish restricted source/derived files. Use explicitly licensed or original content only; keep required attribution with deliverables.
3. Inspect the actual source geometry and articulation before baking. Preserve meaningful shape; adapt palette, proportions where necessary, material mass, normals, topology and LOD offline in Blender or equivalent approved authoring tooling. Keep only the moving parts, sockets, collision/rig and support interfaces that the type needs. Do not destroy them by merging or simplification. No new per-type compiler or full mechanical simulation.
4. Bake and validate immutable prepared components, record their exact identities and source provenance; use existing supported export/handoff, GRAC/DAG and CAS for assembly, variations and reuse. Keep runtime motion and effects separate from the baked geometry. Missing rig/import/animation support = BLOCKED_CAPABILITY, not a static substitute represented as complete. No implicit Blender in normal consumers or phone-side original download.
5. If no suitable model is available, record why and prefer another genuinely available source. Coherent custom offline artistic modeling is an exception where justified; the prohibition on primitive-built substitutes for complex families remains. Architectural assemblies may use reusable, aesthetically reviewed authored components; genuinely simple objects or appropriate geometric elements may use procedural geometry only where real previews establish suitability. No mass production from a failed pilot.
6. Review actual prepared imports and comparable engine frames/motion against the selected reference, with existing stage and device gates. Keep geometry, source license, technical validation and artistic acceptance separate. Do not promote an asset solely because the source is high-quality or the build passes.

### Reference delivery and component independence (owner decision 2026-12-03)

Full-resolution immutable reference originals belong to the authoring library only. Use them for human/authoring analysis, reference creation and visual acceptance; they are not textures or inputs to runtime or deterministic asset assembly. Asset Factory consumes Definition, presets, material resources and prepared components through the existing GRAC/DAG/CAS pipeline. Render Agent consumes runtime packages, not authoring images. Storage Manager receives compact navigation previews, local rules and optional explicit pairs of reference previews with actual render previews. No phone-side retrieval or cache for full originals is required. Existing verified archives and data must not be deleted or silently replaced.

Keep source SHA-256 and derivative SHA-256 distinct; retain semantic role, approval and provenance, and never approve an original or a generated asset on the basis of its derivative. The selected delivery profile must respect existing expanded archive, inventory and private-cache bounds. Comparison pairs carry exact world/runtime identity, variant, view and condition, and actual frame source digest. No filename guessing, automatic aesthetic approval, or requirement for Asset Factory/Render Agent to consume reference images. Content-only updates do not require new APKs. Profile-specific numbers and the actual producer/consumer status belong to the selected world and consumer contracts.

## 3. Validate

Read original references and previous actual frames before proposing visual changes. Review actual matched views and motion across the entire canonical condition matrix, including supported transitions; missing evidence is NOT_RUN/BLOCKED, any hard visual regression is REWORK. Green CI, metrics, generated concept art and metadata validation do not establish aesthetic or physical acceptance. Existing stage, safety, device and release gates are unchanged. The documentation validator checks manifest structure, tracked file identities and active-state consistency; it cannot authenticate human decisions or see images.

See [Definition Independence](DEFINITION_INDEPENDENCE.md), [Art Pipeline](ART_PIPELINE.md), [stage gates](DEVELOPMENT_STAGES.md) and [component ICD](COMPONENT_BOUNDARIES.md).


## Review a street in play

Author the road as an axis with paired offsets in metres at each cross-section. Derive the road polygon and both edges from the same sections so paving and curbs follow the curve. Store the pedestrian path, driveways and bridge crossing as separate routes. The offline [cross-section diagnostic](../tools/visual/gameplay_playtest/road_sections.py) calculates both edges from explicit section inputs. Keep the approved origin, IDs and street geometry in the selected Definition.

After changing a passage, verify ordered checkpoints, the surface at the goal and camera clearance in the [Godot playtest](../tools/visual/gameplay_playtest/README.md). Attach the changed-input summary, exact hashes and only the frames that answer the review question. For artistic comments, use the existing frame and reference pair.
