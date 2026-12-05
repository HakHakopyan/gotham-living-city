# ADR-0044 — Asset Factory v2, incremental resource inventory
01.12.2026 / Accepted implementation scope / PR #13 / S01 REWORK.
## Decision
Extend ADR-0043, not a second compiler. AF01–AF10 approved as a target; implement selective admitted roots and deterministic resource inventory first. Optional final CSV selects exact names from the existing passport-validated request; canonical ordering, no generated Cartesian products. Geometry recipe/mesh identity and prepared/material file hashes remain distinct. Preserve existing CAS and producer identity. Inventory is evidence, not a trusted package key or artistic acceptance. Full/selected/warm output must match for common resources. Existing Godot diagnostic still renders the two admitted assets.
## Next acceptance
Expand only needed slots with shared immutable recipes and explicit art passports; independent appearance revisions, bounded memory accounting, verified GHCR publication and restore, weather surface handoff using existing research contract, actual catalog frames and manual review. These are not delivered by this first change. No EC20, load tests, old_01/prod/APK changes. No automatic release. 
## Verification
Unit selection negatives; CI full/serial inventory equality, selected-window equality, zero new geometry builds and two material hits. Existing parity/render tests retained. Pending CI.
