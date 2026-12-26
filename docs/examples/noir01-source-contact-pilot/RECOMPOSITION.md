# Source-fit snapshot correction — exact offline evidence

Status: technical diagnostic only; REWORK / prepared handoff BLOCKED_CAPABILITY. No new geometry authoring, no production import or publication of source assets. Source First at 48d73f35283be8f2fc417687f38ac3b00a1dc148. Keep the existing compiler, CAS, and static handoff acceptance checks unchanged.

## Inputs and result

Recovered the two existing private archive byte streams, SHA-256 `ed2f1b3fbb68ca984add9f4dee6dfbb94bd5f6c58d00d741d7e95de581c1ae36` (adapted source) and `0c729c5c4807eee578ccd5ef047f71423bce1fbf72f2ad6e8848c441d4bb1045` (posed rig). Source and pose hashes pinned in recompose.py. Bike is Vintage Motorcycle by vinish.dev, CC BY 4.0, adapted palette/decimation/overlay removal; rider is Quaternius Universal Base Characters Standard CC0 1.0, static diagnostic pose, not costume. Preserve [source credit](README.md#inputs-and-provenance). No new download, Blender bake, or source geometry committed. Original rider has exactly three skinned meshes (Eyebrows, Eyes, SuperHero_Male). Old pose exports contained an additional Fit_Icosphere (unskinned, absent from actual original GLB, approx 2m extent, default material). Do not use the fourth mesh as rider geometry. The audit identifies it as an extraneous helper; its exact Blender custom-shape role was not inspected.

Old snapshots had all 25,091 oriented source triangles, identical positions, UVs and 23 material bindings, but Blender re-export altered normal components by more than 2e-6 in 4,427 triangles (maximum component error 0.0019005071371793747). Only 5 of 23 surfaces passed full attribute parity. Recompose from unchanged base GLB binary prefix, material definitions, source geometry/accessors and hierarchy, modify only the fork's local steering quaternion, and append just the three actual skin meshes from each existing pose. No generated textures, no flattened source, no new model compiler. Verify independent exact binary prefix, material semantics (including all eight double-sided source materials), positions/normals/UVs and per-rider attribute bufferViews. Three corrected snapshots: all 23/23 source surfaces, all 25,091 triangles, zero source attribute error, exact actual skin geometry. The original two untextured stand surfaces still have no UV; this is explicit and not masked.

| Steering | Corrected GLB SHA-256 | Bytes | Old extra helper triangle pairs | Corrected actual rider triangle pairs |
|---|---|---:|---:|---:|
| -15 | `924012716bfc5804dd313a0382a185ad3ca892274567ad7a174c1b2b2244a93d` | 1924688 | 816 | 877 |
| 0 | `df034ab6f84be762c32d87020649903f29bfd64ebbd06903a02805a1dd131252` | 1924652 | 832 | 919 |
| +15 | `0cef7e5a1be6f8e627b65c4ec63e96409ea40a76f8c3b5b46bd30599ef39b592` | 1924624 | 825 | 869 |

Extraneous helper triangle pairs are now zero because the helper is not part of the actual rider. Counts above are VTK intersecting triangle pairs, not distinct contacts, force, depth, clearance or a collision solver. In all three poses actual rider still intersects painted body (43 pairs, all intersection segment endpoints more than 100mm from any selected socket), saddle leather (136 pairs) and body rubber (53 pairs). Fork iron/rubber pairs by angle: 147/498, 167/520, 142/495. Both hands have intersections near the selected grip centers; this is not finger wrap proof. Actual skin-only nearest distance to seat 0.1428mm, pegs 0.1886–0.1887mm, grip centers 7.5870–16.4863mm. Those center distances are not physical clearances. Feet/pelvis/body and finger collision correction required before declaring the pose animation-ready. The 100mm radius is a diagnostic grouping choice, not a production threshold. Future actual Blender source bake should select the original three skin meshes by skin membership, not every imported mesh. Existing fit source scripts in the private archive are historical; they were not re-executed.

## Reproduce

Python 3.13.5 / NumPy 2.3.5 / SciPy 1.17.0 / VTK 9.6.2 in isolated Linux. Use exact private archive inputs in separate directories; source model and rig must stay private until applicable source, reference and production gates. No implicit Blender or renderer.

    python recompose.py bike/vinish-noir-candidate.glb rider fixed
    cp rider/rider-fit-receipt.json fixed/
    python test_recomposition.py bike/vinish-noir-candidate.glb rider fixed
    python audit.py bike/vinish-noir-candidate.glb rider old-audit.json
    python audit.py bike/vinish-noir-candidate.glb fixed fixed-audit.json

Executed four independent tests PASS, including three deterministic byte-identical recompositions, seven adversarial data/metadata mutations rejected, orientation reversal and normal mutation rejected, intersecting/disjoint triangle controls. Exact scripts SHA-256: recompose.py `6da7c3538584a6fdd8aebe7ac09217352ce1735777c9d66cc5e2af26d15d28d5`, audit.py `381f7200af6e2f9f776d665963b91d09467b5c4ab02cb4369c271f3a833906f0`, test_recomposition.py `b0ad559f7364358e234b34377594538c448399a47d8d88c8394a469f4b3cb6fd`. Original fit receipt SHA-256 `86edb0566eb9be2c31a51364bf93dc15a699fb4c44e2e67ded851455186c1ecf`; generated full offline receipts old `6b24853ee068d5b24afc71f3ce5210b9aa70c6b192fb20095c1a086cf3105ab3` and corrected `880434bbc45a38ee8e07c85c0de880670332e8a0020c933b495b6525b8fe2361`. Receipt hashes refer to local exact bytes, not a claim that the full receipts or private GLBs are published in Git. This page records measured results and reconstructible code.

Godot 4.7.2 headless import previously reported four fitted meshes on the *old* snapshots; that inventory is now superseded, not a corrected render. Current isolated execution environment lacks Godot executable and Vulkan ICD; no new Godot/Mobile/physical output or visual acceptance. No fake PNG, prepared handoff workaround, stage advance, scene insertion or APK. Use actual corrected skin-only assets in the next renderer proof, and retain prepared static contract rejection until a supported source resource/hierarchy contract passes its existing gates.
