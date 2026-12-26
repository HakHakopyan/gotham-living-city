# Blender tools for authoring against a reference

Use the World Factory sidebar to apply the Definition to an existing Blender scene. Select a part to inspect its reference notes, measured dimensions, material variants and linked objects. The card keeps lighting observations separate from material values.

The tools work on a local copy. The author chooses the mesh and confirms which changes to apply.

## Use the World Factory Blender MCP

The local MCP exposes the same Definition, saved Blender scenes and diagnostic reports to an agent. The workspace holds the input files and the output runs. Set `WF_CHECKOUT` to the checkout path, `WF_WORKSPACE` to an absolute directory containing the checkout and job inputs, and `BLENDER_BIN` to the Blender executable. The launcher uses `uv` and the MCP SDK version pinned in the script.

```sh
codex mcp add world_factory_blender -- uv run --script \
  "$WF_CHECKOUT/docs/examples/reference-review/mcp_server.py" \
  --workspace "$WF_WORKSPACE" --blender "$BLENDER_BIN"
```

Open a Codex session with the MCP enabled. Pass paths relative to the workspace or absolute paths inside it. Use a saved `.blend` for operations that read geometry or render a candidate. The server starts Blender in the background. Each Blender run writes diagnostics to a new directory under `.world-factory-mcp` in the workspace.

| Tool | Result |
| --- | --- |
| `inspect_definition` | Read the hierarchy, stable Definition IDs and reference coverage for the requested node. |
| `inspect_scene` | Inspect bound Blender objects or face regions for a node and see their world-space bounds and available bindings. |
| `inspect_mesh_islands` | Locate disconnected regions in a shared mesh using its stable object ID. Filter by `bounds_cm` with world-space minimum and maximum corners. The result includes material counts and a selection file tied to the scene hash. |
| `check_geometry` | Run the job's physical checks in the saved pose. Use `changed` to limit the run to affected checks. |
| `review_candidate` | Run the whole assembly review on the fixed cameras. A selected node focuses the resulting report when the spec has a group tree. |
| `preview_workbench` | Capture diagnostic standard views. A full pass also prepares editable workbench scenes. |
| `edit_workbench` | Preview a pinned transformation or apply it to a new saved scene. |

A large scene inspection returns a preview of each part's bindings and the path to the complete result. Check geometry before rendering when the job defines physical constraints.

For a motorcycle, inspect `fuel-system` or `powertrain`. For a street fragment, start with the whole scene and select a building or façade ID reported by `inspect_definition`. Use the same job, review spec and saved candidate across calls. Surface measurements, view alignment and coverage follow the existing review rules.

## Use the authoring workbench

The workbench prepares an editable Blender scene with metric guides, cameras, neutral light and separate subject and context collections. The object, facade and street profiles choose standard views from baseline geometry. Both revisions use the same camera placement. These frames diagnose shape and placement. The existing assembly review, when supplied, keeps its own reference alignment and group selection.

Generate the reusable template once with Blender 4.2 or newer.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python docs/examples/reference-review/workbench.py -- \
  --template --out "$WORKBENCH_TEMPLATE"
```

Open the template in Blender or request `preview_workbench` through the local MCP. Supply the existing job, the two saved scenes, the subject collection and a profile. Add a context collection when a neighbor belongs in the frame. The `draft` preset draws a grayscale sketch and a black-and-white silhouette from geometry. Use `form` for shaded clay and `material` to see actual material assignments under neutral light. Standard framing uses one metre per Blender unit. A different input scale is rejected before preparation.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python docs/examples/reference-review/workbench.py -- \
  --job "$REVIEW_JOB" --baseline "$BASELINE_BLEND" --candidate "$CANDIDATE_BLEND" \
  --subject-collection "$SUBJECT_COLLECTION" --profile object --preset draft \
  --template-file "$WORKBENCH_TEMPLATE" --out "$WORKBENCH_OUT"
```

Open `index.html` to compare frames. A full pass writes `candidate.blend` for further editing. Pass the pinned assembly receipt as `--reference-report` on the CLI or `reference_report` in MCP to link a group report for the exact candidate, job and reference. In the group report, select an element and open **Разметить кадр**. Draw the desired contour, drag an arrow from the current position to the desired position, or add a comment to the element. Save the notes as JSON to share or reopen them. The file pins the element, selected view, frame, crop and scene. Reopen notes against the same report to recover their original positions.

