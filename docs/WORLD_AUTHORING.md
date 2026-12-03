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

## 3. Validate

Read original references and previous actual frames before proposing visual changes. Review actual matched views and motion across the entire canonical condition matrix, including supported transitions; missing evidence is NOT_RUN/BLOCKED, any hard visual regression is REWORK. Green CI, metrics, generated concept art and metadata validation do not establish aesthetic or physical acceptance. Existing stage, safety, device and release gates are unchanged. The documentation validator checks manifest structure, tracked file identities and active-state consistency; it cannot authenticate human decisions or see images.

See [Definition Independence](DEFINITION_INDEPENDENCE.md), [Art Pipeline](ART_PIPELINE.md), [stage gates](DEVELOPMENT_STAGES.md) and [component ICD](COMPONENT_BOUNDARIES.md).
