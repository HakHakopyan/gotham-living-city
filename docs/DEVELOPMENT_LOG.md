# Журнал разработки Gotham

Краткий индекс этапов и существенных изменений. Не заменяет [регламент](DEVELOPMENT_STAGES.md), [доказательства](STAGE_VALIDATION.md), [CI-журнал](CI_OPTIMIZATION.md). Исторические записи восстановлены из имеющихся документов 29.11.2026; ID присвоены для навигации.

## Этапы

| ID | Цель | Состояние при подготовке журнала |
|---|---|---|
| S00 | Техническая база | Конвейер подтверждён, именование реализовано позднее; не объявлять полную приемку |
| S01 | Эталонное здание old_01 | REWORK, текущий этап |
| S02 | Эталонная улица | Заблокирован S01 |
| S03 | Город и рабочие живые обои | Не разрешён |
| S04 | Комплексная приемка на устройстве | Не разрешён |
| S05 | Масштабирование | Не разрешён |
| S06 | Симуляция | Не разрешён |
| S07 | Персонализация и релиз | Не разрешён |

## Хронология

| ID | Что и зачем | Решение / результат | Источник |
|---|---|---|---|
| S00-01 | Техническая база | Blender → GLB → Godot → APK; #56 success, art REWORK | [Валидация](STAGE_VALIDATION.md), [ADR-0001](adr/0001-stage-gates.md) |
| S01-01 | Улучшить фасад и геометрию | Модули и реальные проёмы, стабильные ID/габариты; приемка открыта | [Art](ART_PIPELINE.md), [валидация](STAGE_VALIDATION.md) |
| S01-02 | Устранить расхождения материалов и света | Единый каталог, карты, Material Lab и Lighting Studio | [Материалы](MATERIAL_LIBRARY.md), [ADR-0004](adr/0004-material-lighting.md) |
| S01-03 | Убрать дублирование исполнения | Go Core, DAG, файловые контракты, journals | [Core](PIPELINE_CORE.md), [ADR-0003](adr/0003-pipeline-core.md) |
| S01-04 | Версионировать ответственность | local_snapshot, шесть pin-групп и ICD; PR #13 | [ADR-0002](adr/0002-component-boundaries.md), [интеграция](COMPONENT_INTEGRATION.md) |
| S01-05 | Восстановить сборку | #68–70: сеть/импорт/типизация; #71 две технически успешные попытки, #72–74 APK проверены по журналу | [Ошибки](BUILD_TROUBLESHOOTING.md), [валидация](STAGE_VALIDATION.md) |
| S01-06 | Не ухудшать отдельные материалы ради среднего fit | Три профиля, индивидуальный guard, actual rerender; межсборочная нестабильность открыта | [Lighting ICD](LIGHTING_STUDIO_ICD.md), [ADR-0004](adr/0004-material-lighting.md) |
| S01-07 | Уменьшить CI time без изменения графики | C01: #73 453 с, #74 396 с (наблюдение). C02: архивный кеш; #75 attempts 1/2 success, repeat APK и evidence проверены; toolchain 70→47 с, весь pipeline 439→524 с, сквозной выигрыш не доказан | [CI #75](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46300673884), [замеры](CI_OPTIMIZATION.md), [ADR-0005](adr/0005-toolchain-cache.md) |
| S01-08 | Сделать историю и решения обозримыми | Карта, журнал, ADR, обязательное ведение в AGENTS; новый SHA ещё не проверен CI | [Карта](README.md), [ADR-0006](adr/0006-documentation.md) |
| S01-08a | Проверить документационный коммит | #76 all CI success; APK и evidence проверены, S01 REWORK | [Валидация](STAGE_VALIDATION.md) |
| S01-09 | Измерить Android export без ослабления проверок | C03a: профилировщик Gradle перенесён на базу 3a3a2b48; пять локальных fixture tests PASS, фактический CI pending | [CI журнал](CI_OPTIMIZATION.md), [ADR-0007](adr/0007-bounded-incremental-pipeline.md) |
| S01-09a | Подтвердить профилирование | #77 attempts 1/2 success; repeat APK и 13 evidence hashes проверены, Gradle 65→56 с, проверки 2 с; сквозной эффект не доказан | [Валидация](STAGE_VALIDATION.md), [CI журнал](CI_OPTIMIZATION.md) |
| S01-10 | Проверить границы исходников до инкрементальной сборки | C04a: isolated source probe Architecture/Materials, 9 локальных fixture tests PASS; реальный SDK CI pending | [CI журнал](CI_OPTIMIZATION.md), [ADR-0007](adr/0007-bounded-incremental-pipeline.md) |
| S01-11 | Определять затронутые задачи до исполнения | C05a: read-only affected plan по точному Git diff и существующему DAG; Core 0.1.5, 7 fixture tests PASS; реальный SDK CI pending, частичное исполнение не разрешено | [CI журнал](CI_OPTIMIZATION.md), [ADR-0007](adr/0007-bounded-incremental-pipeline.md) |
| S01-11a | Подтвердить C04a/C05a | #79 attempts 1/2 success, SDK isolation/affected JSON на двух OS, repeat APK и evidence проверены | [Валидация](STAGE_VALIDATION.md) |
| S01-12 | Проверить параллелизм реальных Blender задач | C04b: изолированные workspaces, Core 0.1.6; 7 race-tested fixture functions PASS, реальный CI pending | [ADR-0008](adr/0008-isolated-blender-pair.md), [CI журнал](CI_OPTIMIZATION.md) |

| S01-12a | Устранить выход Blender за staged workspace в #80 | BLOCKED: оба процесса записали результаты в checkout; Core 0.1.7 — абсолютный staged script + PWD, subprocess fixture 1/2; база 830c615a, PR #13; CI PENDING | [Ошибки](BUILD_TROUBLESHOOTING.md), [замеры](CI_OPTIMIZATION.md) |

| S01-12b | Завершить эксперимент параллелизма и сохранить изоляцию | #81 attempts 1/2 verified, pair 141/232 s vs #79 123/110 s; no demonstrated gain. Central CI serial default 1, parallel opt-in, Core 0.1.7 pins unchanged. New serial CI/repeat PENDING; C05b deferred | [Валидация](STAGE_VALIDATION.md), [ADR-0008](adr/0008-isolated-blender-pair.md), [замеры](CI_OPTIMIZATION.md) |

| S01-12c | Проверить последовательный изолированный режим | #83 attempts 1/2 verified, pair 215.261/129.751 s, job sum 516/406 s, identical GLB; isolated serial KEEP for boundaries, no proven speedup; C05b deferred | [Валидация](STAGE_VALIDATION.md), [замеры](CI_OPTIMIZATION.md) |
| S01-13 | Проверить направленный ночной свет без переноса lab factors | Render 0.1.4, quality 0.1.2, core 0.1.8; same GLB/views, key 0.52→0.78 ABBA; 5 exact Python fixture tests PASS; actual SDK/full CI/repeat and visual decision PENDING; base 7580bf91957fc97f3d52eeaab4bd2d123ea6d43d, PR #13 | [ADR-0009](adr/0009-hero-key-light-ab.md), [ICD](COMPONENT_BOUNDARIES.md) |

| S01-13a | Завершить ограниченный диагностический A/B (30.11.2026) | #86 attempts 1/2 verified, same checkout and GLB; all 18 Godot PNGs byte-identical, key 0.52→0.78 raises luma 6.90–8.85%, no sufficient art improvement; REWORK, no runtime promotion. Bounded iteration complete, stop automation | [Валидация](STAGE_VALIDATION.md), [ADR-0009](adr/0009-hero-key-light-ab.md) |

## Следующее разрешённое действие

C04b isolated serial verified, parallel opt-in, C05b/C03b deferred; C04/C05/C07 bounded work complete. S01 key-light A/B #86 verified in both attempts, diagnostic retained, no runtime promotion. Bounded iteration complete. Stop central automation; await owner direction for further S01 art work without crossing facade PR ownership. S01 REWORK, S02 and installation prohibited. Tested source SHA and evidence in STAGE_VALIDATION; documentation reconciliation only.

