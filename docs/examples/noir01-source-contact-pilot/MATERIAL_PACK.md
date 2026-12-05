# Offline source material packing — exact adapted motorcycle

04 Dec 2026. Isolated technical candidate only; S01 REWORK. The previously adapted Vintage Motorcycle by vinish.dev (CC BY 4.0, [source](https://vinish.dev/free-3d-models/motorcycles), [license](https://creativecommons.org/licenses/by/4.0/)) is unchanged as input. Use the existing private source archive identified in [README](README.md), no new import, new geometry, source publication, rider fitting, street changes or production asset promotion. The source credit in the original GLB nodes is retained. Additional modification: constant material packing and explicit diagnostic UV projection.

## Executed on the exact source

- Source GLB SHA-256 `a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134`, 1,305,128 bytes. Actual source is eight opaque constant PBR materials, no embedded images; two Side_Stand primitives have no TEXCOORD_0. Original source-before-adaptation materials are not the current visual candidate and are not silently restored.
- Packed eight real, decoded 4×4 sRGB albedo images and eight linear packed ORM images from the existing authored constant color/roughness/metallic values. Residual glTF factors preserve the exact linear material values after the integer texture encoding: maximum computed scalar difference 0.0. ORM R=255 denotes no occlusion detail; no invented normal map, no new pigment or wear, no renderer appearance parity claimed. The maps are constant material representations, not hand-painted surface textures.
- Added deterministic local-space planar UV projection only to the two missing Side_Stand surfaces (143 and 320 vertices); zero degenerate source triangles and zero degenerate UV triangles among them. Minimum projected area ratios before normalization: 0.08013883217853018 and 0.020005473688697744. UVs may overlap and are suitable only for this constant-map diagnostic, not a finished unwrap for detailed texture baking.
- All 23 primitives / 25,091 triangles, existing UVs, positions, normals, original binary buffer prefix and all original accessor/buffer-view metadata preserved byte-for-byte; five named node transforms and hierarchy, part pivots, eight double-sided material identities and all surface bindings retained. No re-export or flattening of the steering group.
- Two separately generated outputs were byte-identical across the GLB, sixteen PNGs and receipt. GLB SHA-256 `248155aec7513e4e7a4ca69cbe8cd76a0d367a569df0725ae250332891473ef8` (1,313,000 bytes), receipt SHA-256 `ceb522cce050d0f43db756371909dc3fc128edd5b61f7a3151a0a348de0909d9`. Python 3.13.5, NumPy 2.3.5, Pillow 12.3.0. Actual source/packed positive and ten negative checks PASS: altered geometry, pivots, culling, existing UV, absent/altered generated UV, material factor, corrupt PNG, wrong image binding, wrong source digest. Tested script Git blob `0b78395cbb61ccb45efa0524c39841d6dac1f2d1`; test blob `642181e4780cbb74d7bb74b50b3e08c50e44271f`.

## Reproduction

In a private workspace with the exact existing adapted source, run from this example directory:

```sh
python material_pack.py PRIVATE/vinish-noir-candidate.glb a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134 private-pack-a
python test_material_pack.py PRIVATE/vinish-noir-candidate.glb private-pack-a/asset.glb
python material_pack.py PRIVATE/vinish-noir-candidate.glb a883550def28f013dd31a721c5c46b69f12e3c0f8eb5f3808c3f143c8a090134 private-pack-b
diff -qr private-pack-a private-pack-b
```

This is not a generic untrusted GLB importer and does not change any shared GRAC schema or validator. The current prepared runtime contract remains BLOCKED_CAPABILITY: production map authoring, supported explicit culling/part hierarchy export and independently verified GRAC/CAS handoff are still required. Do not equate embedded PNG presence with prepared acceptance. No Godot, Mobile, device or artistic proof; do not use this static asset as the exact v3 grip clip. The existing v3 grip capture/clearance task remains unchanged. No new APK, release, shared workflow, placement, or scene geometry.
