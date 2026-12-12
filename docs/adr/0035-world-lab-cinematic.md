# ADR-0035 — View-independent Urban Gothic Noir on World Lab
2026-11-30 / Accepted by owner / PR #13 / S01 diagnostic scope.

## Context
Owner wants cinematic Gotham + Max Payne 1/2 atmosphere from arbitrary valid viewpoints, not hand-staged shots, without building a whole city or another pipeline.

## Decision
Use existing small World Lab fixture and existing Godot Mobile/GRAC/component contracts. Cinematic quality is a world-space property: physically credible geometry and surfaces, motivated lighting, spatial weather/reflections, consistent tone and temporal behavior. Cameras observe, never drive lighting. Apply the normative [World Lab art direction and CIN01–CIN06](../WORLD_LAB.md). Fixed cameras serve reproducible regression only. Prefer large reusable modules per ADR-0032; no new renderer or service.

## Consequences
First CIN01–CIN04 integrated experiment, isolated A/B effects and actual captures; CIN05 arbitrary valid view/motion and CIN06 device cost. Maintain existing S01 art/device gates, independent hero evidence, source pins, and scope. No production expansion or release; no automatic use of lab coefficients. WL01 is unverified prototype with older building and proxy props, no claim of cinematic success. This decision does not change stage gates. Prototype code is separately versioned; execution and image review pending.