## Формат записи (обычно 5–8 строк)

```md
### S01-09 — краткое название
Дата / владелец / статус:
Причина / цель:
Решение / альтернативы (ADR-ID, если существенное):
Изменения (файлы, версии, базовый SHA, PR/commit):
Результат / проверки (STAGE_VALIDATION, CI run + attempt):
Ограничения / следующий разрешённый шаг:
```

Статус изменения: PLANNED, IMPLEMENTED, VERIFIED, REWORK, BLOCKED, REVERTED; неизвестный результат — PENDING. Приемка этапа отдельно по регламенту. Не дублировать длинные логи, метрики и хеши — ссылаться на evidence. Историю не переписывать; уточнение — новой записью. При активном CI подготовить запись для следующего разрешённого коммита.

### W-INT01 — staged Weather Studio integration (30.11.2026)
Owner authorized merge into feature/component-integration, PR #18, base 27ea10b4, weather 38db0f0d (CI #8 success). No source conflicts: weather-only additions. Isolate nested Godot project via .gdignore and enable its independent CI on integration branch; no production activation, no APK inclusion intended. ADR-0014. Combined CI, artifact inspection, clean repeat and device checks pending; S01 gate unchanged.

### W-INT02 — World Definition design transfer (30.11.2026)
Owner explicitly authorized selective transfer from PR #14 into PR #13. Base ec3cbb7a76cba79fecc1a1e91dfa38497400a36a; source c2d583b85856c9411dcb7d5ed0cef9e9cab59649. ADR-0013 and draft fixture only; existing layout, ADR-0014, component pins, CI, geometry and runtime unchanged. Fixture parsed, five unique entity IDs and old_01 dimensions/position and road alignment checked against canonical layout. No S02/N05 implementation; schema/resolver and coordinated ICD registration pending. Publish only after active integration CI finishes and base remains unchanged.

### W03a — cinematic weather research (30.11.2026)
Owner authorized transfer of 91d8f5767c7c7cedb813a28115cf23643c7eb38e onto 666af50373e7a52d250f9b6c34d08d36035e09df; preserve W-INT02. Weather 0.1.4-dev, isolated research only; see weather-studio/docs/ARCHITECTURE.md and ADR 0007. Actual candidate CI, repeat, video and mobile evidence pending. No root runtime, component pins, facade or S02 changes.

### C09a / C10a / O1 — CI-only optimization (30.11.2026)
Owner explicitly prioritizes CI only. Base 83c896d0301bd61fa03408d53b954578fb44c147, PR #13; contract draft and ADR-0015, shared exact verified archive cache for Weather and separate review artifact. Full evidence and all gates retained, no component source/lock or weather appearance change. CI PENDING; next validate cache hits/size/time, implement diagnostic Go impact and capture profiles; do not claim acceleration without measured evidence.

### C09a/C09b — validated contract and component impact (30.11.2026)
Core 0.1.9, base 6645c87b802bf4c40e30206bb62ba49efab07905, PR #13, ADR-0015. Existing affected command extended, no second runner; actual workflow/task inventory, lock-based dependency closure, tests for invalid references and conservative FULL. Updated four pins; SDK matrix validates real profiles. Tests PENDING (local checkout network unavailable); no artistic changes. C10a/O1 first weather run succeeded, both cache misses, 3.63 MB vs 343.01 MB artifacts; see CI_OPTIMIZATION. Next validate checksums, warm hit and C11. Publish only after active CI finishes and base remains unchanged.

### C14–C18a — local diagnostic artifact store
Base d489bbeaf13c79d261f9a6df3f777076ea919b7f, Core 0.1.10. Implement key, atomic store, hash-verified restore and fallback for isolated serial Blender tasks. No changes to FULL or art parameters. Tests pending. Cross-CI reuse and full APK equivalence not authorized until closure/trust and comparison proven.

### C15-GHCR — package transport pilot
Base 6113b22d5842fc252c3a1e32d975fc73afe7485d. Add trusted branch workflow publishing tested Core Linux amd64 package via ORAS with immutable digest pull and byte/identity verification; exact workflow inventory updated. Actual package creation and CI pending. No cross-run reuse or APK change. ADR-0016.

### C19 — Linux SDK CI only
Owner approved removal of macOS runner from current SDK matrix. Base 6113b22d5842fc252c3a1e32d975fc73afe7485d; previous SDK cancellation recovered with job-only rerun, all four workflows now success. Combine with prepared GHCR pilot, same Linux test coverage, no source changes or component pin changes. Actual new CI pending.

### C20/C10b — CI-only increment
Owner approved APK on demand and extracted cache. Base f9a26d8b26f1ecab044bf960a9054d5cc5e3ed1f, ADR-0017. Existing integration workflow kept, manual flags package_apk/extracted_cache. No change to component sources, pins, artwork or acceptance gates. Actual CI pending; compare cache cold/warm and manual APK before promotion.

### C15–C18 artwork transport pilot
Base 07622c9b1ca5d20fee2dc9c1b12d1c25083e3fd2. GHCR bundle publication after successful manual integration, explicit digest restore diagnostic, tests and ADR-0018. Full acceptance unchanged. Actual CI and remote reuse/equivalence pending.

### CI-policy — mandatory agent rules (30.11.2026)
Owner authorized CI-01…CI-09 in root and Weather AGENTS; reconcile APK-on-demand with central evidence rules, keep diagnostic reuse separate from FULL. Base 07622c9b1ca5d20fee2dc9c1b12d1c25083e3fd2, includes prepared artwork transport 885d19e86cef4e89086d78d1e57f743f9dddf1e8. Prior four CI success; ordinary integration run 46443309349 artwork 199s + engine 214s, Android-specific setup/export/verification skipped as intended. Manual APK and extracted-cache benchmark not yet validated. No component pin or visual change. New CI pending.

### World Definition 0.1.0 — combined compiler and CI increment
Base 2a906f415a8c5c2eb7f2702652c0d941ffa045f8. Go resolver and catalog, per-model definition keys, canonical fixture check, component lock and CI coverage, definition profile and GHCR digest roundtrip. No geometry change. Context defaults/variants/runtime adoption and actual affected model rebuilds pending. Tests and CI pending.

### C22a/C24a/C31a — CI regression fix and diagnostics
Base 4ee42b8b835344842fbb8df3110429f4e188a23a. Fix stale count after seventh component, add transitive build-key prototype and model diff tests; publish actual task timings. Preserve full integration, no graphics/runtime change. Actual CI pending; remaining C22–C31 work not claimed complete.

### C27a/C29a/C23a — combined CI transport increment
Base 0ed64013bf4dc4c4f6b7398c70e5bcd7850121dd. Same-run verified Core package handoff, optional trusted GHCR digest, fresh fallback, isolated artwork equivalence report. No domain changes or component version changes. CI and manual digest verification pending.

### C23b — independent artwork package layers
Base 44d1920c664d25a580c2e520da7580aa212a016a. ADR-0022, three package layers, upstream content keys, exact inventory, digest pull/verify. No source owner/pin or graphics changes. Tests/CI pending; automatic reuse not yet enabled.

### C11/O1/C12/C13 — scoped CI-only implementation (30.11.2026)
Base 9f6fb7b3ad02440686b7a38dc9751837ded249b0; PR #13. Port prepared a5a8189 CI/evidence changes without replacing newer work. O1 independent actual artifact download and checksum verification; C11 comparison/snapshot/motion diagnostic projections and negative tests; C12 bounded neutral probe (restore manual-only after measurement), preserve backend checks; C13 deferred (dependency closure unproven). C09a/b original Linux/macOS success; current Linux race checks success, C10 cache hit/cold-warm recorded in CI_OPTIMIZATION. No other changes. Actual new CI and repeat pending.