For the next candidate, set `reuse_baseline` in `preview_workbench` to the path of a previous `workbench.json`. On the command line, pass it with `--reuse-baseline`. Keep that report with its baseline PNGs. In `draft` mode, the workbench reuses the saved baseline frames and cameras, draws the new candidate and writes a new report. Continue editing the candidate scene you supplied.

Run a full preview when a requested view is missing, a saved frame has changed, or the baseline setup has changed. Reuse verifies the job, baseline scene, template, reference, profile, collections, cameras, Blender and the workbench scripts. Refresh the baseline after a change to linked geometry as well, even when the baseline `.blend` itself has the same bytes. Run `check_geometry` separately for the affected parts after a geometry edit. See [the iteration rules](../../WORLD_AUTHORING.md#iterate-on-the-blender-workbench).

`edit_workbench` inspects a pinned edit plan by default. Applying it writes a new scene. A plan uses the source SHA, stable object ID, selection and a translation or scale about an explicit world-space pivot. Face selections use a pinned island file or fingerprinted face attribute. Shared boundary vertices and changed pins stop the edit. Geometry checks and art review run separately on the resulting revision.

### Section sketches

Use a section sketch to inspect a joint whose edge or contact is hidden in the exterior view. The job defines the parts by stable object IDs or object names, with optional material filters. Each cut defines a world axis, position in metres, screen axes and drawing limits. The output shows before and after at the same scale and records both scene hashes.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python docs/examples/reference-review/section_sketch.py -- \
  --job "$SECTION_JOB" --before "$BASELINE_BLEND" --after "$CANDIDATE_BLEND" --out "$SECTION_SVG"
```

Inspect the outlines alongside the close-up and use the physical checks for clearance and contact.

## Compare color relationships

Use the [Ruby color review](../../../tools/visual/README.md) with exported frames and visible-region masks. Compare a part to a neighboring surface within each image when the reference and render have different perspectives. The Blender tools supply geometry and masks.

## Open the sidebar

Install the add-on ZIP from Blender Preferences → Add-ons → Install from Disk, then enable **World Factory | Reference Authoring**. The ZIP contains this directory's `__init__.py`, `card.py`, `palette.py`, `panel.py`, `render.py`, `geometry.py` and `clearance.py` inside a folder named `world_factory_reference`.

Open an editable Blender scene. Press **N** in the 3D View, choose **World Factory** and open the local job JSON. Select the part, then use **Bind Selection** to bind selected Blender objects or **Select and Frame** to zoom to the existing binding. **Isolate Part** opens the selected objects in a local view. Exit isolation to return to the whole scene. Overrides are saved with the scene.

The panel lists the referenced material for each role. Choose a prepared Blender material with the corresponding `definition_ref` custom property. **Prepare Swatch** creates a simple material from the pinned Definition color, metallic and roughness values for quick comparison. Use **Apply to Mapped Slots** to assign it to the explicitly configured slots. A material that depends on maps or additional parameters needs a prepared Blender material.

Choose an existing output parent folder and click **Snapshot and Compare**. After the first save of a working scene, this also captures unsaved edits as a separate `.blend` alongside the report. Open the reference or report from the sidebar. The report shows the reference, the previous scene and the new snapshot, with a shared grid and selectable part regions. The receipt contains source and frame SHA-256 values.

## Local job

Paths are relative to the job JSON. The breakdown and optional dimension profile use the existing Definition fields. The dimension profile pins its breakdown and material family files. An optional `reference_evidence` path and SHA-256 entry points to the existing gradient report. Spatial color steps appear only on parts matched to the exact reference image. The size of an earlier model stays labelled as a measurement.

```json
{
  "label": "Entry door",
  "breakdown": "../definition/entry.breakdown.json",
  "dimensions": "../definition/entry.measurements.json",
  "baseline": "entry-approved.blend",
  "cameras": "entry-cameras.json",
  "bindings": {
    "frame": {
      "action": "change",
      "note": "Check the darkness of the painted frame.",
      "objects": ["DoorFrame"],
      "material_slots": {
        "coating": [{"object": "DoorFrame", "slot": 0}]
      }
    }
  }
}
```

Supported action hints are `keep`, `change`, `add`, `remove` and `unmapped`. These come from the human-authored job. The tool preserves parts without scene bindings in the card. Material roles and zero-based slots must be mapped explicitly. Keep an unsegmented donor assembly as a shared mesh until its parts can be identified reliably.

The camera JSON uses view IDs and landmark names from the breakdown. Bind each landmark to an object origin via `{"object_id": "door-frame"}`, or specify a world point in metres. Existing jobs may continue to use an object name as a string. The direction vector points from the subject to the camera.

```json
{
  "profile": {
    "direction": [0, 1, 0],
    "landmarks": {
      "base_center": {"object_id": "base-review-anchor"},
      "top_center": {"object_id": "top-review-anchor"}
    }
  }
}
```

Choose stable anchors such as contact points or pivots. The utility fits translation and a uniform scale to the baseline and reuses them for the candidate. A shifted anchor stays shifted. Inspect the reported pixel offsets when the drawing and orthographic view diverge. Use the same coordinates, studio lighting and color management for both scenes. The local report is diagnostic. Storage Manager's phone comparison requires actual frames bound to an exact runtime package.

## Geometry checks

Use the [shared authoring rule](../../WORLD_AUTHORING.md#bind-parts-and-check-geometry) when changing geometry. Apply stable tags once in the authoring scene. The helper `tag_object(obj, object_id)` records the ID on the Blender object. For a merged source, `tag_faces(mesh, attribute, face_indices)` stores a reviewed selection as a Boolean Face attribute. Keep the saved scene and binding together. The checker resolves tags across object renames and reports missing, duplicate or empty bindings.

Add a `geometry` list to each checked part in `bindings`. Use the same part ID as the reference breakdown. A binding with just `object_id` selects the whole mesh. `expected_faces` optionally checks the base mesh selection. Use evaluated geometry for the actual check.

```json
{
  "bindings": {
    "frame": {
      "geometry": [{"object_id": "door-frame"}]
    },
    "handle": {
      "geometry": [{"object_id": "door-hardware", "face_attribute": "wf_handle", "expected_faces": 24}]
    }
  },
  "geometry_checks": {
    "bounds_cm": {"frame": {"z": [195, 220]}},
    "clearances": [{"parts": ["frame", "handle"], "minimum_mm": 4}]
  }
}
```

The example shows the job fields to add. Set actual limits for the asset, measured in centimetres for world XYZ extents and millimetres for clearance. List pairs of surfaces that must stay apart. Review intentional contacts separately. The check finds touching surfaces, crossings and gaps below the limit for the scene's current pose. A pass has no measured distance above the limit. Fully contained shells require another check. For moving parts, run each required pose separately.

Before rendering, check the saved candidate. Repeat `--changed` to include multiple parts, or omit it to check all configured constraints. Each report identifies the scene, bindings, limits and result. A failed check writes the diagnostic and exits with an error.

```sh
blender -b "$CANDIDATE_BLEND" --factory-startup --disable-autoexec --python-exit-code 1 \
  --python docs/examples/reference-review/geometry.py -- \
  --job "$REVIEW_JOB" --changed frame --out "$GEOMETRY_REPORT"
```

Pass `--check-job "$REVIEW_JOB" --changed frame --view profile` to the render command below to check the affected geometry before taking a profile image pair. Repeat `--view` for several views. Omit it for all camera bindings. The sidebar also runs the geometry profile if the job contains one. On failure it writes the reason to the run log before starting a render.

## Contour review

Use the [shared rule](../../WORLD_AUTHORING.md#compare-contours-and-colors) to compare visible shape. The [motorcycle pilot](../../../world-definition/noir_01/vehicles/civilian/personal_mobility/motorcycle/references/candidates/motorcycle-v1.contours.json) shows the outline format. The file pins the exact reference image and part IDs. For each view it defines polygons in original-image pixels, held-out landmarks separate from the fit, and a pixel tolerance. `include` joins polygons and `exclude` subtracts holes.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python docs/examples/reference-review/contour_review.py -- \
  --job "$REVIEW_JOB" --spec "$CONTOUR_SPEC" \
  --candidate "$CANDIDATE_BLEND" --out "$CONTOUR_OUT"
```

Open `index.html`. Amber marks areas visible only in the reference, blue marks areas visible only on the model, and the light overlay shows shared pixels. The receipt pins the inputs and records the holdout error. Referenced PNGs contain the reference and model masks separately on the same pixel grid. A view beyond tolerance still has an overlay. Its numeric difference fields stay empty.

The tool uses the evaluated orthographic surfaces and accounts for opaque occlusion. Use it for these visible surfaces at the selected pose. Materials, transparency, volume effects and instances need separate review. Reported widths and heights are projected pixels. This step does not sample colors from the model.

## Review a complete asset

Start here before choosing part edits. Use a collection containing the authored subject meshes and curves. The [assembly spec](../../../world-definition/noir_01/vehicles/civilian/personal_mobility/motorcycle/references/candidates/motorcycle-v1.assembly.json) pins the reference, two distinct views, outer outlines and major layout groups.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python docs/examples/reference-review/assembly_review.py -- \
  --job "$REVIEW_JOB" --spec "$ASSEMBLY_SPEC" --candidate "$CANDIDATE_BLEND" --out "$ASSEMBLY_OUT"
```

Open `index.html`. Select the subject, a group or a part to highlight its outline across all views. The original framing is kept on the reference, scene render and overlay. Groups highlight all bound model parts. The difference overlay uses only members annotated on the reference. The report shows both counts. A partial group stays visual. Numeric differences require complete group coverage and an aligned view. The [shared rule](../../WORLD_AUTHORING.md#review-the-whole-asset-before-editing-parts) determines when to revise the assembly. Treat the report as a diagnostic alongside inspection.

Pin the [group hierarchy](../../../world-definition/noir_01/vehicles/civilian/personal_mobility/motorcycle/references/candidates/motorcycle.groups.json) in the spec as `group_tree: {path, sha256}`. The group file stores `definition_node` and a `tree`. A branch has an `id`, a `label` and `children`. A leaf uses `{"part":"part-id"}` with an ID from the breakdown. Each leaf appears once. The same tree can describe a single asset or a scene, with no change to the review command. Existing specs can use flat `group` labels on their part outlines.

Use outline polygons or a pinned `mask: {path, sha256}` in each outline. A mask is a black-and-white PNG with the exact dimensions of its view crop. White marks visible subject pixels.

## Review one changed part

Run this after saving a candidate. The job must define geometry checks for the part or its neighbors.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python docs/examples/reference-review/part_review.py -- \
  --job "$REVIEW_JOB" --spec "$CONTOUR_SPEC" --candidate "$CANDIDATE_BLEND" \
  --part "$PART_ID" --view "$VIEW_ID" \
  --assembly-report "$ASSEMBLY_REPORT" --out "$PART_REVIEW_OUT"
```

Omit `--view` to review all annotated views of the part. The report separates projected width and height from position. It compares colors in the common interior of the masks. The scene-light color comparison uses the reference, baseline and candidate on one shared interior mask. Recorded changes in light controls suppress that comparison. A second pair uses the same fixed neutral light. The assembly report can refer to the current or baseline scene. Without it, the output is a part-only diagnostic. The JSON shows time by step. A geometry failure leaves a diagnostic before rendering.

Use `appearance_only: true` on bindings for trim such as seams or piping. They remain visible in appearance masks. Physical checks use the other bindings. Low mask overlap or excessive reference alignment error suppresses the affected color numbers.

## Command-line checks

```sh
python3 docs/examples/reference-review/card.py "$REVIEW_JOB"

blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python docs/examples/reference-review/render.py -- \
  --breakdown "$ASSET_BREAKDOWN" --cameras "$REVIEW_CAMERAS" \
  --baseline "$BASELINE_BLEND" --candidate "$CANDIDATE_BLEND" --out "$REVIEW_OUT"

blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python docs/examples/reference-review/smoke.py
```

The smoke fixture verifies the recorded and rendered 20 px change with a fixed camera and rejects a reference with a different SHA-256.
