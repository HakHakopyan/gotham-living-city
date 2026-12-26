# ADR-0045 — AF05 pinned family resource transport
01.12.2026 / Accepted implementation scope / PR #13 / S01 REWORK.
## Decision
Reuse existing GRAC per-node GHCR registry, prepared compiler, OCI verification and trusted publisher concurrency group. Do not invent a family package registry. Add strict registry-restore: exact recipe-key-to-OCI-digest closure, new empty CAS, absent sources, no compiler fallback and read-only registry. Existing alias-based registry-build remains available for explicitly supported incremental compilation. Pins from trusted same-run producer evidence are not interchangeable with mutable tags. Verify record, payload and dependency closure in existing GRAC store.
## Functional proof
Explicit integration push with exact message CI: verify AF05 immutable family transport runs two jobs: produce real admitted entrance/window clean/aged leaves, publish by existing immutable node protocol, record exact digests and GLB/prepared checksums; independent read-only runner receives only catalog and metadata, restores all four by digest, compares hashes and requires zero builds. No untrusted PR publication, no routine producer or automatic remote fallback. No separate workflow, no EC20 or load test. Candidate resources only, not artistic approval. Raw geometry/bake CAS remote restore, expanded families, weather, catalog frames and production promotion are separate remaining work.
## Verification
Unit pin closure and fail-closed tests; CI two-job proof pending. Do not claim GHCR success until both jobs and actual outputs are verified.

Implementation correction: retain existing OCIRegistry public shape and use additive PinnedOCIRegistry for strict read-only restore. No compatibility migration or changed legacy behavior.

The rejected intermediate ce74a632 was published but did not pass SDK. Immediate-parent compatibility compares that shape too: record its exact reverse fingerprint migration (8d4303b2... -> 21231a86...), increment Core and affected units to 0.2.0, and retain regression tests. This is a rollback to previously validated API, not a bypass, baseline change or stable API break.

Actual native material catalog contains a prepared leaf plus wrapper assembly, not a single node. Record every published recipe key and resolve the complete two-node pin set per variant. Builder reuse statistics count root payload reuse, while strict registry store verifies the child closure independently.