### CI-10 — hierarchical versioning (30.11.2026)
Base 4ed893f84e34b9b68add0e72a226bb52e1d09e53, PR #13, Core 0.1.12 exact updated pins, ADR-0023. Go submodule catalog validation and version gate, scoped Core binary keys, fresh repeat binary comparison and verified GHCR lookup pilot. C12 auto probe removed after inconclusive test; O1/C11 first Weather verifier PASS, repeat pending. No domain changes. CI pending; next verify actual key publication, restore and timing before enabling normal incremental execution.

### AC01 — offline Asset Compiler (30.11.2026)
Base d97d5c3837efa91eb1006b361eb3b119aaf59a99, PR #13, ADR-0024. Prior four PR workflows success. Central-only exact-checkout diagnostic producer/consumer using existing Go plan, sealed GHCR bundle, verified restore before Blender, new preflight and handoff receipt; tests and actual manual A/B pending. No new pinned component sources or versions. No domain/visual/runtime changes; S01 REWORK. Next validate a fresh trusted package and no-Blender consumer, then narrow keys and independently reusable layers.

### AC02 — scoped asset task packages (30.11.2026)
Base 3dc1001fe962e1cb4a76ca97770f18a8e58f5162, PR #13, ADR-0025, Core 0.1.13/core.sdk 0.1.1 with exact new pins. AC01 four PR checks PASS; fresh inventory 39 files, manual no-Blender path not exercised. AC02 adds task-level candidate package identities, GHCR publication/discovery, existing Go runner diagnostic restore/rebuild and fresh validators, independent handoff/receipts. Actual CI and A/B pending; no domain changes or default gate changes. S01 REWORK, S02 blocked.

### AC02-AB — controlled benchmark trigger
Base 3cb07981a7f1df7fa21119c022174c06ddc6422d; owner requested real A/B. Existing Component packages invokes existing Android integration workflow twice on exact one-time push marker, fresh publication then diagnostic reuse at identical checkout; report actual journal/file hashes, task/job seconds and package provenance. No APK, no domain changes, no normal PR gate change. Pending CI.

AC02-AB correction: base 694c9934f0f38e7a0f123befa6df9cdb7edbdd55; fix three YAML marker predicates after push validation failure 46465729208; locally reproduced scanner error, no runner log. See BUILD_TROUBLESHOOTING. Retry same controlled marker only once current PR checks complete; no domain changes.

### EC01 — GRAC design draft (30.11.2026)
Base fcef6e2d6f49dc71e76d5e5dd56f12df91f76ba9, PR #13. Owner requested detailed recursive shared-resource compiler design before implementation. Proposed ADR-0026 and ICD describe typed global DAG, immutable version locks, two-stage recipe/content identities, top-down lookup/bottom-up build, shared deduplication, CAS/GHCR packing, facet invalidation, old_01 migration and test gates. Design only; no source, runtime, art, CI or lock changes. Existing AC02 evidence separate; next owner review then EC02 contract tests. Publication must respect active CI.

### EC01–EC02 — accepted architecture and typed asset definitions
Base a5ce90006f6494b90e67411b90ae51d41a7a9e34; PR #13. Owner approved staged commits without waiting for intermediate CI. Separate v2 catalog schema, typed immutable refs, inheritance/composition cycle checks, bounded repeat, canonical definition keys, published-version check and tests. World Definition 0.1.1, Core 0.1.14 and unit pins. Existing v1 untouched; no production promotion. CI pending.

### EC03–EC04 — DAG and local CAS
Base b16eb387a129aca716c2e3411bd120aae595592a; PR #13. Shared typed recipe keys, reverse graph, metadata-first recursive resolution, per-key futures, bounded compilation, immutable local CAS, checksums/quarantine, diamond and concurrent/warm/corruption tests. Core 0.1.15, core.grac 0.1.0. No production execution changes; CI pending.

### EC05–EC06 — Mesh IR and recursive assembly
Base 9635168901890f19feaf1d16bd4943bde8cab002; PR #13. Typed local mm Mesh IR, validation, generic box/taper/lancet generators on Go, transform/repeat/slot composition, bounded vertex/face budgets, tests. Core 0.1.16/core.grac 0.1.1. No Blender/production replacement; geometry oracle comparison and CI pending.

### EC07 — declarative old_01 pilot and A/B harness
Base fd73364eae86355eac70e5fbece5722f08b39d4a; PR #13. Full diagnostic catalog generated as explicit declarations, 87 nodes, 24 distinct facade row recipes, 7 window dimensions. Sub-mm placement offset required by legacy half-mm wall centers. Go CLI plan/build/ab, independent raw face/slot/winding comparison against unchanged Python legacy recipe. Core 0.1.17, World Definition 0.1.2. No live model replacement; real equivalence and CI pending.

### EC08 — indexed package transport
Base ee63fa3cbf82c73c429b07c2dda4edc198426076; PR #13. Immutable indexed pack, shared payload deduplication by digest, full bounded inventory/closure/bytes validation, import compatible members across changed graph roots; local roundtrip and explicit GHCR OCI digest pull via ORAS with producer restrictions. Core 0.1.18/core.grac 0.1.3. Trusted workflow publication and actual registry measurement pending EC10; no automatic production reuse.

### EC07-U — centimetre contract
Base c848727a570240854de28be3b43bc156e169e722; owner chose centimetres for city architecture. Migrated 87 draft definitions, dimensions, transforms, repeat vectors, primitive IDs and Mesh IR to cm; explicit units=cm, Mesh IR v2, recipe schema 2; retain fractional cm for exact legacy geometry and metres at export boundary. Core 0.1.19, World Definition 0.1.3. Tests updated, no production geometry changes; CI pending.

### EC09 — separated Blender export and rendering
Base 347ebcaeb5d2e936008cccadcc4e2acfa4e3bf99; PR #13. Shared legacy Blender adapter refactored into preparation, export, reference rendering and manifest functions, preserving its default production entry point and settings. New diagnostic bridge consumes GRAC Mesh IR centimetres, converts to metres at binding/export, saves separate model.blend and runs reference render independently. Render 0.1.5, quality 0.1.3, Core 0.1.20. No production GRAC promotion; actual legacy and new adapter equivalence pending.

### EC10 — GRAC controlled CI integration
Base e3b101bfd137e2b73055d4d98ffbae9718819442; PR #13. Existing SDK CI executes actual old_01 cold/warm geometry and immutable pack roundtrip with exact raw-face oracle. Existing Component packages workflow adds one-time trusted marker/manual publish and independent read-only GHCR restore, same SHA, compare actual mesh and zero builds on restore. Existing Android workflow manual grac_reference opt-in uses diagnostic export/reference separate from legacy outputs, no APK. No new workflow or default runtime promotion. EC01–EC10 staged implementation committed; actual CI, compatibility and net-benefit gates pending.

### EC10 verification and EC09-R bounded reference probe
Base 56163d03a7d4b71a1a24a5d41a110fcf333fa07f; raw mesh equivalence and local/independent GHCR restore proven; SDK and package CI PASS. Add one-time PR marker and manual reference comparison using existing Blender job, same legacy scene/materials and GRAC bridge; report GLB positions, normals, UVs, groups, material textures and six actual frame differences. No artistic acceptance/default promotion. See CI_OPTIMIZATION for exact run evidence. CI pending.

### EC11 — GRAC production geometry migration and retirement
Base e7a4792e2b10e950e79e5146c8ef39f368bd3d0d; owner approved replacement and removal of the old Python generator. EC09-R 46478503474 PASS; all seven groups position/normal/UV sets, bounds, triangle counts, texture bytes matched; six reference differences max 5/255; evidence 15406739214. Sole active GRAC geometry in existing isolated hero_blender; old_01_geometry.py and architecture.py removed; legacy-equivalent mesh SHA pinned as regression evidence. Blender adapter only binds/exports/renders. Existing FULL fresh and diagnostic package contracts retained, locks bumped, no runtime/art change. New CI pending.

