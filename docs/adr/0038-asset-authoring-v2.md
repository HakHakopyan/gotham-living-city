# ADR-0038 — Asset Authoring v2: geometry and semantic weathering
01.12.2026 / Accepted by owner / PR #13 / S01 REWORK.

## Context
SN01B produced twelve real Mobile frames (CI 46602906451, artifact 15464961442) but owner identified sterile surfaces and limited raw primitive vocabulary. Current mesh IR carries polygons and material slots only. Prepared v1 supports normals, UVs and standard PBR maps. Extending existing public contracts unnecessarily would invalidate old recipes and packages.

## Decision
Add three explicitly versioned geometric producers (bevel-box, convex cornice profile, bounded lathe) to the existing Go GRAC graph with additive author command and Inspector support; preserve legacy compiler identities. Use semantic edge, plinth, touch, metal and glass slots in one reusable entrance asset. Keep separate versioned appearance Definition with seeded age and wear coefficients; Material Studio bakes actual geometry-dependent UV atlas, normals, albedo, metallic-roughness and inspectable mask channels. Reuse prepared v1 leaf/assembly and GLB exporter; texture/material IDs content-addressed. No per-frame weathering synthesis for baked maps. The common Stylized Noir shader can consume these maps; existing behavior remains default.

## Limitations and evidence
Initial scope: chamfer, convex profile and lathe; no general CSG Boolean, arbitrary sweep, sculptural chips or real curvature/AO computation. Contact mask is a local proxy. Glass not physically transparent. Face atlas base gutters only, diagnostic no mips, max 1024 faces; mobile memory/mip/LOD strategy remains open. Appearance age saturates at reference 35 years, no simulation of age. Masks preserved in inspection sidecar and baked textures, not independent GLB vertex channels. Actual prepared proof, local visual review, CI and device tests required before promotion. No changes to old production assets, schema, release gates, prod or stage scope.
