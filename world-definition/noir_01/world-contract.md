# Gotham world authoring contract — Noir_01 / 9

This is the selected **world-specific** contract. Universal rules: [world authoring](../../docs/WORLD_AUTHORING.md).

- [Approved category references](category-references.md)
- [Hierarchical reference library](reference-hierarchy.md) — binding node/ancestor rule, proposed descendant coverage.
- [Vehicle generation and motion rules](vehicles/RULES.md) — inherited by all vehicle types; exact root blob pinned via the hierarchy.
- [Visual rules / full condition matrix](visual-direction-lock.md)
- [World architecture map](architecture-map.md) — derived from approved existing scope, not separate approval of diagram pixels.
- [Historical art decisions](https://github.com/HakHakopyan/gotham-living-city/blob/253a71f19648dbca31a89c003e73c0e46d0609f2/docs/PRODUCT_DIRECTION.md) and [Art Bible history](art-bible-history.md) / [Concept Lock history](concept-lock-history.md) are world-specific historical records, superseded where the current lock or owner decision differs.

Approval concerns reference roles, rules and existing architecture scope, not new runtime assets, physical-device acceptance or a new direction. Newly proposed category boards remain candidates until human approval. Four later boards are conditionally approved only within the existing categories; see the registry. The full originals are in the conversation; reduced images in Git identify them, but cannot replace full visual inspection.

<!-- world-contract:start -->
```json
{
  "schema": 1,
  "revision": 9,
  "world_id": "gotham",
  "direction": {
    "art_direction": "stylized_noir",
    "camera_contract": "view_independent",
    "legacy_asset": "retired"
  },
  "allowed_tasks": [
    "AD01",
    "AD02",
    "AD03"
  ],
  "files": {
    "visual_rules": {
      "path": "world-definition/noir_01/visual-direction-lock.md",
      "git_blob": "29f923cc0325e74de752a7737c02e103ef7e9c00"
    },
    "references": {
      "path": "world-definition/noir_01/category-references.md",
      "git_blob": "e5e366fb092815c266bbf60091f9f5cf1a53f4c1"
    },
    "architecture": {
      "path": "world-definition/noir_01/architecture-map.md",
      "git_blob": "d9c05e76fe2bf8cc7836c0e6823aaf9c6299d419"
    },
    "primary_preview": {
      "path": "world-definition/noir_01/visual-target-01.webp",
      "git_blob": "930533d412ed7f46e124a81709e75dc42b25a850"
    },
    "category_preview": {
      "path": "world-definition/noir_01/category-reference-index.webp",
      "git_blob": "30c846af955c5b4858f1ead417adc00a4ef1e5c5"
    },
    "profile": {
      "path": "world-definition/noir_01/art-direction.json",
      "git_blob": "15a3479a97cbb159c15068a9e7547eb622c54c6d"
    },
    "presentation_candidate": {
      "path": "world-definition/noir_01/street-presentation.json",
      "git_blob": "3f1a92db8c7ae2805e02669a3384c287184408f1"
    },
    "reference_hierarchy": {
      "path": "world-definition/noir_01/reference-hierarchy.md",
      "git_blob": "eaf8f539e80cc3a550bf3dbdbe1dea1601a75c46"
    }
  },
  "approvals": {
    "references": {
      "status": "APPROVED",
      "role": "owner",
      "authority": "project owner",
      "date": "2026-12-03",
      "decision_ref": "Conversation: owner selected 3403, 2325 supporting, 3405 comparison and rejected 3406; then approved category boards: «Да отлично - рендеры мне нравятся», «Да, отлично мне нравится». Later four category boards conditionally approved in chat («да норм», 2026-12-03); archive hashes recorded, exact generation-message attachment provenance not established. Existing primary and scope unchanged. Owner approved recursive reference hierarchy (03.12.2026, «Хорошо закрепи»); approval covers the structure and inheritance policy only, not future descendant sheets or latest four candidates. Owner requested expanded taxonomy and omission audit (03.12.2026: «Расширил и чекни где ещё что упустил»); additions are proposed reference coverage only, not approval of any new sheet, placement, or world scope."
    },
    "visual_rules": {
      "status": "APPROVED",
      "role": "owner",
      "authority": "project owner",
      "date": "2026-12-03",
      "decision_ref": "Conversation: owner approved Visual Direction Lock and required all-weather review, and specifically rejected fine photographic and toy/fantasy materials."
    },
    "architecture": {
      "status": "APPROVED_EXISTING_SCOPE",
      "role": "owner",
      "authority": "project owner",
      "date": "2026-12-03",
      "decision_ref": "Conversation: owner approved shared GRAC with category-specific Definition rules («Хорошо делай») and requested a separate architecture map. Diagram derives already approved boundaries; exact diagram has not been separately reviewed. No new dependency, placement or runtime is approved by it. Owner requested common vehicle generation/motion rules for all Vehicles (03.12.2026); scope is minimal moving decomposition, procedural liveliness and shared interfaces for candidate authoring, not implementation or production acceptance. Owner approved opening existing front entry doors, minimal cabin proxy and future driver access anchors (03.12.2026), with detailed interior and boarding deferred."
    }
  },
  "content_only_terms": [
    "noir_01",
    "stylized_noir",
    "stylized noir",
    "urban gothic noir",
    "STYLIZED_NOIR_ART_BIBLE.md",
    "CONCEPT_LOCK.md",
    "3403.webp",
    "2325.png",
    "3405.png",
    "3406.png"
  ]
}
```
<!-- world-contract:end -->