### EC12–EC13 — prepared static surface and Go GLB exporter
Owner approved Blender-free ordinary pipeline. ADR-0028 and CI-13 define separation. Added typed prepared static triangle/normal/UV/PBR/texture contract, Go deterministic GLB exporter and tests; CLI grac export-compiled. No raw S01 binding, rig support or equivalence claim yet. EC14–EC16 registry producer/consumer integration next; existing FULL retained. CI pending.

### EC14 — compiled resource registry contract
Scoped producer source key, immutable archive facets materials/models/references with verified dependency keys, exact inventory, source closure, producer provenance and hash checks; explicit consumer receipt, independent handoff checks. No Blender fallback. First S01 package transport groups three facets into one OCI digest; independent transport and arbitrary asset catalog still follow. CI/real registry verification pending.

### EC15–EC16 — explicit offline producer and Blender-free consumer pilot
Existing Android integration reusable workflow: explicit compiled_publish publishes prepared facets after fresh art and engine checks; compiled_assets resolves verified package before Blender provisioning, fails on absent package, skips all Blender install/art tasks, runs fresh preflight, transfers separate compiled receipt, verifies handoff and runs unchanged Godot/visual checks. Existing component-packages marker triggers same-SHA producer then independent consumer, no APK. Ordinary PR remains fresh until controlled pilot passes; EC13 prepared surface exporter remains diagnostic until S01 binding and equivalence. No release promotion.

### CP01 — CI profile router and asset-only proof
Owner approved profile-first execution. Added Go CLI ci profiles/route/verify-asset, exact cache-only diff allowlist, lock/module validation, cold/warm/pack proof against approved geometry baseline, tests. Core 0.1.23. Unknown/shared/output-changing scope remains FULL. No workflow routing activation in this commit; EC16 independent benchmark continues.

### CP02 — profile-first CI routing
Existing Android, Godot and Lighting workflows now execute a shared Go profile plan before expensive provisioning. Only narrow cache-only changes with lock/module and actual geometry/cold/warm/import proof plus fresh Go tests can skip heavy jobs. Failed output proof falls back FULL; unknown and release paths FULL. Manual Android workflow profiles Asset Build (Go), Art Production (Go/Blender, no Godot, candidate output only), Engine Integration (prepared package, no Blender/APK), APK Release (existing fresh acceptance) and FULL. APK manual flag default false; explicit request preserved. SDK CI verifies Go-only profile. No new workflow identities; EC16 separate. Actual routing verification pending.

### DOC-01 — documentation reconciliation (30.11.2026)
Owner requested complete documentation/build audit. Reviewed 75 Markdown files, checked local file links, reconciled active architecture, GRAC/CI contracts, command examples, ADR index and stage status; introduced [CURRENT_STATE](CURRENT_STATE.md) as concise navigation/status snapshot. Historical journal entries retained; research Weather Studio unchanged. EC16 [46484324131](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46484324131), exact checkout `f1411ea90cf1b69e320ef58620ead104b08f1dc0`: fresh artwork 142079698726 and engine 142081492945, trusted publication 142083574608, independent consumer artwork 142084543626 and engine 142084926691 all PASS. Prepared digest `sha256:b1d897cde0266d57a1b8fc62b16d58d69dc42443cb3970abaff7c28a06f3597d`; consumer Blender install/art task SKIPPED, receipt zero Blender invocations, verified handoff and 12 real hero comparison frames. No APK export. Current document-audit baseline HEAD `b997dee20cec391d29caec4b66b115621e00e943`: SDK 46486333220, Godot 46486333174, Lighting 46486333175, full integration 46486333278 all SUCCESS. No artistic inspection or device approval from these results. Docs-only; no component source/lock or stage changes. New checkout CI pending. Next: independent narrow cache-only routing proof and clean repeat EC16 before broader promotion.

### DOC-02 — automated documentation contract (30.11.2026)
Owner approved following DOC-01. Added offline standard-library validator for tracked local Markdown links/reference definitions, required index, central ADR number/status coverage (separate research namespace) and AGENTS CI profile tool matrix versus actual Go CLI and Android dispatch choices. Negative/positive unit tests in SDK discovery; Markdown changes trigger SDK CI; validation JSON published separately. Code examples, external URLs, anchor fragments and historical prose not treated as live contracts. No component pin/runtime/stage change. Base 5097fa2f1676d0a2a71536e1054580298bd51b6d; new CI pending.

### DOC-03 — explicit architecture unit verification (30.11.2026)
DOC-02 confirmed: SDK 46489816597, artifact 15409799399, 76 Markdown files, 255 local links, 34 ADRs, 5 CI profiles, PASS; all four PR checks green. Owner approved unit contract completeness. Added ADR-0030, verification-only mapping for 11 production build units, actual Go plan/lock reconciliation and real CI step/test references, unit regression tests, SDK validation/report. Existing ownership, version and dependency checks reused; no runtime or lock modifications. Reference check is not execution evidence. CI pending on new checkout.

### DOC-04 — automatic static import boundary enforcement (30.11.2026)
Owner approved. Added ADR-0031, Go parser helper, Python AST and literal Godot resource checks against canonical component/unit locks, negative/positive tests, automatic SDK CI step and report; widened SDK path triggers for engine/shaders/tests/materials/workflows. Code edges direct, data transitive, generated handoff separate; no dynamic closure claim. Base 35ecfad8ceb010459031d43fd98e594d1ef11fcc; no component source/lock or runtime changes. Actual new CI pending.

### DAG-G01 — adaptive asset granularity (30.11.2026)
Owner approved practical coarse-grained reusable modules instead of compulsory decomposition of every window detail. PR #13 / base 4fffb848ea102b947262685b654d27de04fc4a67. ADR-0032, GRAC ICD, ARCHITECTURE, AGENTS and ADR index updated; replaces prior proposed mandatory DAG01–DAG04 atomization, not existing GRAC implementation. No source/lock/CI/runtime changes. Next: migrate urban facade through reusable complete window/floor/facade definitions and compare real geometry/render evidence; existing S01 gates unchanged. Publish after active CI completes; documentation checks pending.

### DOC-05 — versioned compatibility enforcement (30.11.2026)
DOC-04 confirmed on efc6bd2: SDK 46496231723, import-boundary artifact 15414501746, 35 Go / 18 Python / 25 Godot files PASS; all four PR checks green. Owner approved DOC-05. Added ADR-0033, pinned verified baseline and previous-head comparison, Go AST declaration scanner, conservative JSON schema and actual task IO comparison, exact migration declarations and version/dependent pin rules, tests and SDK CI report. No runtime/component lock change. Scope bounded static structure, not full semantic compatibility. New CI pending; next CP03/CP04 and EC17–EC19, no open-ended validator expansion.

DOC-05a: fixed confirmed Go API helper compiler failure in SDK 46498687192; added executable smoke regression (see BUILD_TROUBLESHOOTING). Corrected local equivalent scanner tested; actual CI pending. CP03/CP04 remain next after successful validation.

### CP03–CP04 / EC17–EC19 (30.11.2026)
Owner explicitly authorized implementation, no EC20/load tests. DOC-05a SDK 46500309673 PASS. Added negative-only route prefilter, isolated committed cache-only/mixed functional fixture, default prepared consumer for trusted same-repo integration PR, prepared static DAG composition/export and per-recipe immutable GHCR transport. Core 0.1.24, core.grac 0.1.6, core.sdk 0.1.12 with exact pins, tests, ADR-0034. Existing raw S01 generation and explicit FULL/APK retained; no scene/art changes. New Go types additive; corrected DOC-05 classification for methods on newly introduced named types (regression). Functional EC19 two-leaf/one-parent publication, independent restore and parent-only rebuild scheduled by exact marker; CP04 runs controlled local committed fixture. No claims of actual CI success until evidence. Base 9a46f8393b5c4a385e36fece331784aacf2f97a9.

