# ADR-0037 — Stylized Noir and preview-first authoring
01.12.2026 / Accepted by owner / PR #13 / S01 REWORK.

## Context
Owner rejected photorealistic RQ and build178 art, identified blind Definition authoring, selected Stylized Noir and approved a style bible. Prioritized expressive color, form, lighting and atmosphere over photographic fidelity.

## Decision
Adopt [Stylized Noir Art Bible v1.0](../STYLIZED_NOIR_ART_BIBLE.md) for the next World Lab candidate. It supersedes the photorealism objective within ADR-0036 while preserving its functional scale, resource provenance, fixed geography, independent views and art/device gates. Retain the Gotham + Max Payne DNA of ADR-0035. Author from actual GRAC preview before expensive art/engine runs; extend existing tool, not a second geometry generator. Palette and shader candidates are starting hypotheses, not accepted assets or measured performance.

## Consequences
SN01 tool and style kit, SN02 small scene and four color states, SN03 actual phone review. Archive earlier RQ evidence without requiring more photorealistic iterations. No renderer or pipeline migration, production scope expansion or gate relaxation. Current preview CLI exists and SDK CI passed, actual catalog preview and interactive improvements pending; no new art or runtime changes in this decision.
