# Weather Studio — порядок развития
| ID | Работа | Состояние / выход |
|---|---|---|
| W00–W02 | Portable SDK, surface v1, roundtrip, memory, accelerated cycle | Research implementation, earlier CI evidence in DEVELOPMENT_LOG; art REWORK |
| W03a | Three-layer GPU analytic snowfall and slope/noise cover | Candidate prepared; actual CI/video/repeat pending |
| W03b | Visual refinement from real A/B; camera-relative volume, softer silhouettes, lamp adapter, measured overdraw | Planned, one bounded experiment per iteration |
| W03c | Surface v2 proposal, bounded zones, masks/LOD, shelter, silhouette snow only where visible | Planned; versioned migration and owner coordination |
| W03d | Independent physical cadence, broadphase, GPU/mobile A/B | Planned; compare physical snapshots unchanged |
| W04 | Rain and wet surface, splashes, runoff | Planned; same contracts |
| W05 | Cloud/fog/wind presets and transitions | Planned |
| W06 | Lightning/thunder and audio, no strobe default | Planned |
| W07 | Persistence, bounded offline catch-up, optional external weather adapter | Planned |
| W-INT | S01 isolated hero diagnostic, then approved component pins and runtime adoption | Gated by ADR-0014, S01 and device review; no S02 |
Prioritize visual results, no infrastructure loops. Every iteration records actual inputs, versions, SHA, first/repeat evidence, limits and next action. Do not mark art approved on CI. Production integration requires coordinated ICD/lock, no duplicate engine, no lab resources in APK.