### C09–C13/O1 evidence and current CI repair
30.11.2026 — C09a/C09b/C10/C11/C12/C13/O1 reconciliation (PR13, base 1d2105d745d23ffde508094343f205b3d15b9b9f). Historical C09 contract/race/negative checks: 46434379641 Linux and macOS PASS at d489bbeaf13c79d261f9a6df3f777076ea919b7f; routine CI remains Linux-only per CI-07. Weather 46431936073 at 6645c87b802bf4c40e30206bb62ba49efab07905 attempts 1/2 SUCCESS, C10 verified vendor archives only; 345/338 s total (41/40 setup, 269/267 capture, no material causal speedup). O1/C11 first and independent clean repeat 46456342246 at 4ed893f84e34b9b68add0e72a226bb52e1d09e53 SUCCESS; actual repeat verifier job 142022890484 checked 2003 full and 4 compact files, comparison 21 selected files, full_required=true. Repeat artifact IDs 15402985467 full 343006431 B, 15402411157 compact 3629921 B, 15402930881 verification 1584052 B. Full manifest SHA256 d2f915dccc0c4b0e16ab42b6a1b52d8e158773900dd8f092d32f0df4b5fa1e76; full archive SHA256 12403f3cb78286c1cd2a3f05d0c9a8b2efbac07176468691211e9a81bc20cc84; compact archive SHA256 243815f18721a59bc99a4d051d5ed9c4c7de4a0f104d74b8f0a62b25a39446e5. Approx 98.94% smaller review; full retained, no change to rendering or physics. C12 bounded probe recorded 12+1/31+5/15+1s, no complete preinstalled inventory or proven benefit; manual-only. C13 DEFERRED: incomplete trusted dependency/plugin closure and hashes. C04b closed, C05b deferred. No further experiment in these stages needed. Overall current integration clean repeat still pending; subsequent parallel work introduced a failing CI fixture; do not infer acceptance from historical results. S01 REWORK, S02 blocked.

30.11.2026 — CI-only repair on 1d2105d745d23ffde508094343f205b3d15b9b9f. SDK 46502083025 job 142142480090 and Component packages 46502072952 jobs 142142446234/142142446743/142142447096 failed TestRegistryPartialReuse at node_registry_test.go:24: "broken remote closure not quarantined recipe key mismatch". Cause in test: shallow copy of Recipe with slice Edges aliases original plan, so changing parent transform invalidates original key before the closure assertion. Copy edge slice before mutation and assert original key unchanged. No production compiler/cache/runtime change. CP04 job 142142446840 failed in select_ci_profile.sh with exit 1, underlying stdout suppressed by check_output; precise cause not established, expose child stdout/stderr and retain failure artifacts on failure, no gate relaxation. Expected hidden_dependency negative test output is not the top-level failed step. Godot 46502082908, Lighting 46502082930, integration 46502082744 PASS; previous all-green ordinary integration 46500309636 at 9a46f8393b5c4a385e36fece331784aacf2f97a9. New tests and clean repeat PENDING. Core 0.1.25, core.grac 0.1.7, core.sdk 0.1.13, exact changed test blob 9779b4fc49ce624bd2acb06b98bd9afb520d7c25.

### WL01 + CIN01–CIN04 — contextual rendering prototype
01.12.2026 / PR #13 / base c586113a232a19188e273b7e1ea9cf5f4472ffa1. Carry forward detached WL01 and CIN rules, renumber ADR to 0035 because 0034 is occupied. World-fixed sky/light, bounded static probe, wet response, fog and filmic optics; independent toggles and six wet-night ablations plus twelve baseline views. Existing prepared central GLB (older than R2R09) and coarse original proxy objects; no geometry migration, no new pipeline, no main scene change. Regression tests and exact component/unit pins updated. Preserve separate EC19 test-fixture fix in current base. All new execution/actual frames and mobile cost pending. Explicit capture command documented, not default CI. S01 gates remain.

### WL-CIN evidence — capture integration
01.12.2026 / PR #13 / base 293ea035d52711eb88b929221bc1c2a66ff1b67c. Add explicit diagnostic capture/upload to existing engine workflow, exact one-time PR marker, independent receipt and PNG/hash verification. Declare actual render->world_definition dependency and unit edge; downstream versions updated without changing component source blobs. SDK #107 failure recorded in BUILD_TROUBLESHOOTING. No new workflow or gate relaxation. Actual frames pending; protect active CI before publication.

### WL-ART — reject placeholder art; quality-first direction
01.12.2026 / PR #13 / base c7569ef1ccf740ffa8e2af9f0071ac799fa90ba5. Owner rejected actual build178 art, approved stronger reference-based standard and clarified architectural style change is not graphics quality. ADR-0036, mandatory art standard, AGENTS, World Lab and stage evidence updated. RQ01–05 proposed as bounded implementation order within CIN01–06; no source/lock or pipeline change. Actual render experiments pending. Do not iterate rejected art or mistake CI for visual improvement.

### RQ01–03 — first large graphics experiment
01.12.2026 / PR #13 / base 1b607eff1791f86c88cdf9e24d6a615972cc9735. Owner approved combining RQ01–03. Reuse exact art GLB from PR14 (source db7f0d5, artifact 15420005961, SHA 8fa76545…), no old castle geometry. Actual street surface UV2, wet roughness map, localized entrance glass and motivated light, Cycles indirect/AO bakes for two surfaces; Mobile/Forward+ shared GLB with independent effects and frame hashes. Licensed car candidate may be unavailable; no fake primitive replacement or production asset promotion. Existing workflow opt-in diagnostic only, normal engine checks retained. No actual new renders, confirmed bakes, device metrics or art acceptance yet. S01 REWORK.

### RQ01–03a — same-step Blender invocation repair
01.12.2026 / PR #13 / base 3c925acdcb7f3f8fea9a8ef3f2c95c8e45a12c05. SDK #113, Godot #230 and packages #25 PASS; RQ artwork #181 failed before rendering with exit 127 after successful provisioning. Use absolute verified Blender binary; no scene or architecture changes. Preserve active Lighting CI before publication. New frames pending.

### 01.12.2026 — C09–C13/O1 closeout, fresh FULL repeat
PR13 base `97221fb3705e58b10371389895d663b484eec4da`: SDK 46526932085, Godot 46526931782, Lighting 46526931733 PASS; integration 46526931800 failed in existing RQ diagnostic (job 142232898955, step 41). Log shows missing PulseAudio/ALSA device and Godot ERR_CANT_OPEN, despite successful Vulkan Mobile initialization; existing strict error scan correctly fails. Select Dummy audio explicitly for this silent CI capture, not suppress errors; renderer, backend, hashes, frames and all validation remain unchanged. No art/runtime/source pin changes. Rebase prepared 8b0e812 closeout onto latest HEAD without reverting concurrent work. Exact trusted push marker runs existing fresh FULL twice, sequential independent runners, no prepared/task/generated reuse, no APK, no publisher. Each phase records actual checkout and SHA-256 inventories plus existing journals/artifacts. Historical C09–C13/O1 evidence remains valid for recorded SHAs; current FULL results pending. S01 REWORK, S02 blocked.

### 01.12.2026 — C09a/C09b/C10/C11/C12/C13/O1 closeout: VERIFIED
Technical CI optimization scope closed at tested checkout `8ca866b2429e4a1d30a7bc0a5b5cd7957157f7c6` (PR13). All five workflows on this HEAD passed: SDK 46530735757, Godot 46530735771, Lighting 46530735692, ordinary integration 46530735736, [Component packages 46530727951](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46530727951). The last ran two sequential fresh FULL phases, independent jobs, exact checkout verified from logs and four evidence archives. Producer jobs 142243743071/142248093343 and engine jobs 142245816101/142250765302 PASS; fresh artwork, component agreement, software Vulkan verification and engine pipeline steps executed; prepared/exact/task result reuse, extracted-tool cache, APK export and artwork publication skipped. Verified vendor archive caches restored. Source texture seed and same-phase handoff are existing verified inputs, not reused generated art across phases. No load tests or EC20.

Downloaded 18 actual ZIP archives (9 per phase), checked every archive SHA-256 against Actions metadata and CRC, all 37 producer and 31 engine manifest entries against actual archived bytes per phase (136 file checks total), and all four journal SHA-256 values against actual journal bytes. Both journals per phase report TECHNICAL_PASS, art 6/6 and engine 7/7 tasks PASS. Across phases 45/68 paths identical, 23 differ; all 18 hero Godot PNGs and old_01.glb identical (GLB SHA-256 cd4dc290b29d8da79af131ae0a5227d1c36dbb786c2ddf1e28363a560d3b2329). 22/38 PNGs identical overall; Blender reference frames, lab GLB/frames and some metadata/comparisons differ. This is a fresh technical gate repeat, NOT a global bitwise reproducibility claim or visual acceptance. No APK/device check in this pair; mandatory release gates remain unchanged.

Final disposition: C09a/C09b verified contract and historical Linux/macOS race/negative checks 46434379641; C10 verified immutable vendor archive cache, no proven speedup (46431936073 attempts 1/2); C11 and O1 verified full/compact and clean repeat 46456342246 attempt 2, review 3,629,921 B vs full 343,006,431 B (~98.94% smaller); C12 bounded experiment completed, no proven speedup, keep backend verification; C13 DEFERRED pending complete trusted Gradle/Maven dependency/plugin closure and hashes. C04b closed, C05b deferred. No further experiment in this agreed scope. S01 remains REWORK, S02 blocked; prod/PR14 untouched. Stop this CI optimization cycle; other work requires its own scope. This documentation-only closeout is not a new tested checkout or release authorization.

### Definition preview — first increment
01.12.2026 / PR #13 / base b0b16ad42dfe452f7cd701cc7559bdef440fd797. Owner identified blind Definition authoring as root workflow defect and suggested exploring stylized noir. Add Go-only preview CLI over exact resolved GRAC mesh with six clay/slot views, depth buffer, bounds, hashes and cache stats; tests for occlusion, deterministic output and invalid input. No new CI pipeline, no production mesh/style/gate changes. New tests and actual preview evidence pending.

### SN — Stylized Noir art bible and preview-first direction
01.12.2026 / PR #13 / base 66285bcdd29e8dbb525b244421280d8ac734e5df. Owner approved style bible after rejected photographic iterations. ADR-0037 supersedes photorealistic objective only, defines color palette, form grammar, eight object types, style kit, four color states, early actual Definition previews and SN01–03. Preview SDK #122 PASS, Godot #239 and Lighting #118 PASS; integration #190 failed at prepared package resolution, not demonstrated art failure. No runtime, asset, lock or workflow changes in this commit; art bible and current implementation clearly separated. Actual catalog preview evidence, interactive selection/comparison and stylized model/material work remain pending.

### SN01 — preview-first shape kit, local evidence (01.12.2026)
PR #13 / base f9f6e43ade2d89dc46effe38ec4e1b91f0b40488. Used actual verified Linux Core artifact 15462916255 from CI #191 (binary SHA-256 0568c707bf0626d4576b3ef031a54d6c773e0b0cbb5816dbdd80ccd5fdae30e5); exact three recipe identity source blobs restored and verified against lock. Local unpublished draft 1: 14,196 faces, 1,164 ms cold; actual preview exposed boxy silhouette. Revised candidate: setback attic, stronger vertical pier rhythm, altered cornice, recessed reusable office/attic windows, display and entry modules, roof. Catalog blob a5466a95c02e6a0f78fcdf7d9bcb5101fc77fa7e, SHA-256 b8934c74ec0c897dbc587765a0e2dada6182ae7de5a4558565a765199db6ab73; mesh SHA-256 449b7a1a9f14a0e650db47a04b6910b9006270050c9934915d0f54838bf452a8, 14,286 faces, 19,048 vertices, exact bounds 23 × 25 × 29 m, incremental 1,145 ms (40 built, 16 reused), repeat 864 ms (0 built, one root hit). Window 217 ms from CAS. Two orthographic-preview iterations run locally without Blender/Godot. Standalone inspector template prototype tested with exact two meshes in Chromium (loaded in-memory, filesystem navigation blocked); visible-face click identified attic_front and dimensions, silhouette/top change no JS errors. New integrated Go inspector command and SDK evidence step pending CI. Material candidates (diagnostic palette and starting coefficients), not runtime PBR. Canonical old_01 production catalog stays unchanged; no APK, final render or art acceptance. Restore previous grac_cli.go blob 8781d90445b5040b22b2106f9fc661812b62aee1 and route authoring commands through main.go: prevents authoring-only dispatch from changing prepared producer closure, which blocked CI #190/#191. Exact producer key restoration pending CI; no validation bypass. SN01 remains open for neutral Godot material A/B and richer shapes; S01 REWORK.

### SN01B — revised actual Definition and stylized shading experiment
01.12.2026 / PR #13 / base 7015ba2766e46fd70fdb8d6880ccb76a61665b21. SN01 SDK #124 passed including integrated Inspector and actual preview; Godot #241, packages #28, Lighting #120 passed. Locally revised front candidate as immutable v0.2.0: split plinth to uncover entrance, metal inlays, layered canopy/sign/cornices and spandrel accents. Exact old v0.1.0 retained. Preview executed and viewed before heavy rendering: 1,040 ms (13 built/18 reused), cached raw build 46 ms, size 23×25×29 m, 19,336 vertices/14,502 quad faces, mesh SHA-256 a70dc77b783cf74f1a6215008df0c83b6679830c9a0448f4f5eae51e91f52e95. Compared to prior shape; still deliberately simple, no artistic acceptance. New shared world-space shader adds coarse stone/brick joints and tonal variation, glass gradient, wet-road patches, diffuse bands, colored light/shadows and specular edge accents. Diagnostic converts actual GRAC quad mesh with outward normals to Godot slot surfaces; two camera views × neutral/dusk × standard PBR, surface-only custom lighting baseline, stylized direct lighting. Explicit existing Godot CI capture (not Android, no Blender), independent from prepared legacy asset. Shader and Godot visual comparison unverified locally: no installed Godot and network blocked. No claimed PBR equivalence, real glass transmission, reflection probe or final street assets/device metrics. No production changes. S01 REWORK.

### Asset Authoring v2 — one combined increment
01.12.2026 / PR #13 / base 172bbda9f660e25f33cc6a8c5d9e9e29dafee1b5. Owner approved geometry/surface/aging authoring expansion after SN01B actual 12 Mobile frames (run 46602906451 artifact 15464961442) exposed sterile surfaces. ADR-0038: additive bevel/profile/lathe, unchanged mesh v2 and legacy identities; separate age/semantic-slot appearance Definition, offline baked albedo/normal/ORM plus mask sidecar, existing prepared DAG and GLB export with content-based IDs, geometry and surface inspectors, new optional baked-map path in existing noir shader, matched 12-frame Godot diagnostic on reusable entrance v0.3.0. Tests added for geometry validity/determinism, assembly/inspector and mask semantics. Retire completed historical RQ and SN01B one-time capture requests (previous exact bytes retained in git). New code not yet verified by CI or rendered; no generic CSG, actual curvature/AO, true chips, runtime instance parameter system, mip-complete atlas or device profile. Current production whole building untouched, S01 REWORK.

### Author v2 — resource reuse hardening
01.12.2026 / PR #13 / base bb76fb4c085ef7dede300f8d59a57bb68280f50c. Owner reiterated immutable versioned resource reuse. Audit: raw GRAC and prepared nodes already cache; bake direct invocation regenerated maps and generated same logical refs for new content. ADR-0039 adds verified variant bake CAS, content-qualified prepared refs, runner cache, tests for cold/warm/change/corruption, actual two-instance parent using cached child with no supplied leaf and shared texture/material inventory. All five prior workflows passed on base. New proof pending; no automatic GHCR publication of new bakes, no renderer/production geometry changes. S01 REWORK.

### Concept Lock / Asset Library admission
01.12.2026 / PR #13 / base 0548c11490aa7f58c4cb97b92ba509128ed5de46. Owner approved the three-image hierarchy after highlighting risk of out-of-style/unneeded assets. Record private collage SHA-256 (no image publication), purpose/placement/reuse/reference roles and exact source pins for current building and entrance candidates; both REWORK. ADR-0040, metadata validator and negative tests in existing SDK. Previous 0548c114 all five checks PASS; Godot #244 reuse and larger assembly proof step PASS. New validator CI pending. No new art produced, no visual acceptance, no expansion or change of production assets.

### Asset Library v1 — window and entrance candidates (first artistic increment)
01.12.2026 / PR #13 / base 6ad7b2b6792419c0149bb7b0f0f6c88df4a9e11a. Concept Lock SDK #128 PASS. Previous 0548c114 all five checks PASS, including baked reuse and larger prepared assembly. Reuse existing opening dimensions and bevel/profile vocabulary. Entrance v0.4.0 (separate panes, kickplates, panel bead, drip rail) and window v0.1.0 (recess, profiled sill/lintel, mullion/transom), both passports REWORK. Shared R1 stone/bronze/teal material family; optional localized interrupted scratches, coating chips and gravity runoff baked offline into existing maps, old zero-detail behavior preserved. No true geometric chipping or transparent interiors. Retire completed Author v2 request and reuse existing Godot diagnostic for 12 matched entry frames plus four window/facade context frames from one cached prepared assembly. Geometry/mask tests, actual previews and render evidence pending. No new standalone city props, no production or acceptance changes.

### Asset Pipeline Performance — bounded first implementation
01.12.2026 / PR #13 / base fbb0de16d3e2a97b50cbb7b17d258c2d1b95e8bd. Owner approved bottleneck optimization and suggested moving Python computation to Go. All five base workflows PASS. Actual #246 author 71 s, window/context 21 s, capture 51 s; #244/#245 47/11 s author (different runner/cache, not controlled benchmark). ADR-0041: restore prefix transport for raw/bake/prepared CAS, bounded two-process resource batch, requested material variants and timing, manual draft/material modes, Go hot pixel kernel with native-vs-Python actual window benchmark (clean/aged, worker equality and decoded differences). No automatic promotion, no runtime or art changes. Existing Python producer retained, GHCR durable publication/shared atlases/family generation not completed. CI pending.

### Author performance — initial CI correction
01.12.2026 / base f55fcf8c5f299d5a55941b2f27476f433442377f. First native A/B unavailable: Godot #248 failed before jobs; probable job-env runner context error. SDK #131 failed isolated workspace due test subprocess pycache. Move env to the step, pass -B explicitly in test. No algorithm, contract or acceptance changes. Verification pending; no claim of Go parity or speedup.

### Native material production and language policy
01.12.2026 / PR #13 / base 8c40751ac1296f0ec2b97e0553a3144d0f67841d. All five previous workflows PASS. Godot #249 actual window (236 faces, 768²): Python raster+UV 5573/6435 ms; Go raw 1 worker 99/200 ms, 2 workers 64/130 ms; zero decoded differences across four maps and both variants. Owner approved Go-first measured migration and Rust where advantageous. ADR-0042 and AGENTS rule. Add native Go material-bake PNG/UV/prepared/cas command and corruption/worker tests; switch candidate and material-only producer to Go, retain independent Python A/B on both actual assets and visual inspection. Separate native content IDs, historical Python refs preserved. Full native producer CI pending; no full pipeline speedup claim, no production promotion.

### Family production — bounded parallel scheduler
01.12.2026 / PR #13 / base 803a8aedc4edb0b128ef1c3b28b9fc714a916dad. Native producer all five workflows PASS; #250 exact decoded and prepared parity on actual entrance/window; 16 Mobile frames. Cold native window 804 ms / entry 2101 ms concurrently; warm entry 30 ms. Owner requested efficient family parallelization. ADR-0043 one explicit request, shared GRAC futures, independent clean/aged tasks, largest first, one global budget <=CPU/4, stop on failure, verified prepared merge, family timings/cache receipts, tests and warm replay with one worker. Existing producer sources and cache keys preserved; CI integration and manual draft/material use scheduler; no new geometry assets or acceptance. CI pending.

### AF — Asset Factory v2 initial increment
01.12.2026 / PR #13 / base a85039e49b6091bb333864efa04d14a9799f2498. Owner approved AF01–AF10. ADR-0043 actual CI #251 PASS: restored-cache family wall 194 ms (4 workers) vs 302 ms (1), 0 geometry builds, 4 material tasks. ADR-0044 implements selected roots and deterministic byte-pinned inventory, existing scheduler and cache retained. CI now compares full/warm/subset and checks reuse. New CI pending. GHCR family publication, wider admitted variations, memory-aware scheduling, weather integration and new visual quality evidence remain open. No stage, production or release changes.

### AF05 — immutable family transport implementation
01.12.2026 / PR #13 / base fe81134c98097d3b0ebff8c18db5f2b7207e467a. Reuse GRAC GHCR node transport, add exact OCI closure validation and strict restore into new CAS with no sources/compiler; explicit trusted producer and read-only independent restore for four real admitted prepared leaves. Record catalog, digest and model checksums; require byte equality and zero builds. ADR-0045, ICD and locks updated. CI pending. No broader bake/raw remote restore, automatic publication, art acceptance, EC20 or prod changes.

### AF05 admission correction
01.12.2026 / PR #13 / base ce74a632. Component packages run 46627736998 failed before jobs; probable YAML colon in plain scalar fixed with folded condition. Static API review also identified OCIRegistry shape change; preserve old type and introduce additive PinnedOCIRegistry. No weakened gate. Full prior fe81134 five checks PASS. New fix pending CI; GHCR proof not yet demonstrated.

AF05 confirmed compatibility failure in SDK run 46627748290. Roll back rejected OCIRegistry shape to exact previous fingerprint; record reverse migration for immediate-parent comparison, preserve original baseline and all checks. Core/GRAC/SDK 0.2.0; strict restore additive. Pending verification.

AF05 producer correction: c00ad2c SDK/Godot/Lighting/integration PASS, Component packages 46628850726 failed at wrong one-node assertion after publication command. Native catalog has leaf and assembly; record both pins from actual plan. Consumer requires byte equality, zero builds and one reused root. No weakened closure. Verification pending.

AF05 post-commit source review of 541c1ace detected doubled newline escape in keys.txt generation; use explicit chr(10) separator, preserving strict two-node assertion and pin set. Queued CI on 541c1ace not moved; corrected commit prepared, verification pending.

### DS — multi-city definition first increment
01.12.2026 / PR #13 / base f78c1fd1dcc905ea5c258cc7fb8ec002160fa90f. Owner approved city-agnostic engine and district policies. AF05 all five workflows PASS, independent GHCR producer/consumer run 46629947606, four prepared variants and eight nodes restored with zero builds, eight output SHA checks OK. New additive City Definition, existing preset inheritance, six district profiles, four street contexts, deterministic asset selection and independent surface policy, transition helper, synthetic second package and CI repeat. ADR-0047. Actual road materials, lighting/weather adapters and district rendering pending. Earlier unmerged alternate asset catalog ADR-0046 reserved and requires rebase; no scope expansion or prod change. New CI pending.

### DS06/DS08 — district material adapter
01.12.2026 / PR #13 / base d7e99e5039e6c73d2bd0a3e699d6432ace4ad1c8. SDK city resolution run 46633590931 PASS; other base checks in progress during preparation. ADR-0048: explicit family concept/passport inputs, recompute City Definition, shared raw GRAC roots, versioned static age/maintenance policy, reuse existing native producer and bake CAS, actual six local prepared GLB/map combinations. SDK serial/warm comparison and geometry/UV equality required. Three dry procedural road candidates reference existing asphalt catalog revision and produce deterministic albedo/normal/ORM/damage maps; no production road application, Weather/Lighting integration, GHCR roundtrip for these variants or actual rendered frames. No production changes. Verification pending. Prior alternate-family catalog remains to be rebased.

### AD00 — direction lock and legacy work separation
01.12.2026 / PR #13 / base b2984a5322b2a6b7e9b62582581ad5fbb0ca244a. Owner reconfirmed all-sided illustrated cinematic 3D and flagged drift back to old_01. Root cause: older binding stage/task prose contradicted ADR-0035/0037 and current concept. ADR-0049/PRODUCT_DIRECTION establishes canonical target, frozen legacy technical fixture, single active AD01 pointer, all-view real evidence, no closed-loop rework. Clarified key docs, added narrow CI direction marker guard and tests. Existing release and technical gates preserved. Base all five workflows PASS; new doc/test CI pending. No runtime, asset, schema, lock or production changes. Next AD01, not old_01 tuning.

### AD01 — illustrated material policy and real baseline review
01.12.2026 / PR #13 / base 6c5f2960eb2b72c91d97bac809b31abdf961e995. Current direction checks PASS (four triggered workflows). Downloaded CI artifacts 15480862605 and 15482005604, verified CRC, 30 district resource hashes and all 16 Godot frame hashes; inspected clay sheets and actual context frame, road albedo/masks. Baseline REWORK: regular stone-like crack grid and square repairs; flat panel/context and dark glazing; modules retain useful depth. ADR-0050 introduces explicit art policy, palette and lower micro-detail via existing atlas, separate coarse dry road algorithm, unchanged geometry and old identities. New unit and actual A/B CI pending; no claim of improved Godot art or performance. AD01 remains current; next inspect actual outputs, then AD02. No production or legacy geometry change.

### AD01-R1 — separate engine contracts from content
01.12.2026 / PR #13 / base b7bed1af56d3e046bfdfb8db3e8c5546df53e1af. Owner requests removal of rejected old_01 and questions asset-bound tests. Base all five CI workflows PASS. ADR-0051 supersedes indefinite active-tree legacy retention. Inspector tests now use a synthetic primitive + repeated/rotated composition in an isolated root without city/style inputs; explicit style is optional. Generic GRAC CLI round-trip uses the same dedicated testdata fixture; content preview uses current window/entry family instead of the rejected building, and generic journal/import fixtures are neutral. Existing old asset-specific compatibility checks kept separately until real migration, not skipped. No claim of complete old_01 deletion, runtime change or new visual acceptance. Next: remove model-specific orchestrator/registry/route and runtime coupling, then delete dependent artifacts and obsolete active definitions. New CI pending.

### AD01-R2 — generic engine job and independent tests
01.12.2026 / PR #13 / base a2a1a89b213dbb9c219311bf2c38deaa38ee31c8. All five prior workflows PASS. Owner requires architecture/tests independent of concrete Definition. ADR-0052 adds explicit job manifest using same Pipeline Core, generic mesh compile/validate/prepared export, independent isolated test roots and journal/tamper checks, synthetic city/material/art/authoring tests, arbitrary semantic role map, explicit geometry proof manifest, target-derived compatibility and unit-contract checks, root discovery independent of product registry. Existing product baseline remains selected at content boundary; legacy adapter and runtime remain to migrate. Updated component/unit pins and test inventory. SDK job CI and existing checks pending; no claim of full deletion or art/runtime acceptance. Next remove remaining product-specific orchestration/scene coupling and obsolete assets after equivalent validation.

### AD01-R3 — prevent recurring Definition dependence
01.12.2026 / PR #13 / base 1e20de80e59b97083b3297651105b1ab6acf7727. All five prior workflows PASS. Owner approved DI-01–DI-10 and actual isolation. ADR-0053 extends the existing architecture validator using Go AST/Python AST and lexical sources, exact historical/previous ratchet, independent SDK all-package race/vet/build + two interchangeable job manifests, portable Weather headless tests and synthetic fixture cleanup. Existing content and runtime gates retained. New CI pending; no full portability or old model deletion claim. Remaining migration: explicit product composition and remove old producer/scene/catalog dependencies, then expand isolated tests to remaining services.

### AD01-R4 — isolate studios and retire rejected candidates
01.12.2026 / PR #13 / base 7de492f3226df408472fcba38caf76391c6ac369. Prior six workflows PASS. Actual downloaded independence report 15489559323: 160 remaining occurrences, 9 removed, zero new. ADR-0054: material catalog and recipe roles explicit, actual recipe receipt identity, synthetic material and lighting tests; portable Lighting Studio uses the same Core lighting actions in a minimal project and explicit reference inputs; separate content-free Python suite. Runtime prepared scene injection, arbitrary material roles, no rejected placement in active preview; historical layout row and opt-in legacy capture temporarily remain. Deleted second stylized catalog and obsolete capture, pruned first catalog to 19 reusable nodes (85 removed), removed building passport and district old entity dependency. New CI pending, no new art/device acceptance, no complete original legacy deletion. Remaining original Blender/Android/registry/package migration is the blocker.

### Owner execution rule — 01.12.2026
PR #13 / base 2938a6329da112e8b16ac913dd8a5fe803cdec22. Owner rejects repeated intermediate legacy migration work. AGENTS now prioritizes direct outcome delivery in large coherent increments, removal of rejected implementations and exclusive dependencies, compatibility only for actual supported consumers, proportionate documentation and relevant validation. Product Direction aligned. Documentation-only change; existing Android failure from obsolete prepared package remains unresolved; no code or CI fix claimed.


### AD01-R5 — native prepared runtime handoff

The active integration path uses current native prepared candidates and independent Godot byte/import validation. Removed the retired placement from the active layout/catalog/lab; the empty site is intentional. Old CLI execution and producer/release jobs are blocked. Legacy static plans and pinned sources still exist; complete deletion is outstanding, not a supported compatibility requirement. APK release remains blocked. New CI verification pending.

### AD01-R5 — direct retirement
01.12.2026 / PR #13 / base c13fec955c1be91d4f071c57c2962bc3b02182c6. Removed original rejected model Definition, registry, Blender producer, fixed captures, obsolete artwork/compiled transports and exclusive tests; removed legacy workflow jobs and task compatibility plans. Current native prepared producer, independent Godot handoff, GRAC/CAS, material laboratory and portable lighting/weather remain. Unsupported pre-release task modes intentionally retired per owner instruction; public Go/schema checks retained. No replacement building, release approval or APK. New CI pending.

### AD01 — restore style kit data only
01.12.2026 / PR #13 / base 3f182a5c4a0051697b5b2ea5b10bf071fdc4db05. Recovered 94 versioned nodes from 7de492f (original and revised stylized catalogs), 113 total; 27 reusable module roots, 15 floor, 7 facade, 1 roof, 2 window, 2 storefront. Excluded both rejected building assemblies and their exclusive core meshes. Restored two building presets as style defaults without the old locked dimensions. No new building or production placement. Existing GRAC/CAS/compiler code unchanged; explicit content CI verifies all roots cold/warm/local pack restoration with actual hashes. GHCR transport already exists but this check is local, not new remote publication. New CI pending. No additional ADR or engine refactoring.

### AD01 — owner-approved first street visual target
01.12.2026 / PR #13 / base fb5d218de1dc783e7c9e6530e601b9ce552c27be. All five previous triggered workflows PASS. Existing Concept Lock updated with three exact PNG digests and priority/role separation; owner approves art direction, not rendered product. Product Direction and CURRENT_STATE aligned to one diagnostic street as next large increment; no new renderer/architecture work. Images remain chat/exported archive, not Git binaries. No geometry changes or new implementation claimed in this reference-lock commit.

### AD01 — assemble the first diagnostic street
01.12.2026 / PR #13 / base 6da025e; all four prior workflows PASS. Add fixed 150 m street Definition, 12 stable placements, three typology roots over existing floor/window/storefront nodes, new dimension-specific roof/vertical parts only, and a narrow polygon-to-compiled GLB diagnostic adapter (no new geometry compiler). Existing Godot workflow captures day/dusk/wet-night in forward/reverse/overview with SHA and invariant transforms; shared style shader, lamp/road context proxies. Technical and visual verification PENDING; no S02, APK or production changes.
