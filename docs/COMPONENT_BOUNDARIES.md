# Обязательные границы компонентов Gotham

Статус: нормативный регламент для всей дальнейшей разработки. Модель: **модульный монолит в одном Git-репозитории, готовый к поэтапному выделению репозиториев**. Физическое размещение не определяет архитектуру. `components.lock.json` — машиночитаемый реестр владения и версий; этот документ — обязательный ICD (Interface Control Document) верхнего уровня. `AGENTS.md` требует его соблюдения. Стадии из DEVELOPMENT_STAGES.md и проверки STAGE_VALIDATION.md остаются обязательными.

> Актуализация 30.11.2026: EC11/EC16 и CI-14. Основной граф и владельцы сверены с действующими locks 03.12.2026; датированные дополнения — исторические свидетельства и прежние контракты, а не заменяют более поздний [GRAC ICD](RECURSIVE_ASSET_COMPILER.md), [ADR-0028](adr/0028-blender-free-assembly.md) и [ADR-0029](adr/0029-ci-profiles.md). Точные владельцы — lock-файлы. Статус реализации — [CURRENT_STATE](CURRENT_STATE.md).

## 1. Владение и запреты

| ID | Единственная ответственность | Внешний контракт | Что не делать |
|---|---|---|---|
| materials | Каталог, лицензии, исходные карты, рецепты обработки, PBR-адаптер | catalog.json, recipe.json, provenance.json, material-studio.json, карты с SHA-256, material_adapter | Не строить здания, не менять сцену/свет, не управлять городом |
| render | Blender-экспорт, лабораторные сцены, камеры, освещение, рендеры | GLB + manifest, lab_spec, PNG + metadata, отчёт эксперимента освещения | Не утверждать художественное качество, не менять топологию города или исходные материалы |
| quality | Независимые проверки геометрии, ресурсов, визуальных свидетельств, интеграционных тестов | Валидаторы, отчёты, ошибки, метрики, вердикт эксперимента | Не исправлять чужие ресурсы незаметно, не подменять проверку генерацией |
| runtime | Godot-приложение, сцены, визуализация, поведение, Android | Импорт утверждённых ресурсов/manifest, параметры времени/света, Android package/version | Не зависеть от Blender, Python-инструментов, CI или лабораторных ресурсов при работе телефона |
| world_definition | Декларативная география, AssetNode, пресеты, наследование, размещение | Versioned schema, cm, typed refs, resolved DAG inputs | Не исполнять рендер, не изменять runtime самовольно |
| core | Оркестрация, зависимости, исполнение, журнал, безопасность путей; отдельный unit core.grac — алгоритмы компиляции | CLI, profiles, DAG/CAS, Mesh IR v2, prepared static GLB, journal | Оркестратор не содержит доменных алгоритмов; GRAC отделён как package; не смешивать PBR/renderer/art approval |
| central integration | Сборка продукта, версии компонентов, доставка и проверка артефактов | components.lock.json, verify_components, CI, integration-manifest.json | Не содержать реализацию предметной логики компонентов |

Файлы могут пока оставаться на прежних путях. **Владелец каждого исходника ровно один**, определяется lock-файлом, а не названием каталога. Например, material_adapter.py принадлежит materials, capture adapters — render, конкретные Definition — world_definition; алгоритмы GRAC выделены в core.grac. Исторический компонент architecture и его удалённые исходники не являются активными владельцами. `tools/integration/`, CI и глобальные регламенты принадлежат центральному интегратору. Не использовать безымянные common/utils как обход границ. Выделять общий контракт только при наличии реальных потребителей; за ним закрепляется один владелец.

## 2. Зависимости и взаимодействие

Разрешённый граф потребления (стрелка означает «потребитель зависит от поставщика»):
- materials, world_definition: без зависимостей на другие компоненты.
- runtime → materials, world_definition (контракты данных, а не Python-код).
- render → materials, runtime, world_definition.
- quality → materials, render, runtime.
- core → materials, render, quality, runtime, world_definition; core.grac → world_definition.compiler.
- Точные прямые зависимости submodules и версии — `docs/examples/submodules.lock.json`; граф выше отражает component lock, не разрешение новых импортов.
- central integration → core и контракты всех компонентов; обратных зависимостей нет.

Граф должен быть ациклическим; добавление нового ребра требует обоснованного ADR, обновления ICD, версий и проверок. Запрещены импорт приватной реализации чужого компонента, неявное чтение/запись чужих файлов, обратные вызовы оркестратора из компонентов и обход валидаторов. Существующие прямые импорты разрешены лишь как временные публичные адаптеры: material_adapter для render; validate_lab для quality. Старый architecture/recipe удалён EC11; Mesh IR передаётся по явному контракту. Не наращивать привязку к абсолютным путям, структуре соседнего репозитория и глобальному состоянию. Перед выделением компонента заменить оставшиеся жёсткие пути явными аргументами/адаптерами. Для Godot пути res:// остаются внутри смонтированного проекта; это не контракт произвольного внешнего каталога.

## 3. ICD — границы данных и исполнения

| Поставщик → потребитель | Интерфейс | Инварианты и проверка |
|---|---|---|
| world_definition → core.grac | AssetNode v2, resolved graph, recipe keys | Сантиметры, typed refs, наследование отдельно от композиции; валидировать циклы/границы/placements |
| core.grac → render / prepared export | Mesh IR v2 / compiled static surface | cm, Z-up; GLB metres/Y-up; canonical dimensions from selected Definition; exact baseline where required; normal/UV/PBR в prepared surface; нет Python geometry fallback |
| world_definition → quality / core | Explicit versioned geometry contract / regression baseline | Exact SHA, topology, slots, dimensions; изменение утвержденных инвариантов требует явного review |
| central integration → engine | Prepared package facets + OCI digest + receipt | Проверить closure и хеши, exact model/material reference relation; отсутствует совместимый пакет → BLOCKED_ASSET; не запускать Blender |
| materials → render/runtime | catalog.json, recipe.json, material_adapter, source maps | Стабильный material ID/revision; sRGB albedo, линейные normal/roughness; физический UV scale; pin SHA-256 и CC0 provenance; validate_catalog/test_studio |
| materials → quality | material-studio.json + provenance.json | Исходные и производные хеши, размеры и лицензия; не считать обработанный цвет утверждённым |
| render → runtime | Verified prepared GLB inventory + layout + manifest | SHA GLB, catalog/studio hash, размеры, группы материалов, версия схемы; validate_asset и registry budget |
| render ↔ quality | Blender/Godot PNG и metadata, lab.glb + lab manifest | Один GLB/catalog/spec/camera; реальные кадры, режим рендера, проверяемые размеры, RGB-метрики и хеши; check_frames/validate_lab |
| render → core | Lighting sweep, candidate, actual validation | Сопоставимые входы; результат эксперимента не изменяет runtime автоматически; отдельная визуальная проверка |
| core → central integration | План, art/engine/lighting journals | Объявленные входы/выходы, владелец выходного файла, SHA-256, статус, ошибка; TECHNICAL_PASS не равен художественной приемке |
| central integration → продукт | Версионированный APK + integration-manifest + SHA256SUMS | Совпадающие resolved-components на обоих runner; подпись, manifest, ABI; подтверждённое имя и checksum; повторная проверка и телефон |

Каждый новый или изменённый контракт обязан содержать: поставщика/потребителей, версию схемы, обязательные поля, типы и единицы, входные/выходные пути (передаваемые явно где возможно), допустимые значения, формат ошибки, ограничения ресурсов, способ проверки, совместимость и правила миграции. Не менять значение существующего поля без изменения версии контракта. Не передавать JSON/команды через невалидируемые произвольные строки. Файл результата публикуется только после проверки; промежуточный/старый файл не является успешным результатом. Передача файлов должна фиксировать хеши и источник. Чистая приёмочная сборка использует точные входные ресурсы и текущие validators; EC16 prepared consumer проверяет готовые ресурсы, не выдаёт исторический producer journal за свежий. FULL/release остаются свежими до отдельного решения.

## 4. Правила каждого изменения

1. Определить компонент-владелец и контракт до редактирования. Изменять минимальный набор файлов; межкомпонентная задача оформляется как несколько явных изменений и центральное обновление зависимостей.
2. Сначала тестировать компонент независимо; затем выбирать затронутые потребители по CI-14, при неизвестной/неподтверждённой области — FULL. Перед приёмкой весь центральный CI и clean repeat обязательны. Новый файл обязан получить владельца и тест; запрещено переносить ответственность между компонентами только ради прохождения CI.
3. При изменении исходников обновить версию компонента, Git blob pins, source commit и точные зависимые версии в lock. Версии внутренних снимков не являются внешними релизами. Несовместимое изменение ICD требует согласованной миграции всех потребителей.
4. Не менять соседний компонент скрытно. Не копировать чужие алгоритмы, параметры материалов и света. Использовать единый источник истины, публичный адаптер или версионированный артефакт.
5. Не расширять реестр «на всякий случай». Новые Bake/LOD/Reflection/Performance задачи получают владельца в существующей области либо отдельный ADR с обоснованием. Pipeline Core остаётся единственной точкой запуска.
6. Перед публикацией: verify_components, unit/contract tests, граф задач, проверка фактических артефактов, повторная чистая сборка; критерии художественной/физической приемки отдельно. Записывать ошибки и доказательства в соответствующие журналы. Не менять prod без согласования.

## 5. Проверка готовности к выделению репозитория

Для каждого компонента последовательно:
- Сформировать точный список принадлежащих ему файлов из components.lock.json, определить публичную поверхность и отдельно перечислить внутренние модули.
- Предоставить собственный entrypoint, локальные тесты и минимальный пример контракта/fixture без исходников других компонентов; зависимости получать через явные версии и интерфейсы.
- Убрать предположение о соседних каталогах; передавать workspace/input/output и конфигурацию через адаптер. Generated assets, кеш и .blend/PNG не смешивать с исходниками. Утверждённые ресурсы хранить в долговечном версионированном хранилище; временные Actions artifacts не считать релизами.
- Проверить независимый clean checkout: тесты компонента, затем публикация immutable version/commit или digest. Заменить source.kind=local в центральном resolver только после реализации и тестирования внешнего формата.
- Центральная сборка с внешним pin должна воспроизвести контракт, хеши/бюджеты и контрольные кадры (в пределах согласованных критериев). Повторить на чистом checkout; проверить rollback на прежний pin. Удалять локальные дубликаты только после доказанной замены.
- Не создавать отдельные серверы/БД/очереди только ради разделения репозиториев. Go packages/modules, Python adapters, Godot resources и артефакты выбираются по характеру компонента.

## 6. Что реально обеспечено сейчас

CI уже проверяет уникальных владельцев файлов, версии, циклы, blob pins и полный central manifest; DAG проверяет файловые контракты и владельцев выходов. Изолированные source/workspaces, локальный CAS и ограниченные GHCR packages реализованы и проверены в отдельных сценариях; полной OS-изоляции, статической проверки всех межкомпонентных импортов и автономных репозиториев нет. Этот регламент устанавливает обязательное правило ревью; нарушения не считать разрешёнными только потому, что CI не умеет их обнаружить. По мере развития добавлять автоматические проверки границ. Текущий режим local_snapshot — осознанное решение владельца, а не повод создавать новые монорепозиторные связи.

## Дополнение ICD: Lighting Lab v2

Render owns profile selection, sweep/candidate metadata and measurement algorithm; quality validates pinned Blender references; core passes explicit profile into the existing adapter and tracks all three reference PNGs. Profile is one of neutral/warm/night; colors, energies and emission scale come from lab_spec. Schema 2 metadata includes profile and profile_settings; candidate/actual must match exact profile and source hashes. Reports include fit and holdout errors (RGB levels 0–255), emissive per-material error and per-channel clipping fraction 0–1. Nonzero exit for mismatched evidence; REWORK for quality threshold miss. Previous schema 1 evidence remains historical only. No new dependency on runtime internals, no new component. CI matrix artifacts and journals are profile-suffixed. No automatic transfer to product lighting.

Lighting Studio detailed interface: [LIGHTING_STUDIO_ICD.md](LIGHTING_STUDIO_ICD.md). Render owns the policy and candidate selection. Core declares the policy and reference lock as inputs; no new dependencies or duplicated material logic.

## Дополнение ICD: Toolchain Cache v1 (central integration)

Central integration owns `toolchain.lock.json`, `tools/integration/toolchain.py`, provisioning shell adapters, their tests and CI cache transport; none is owned by the six domain components. Provider is central integration, consumers are CI workflows provisioning the existing Core/render/runtime toolchain. Schema 1 fields: platform, tool ID, exact version, archive basename, positive size in bytes, SHA-256 (64 lowercase hex), HTTPS URLs and digest provenance. Public adapter: `toolchain.py TOOL VERSION CACHE_DIRECTORY` returns the verified archive path on stdout; diagnostics/timings on stderr; nonzero exit on mismatch or unavailable verified download. Cache keys include OS/arch, tool ID, lock hash and schema namespace; no partial matches or reuse of unverified executable trees. On every hit/miss verify archive bytes against the checked-in lock before extraction. No generated project outputs or signing secrets in this cache. Source versions and all component pins remain independently controlled. Change schema explicitly for incompatible formats; revalidate affected workflows after any tool pin change. A clean project acceptance run may restore exact verified vendor inputs, but must regenerate all project artifacts and pass all existing validators; cache benefit needs separate measured cold/warm evidence.

## Дополнение ICD: Android export profiling (C03a)

Central integration owns `tools/integration/gradle_timing_wrapper.sh`, its regression tests and workflow. Instrumentation is installed only into fresh verified Android template directory. Input: original executable wrapper in the same directory and `GOTHAM_GRADLE_TIMINGS` path outside project outputs; delegate all original argv/streams and return code unchanged. Profile TSV schema v1: header elapsed_seconds / exit_code, nonnegative integer seconds, integer exit code per actual invocation; aggregate directory sizes in KiB are diagnostic only. Never log arguments/signing data. Missing original, missing/invalid successful timings or nonzero exit fails export; preserve APK verification independently. No runtime/component dependency changes or Gradle/Maven caching. Affected-task/isolation design: [ADR-0007](adr/0007-bounded-incremental-pipeline.md).

## Дополнение ICD: Source workspace probe v1 (C04a)

Central integration owns `tools/integration/component_workspace.py` and its fixtures; it verifies extraction readiness only, not production execution. Input: validated local_snapshot resolved report and fixed component ID architecture/materials. Copy exact files in dependency closure into a fresh temp directory; verify bytes and exact file set before/after fixed offline tests. `--output` creates a new JSON file (schema 1, scope source_tests_only, lock_sha256, checks with component, status SOURCE_TEST_PASS, component IDs and per-file SHA-256). On failure no successful report is produced; reject unexpected writes, symlinks, missing/tampered files or test errors. Python isolated mode is not OS filesystem/network sandbox. CI artifact is diagnostic; no stage acceptance, reuse or independent repo claim. No new domain dependencies.

## Дополнение ICD: Affected task diagnostic v1 (C05a)

Core owns `pipeline_affected.go`, tests and CLI dispatch. Central integration owns invocation/evidence transport. Input: registered asset old_01, existing profile, exact 40-character base commit SHA; Git committed diff plus checkout state. Output JSON schema 1: base/head, profile, asset, changed_paths, global_paths, unmapped_paths, affected_by_known_inputs (task ID, changed inputs, affected dependencies), additional_prerequisites, full_plan and full_plan_reasons. Existing DAG validates ordering and propagates effects. Known source annotations are explicitly incomplete, not a proven per-task cache key. Unsafe path or invalid DAG fails; missing history, dirty checkout, unknown/global changes retain full plan. Always execution_authorized=false and full_clean_required=true. No task execution, no cache authorization, no change to existing task journal schema or validators. C05b requires independently verified task-scoped input and tool/environment closure and isolated outputs; fresh full acceptance remains mandatory.

## Дополнение ICD: isolated Blender tasks v1 (C04b)

Core owns staging, file verification and the bounded pair scheduler. Render/materials/architecture keep their existing scripts and contracts. Input per task: exact declared relative source and generated input files; strict nonempty regular bytes, no symlink, SHA-256 checked before/after copying and execution. Fresh temp source directory and separate scratch; declared outputs only, all verified before exclusive publication to main workspace. Missing/extra/changed files or any process failure = error and BLOCKED journal; never start art_validate or art_package until both tasks pass. Only lab_blender and hero_blender may share parallel_group=blender_art, after materials, with no path overlap (including ancestor/descendant). GOTHAM_ART_WORKERS unset (legacy), 1 (isolated serial, 4 threads), 2 (isolated parallel, 2 threads each); invalid values fail. Current CI uses 2, manual serial A/B possible. Existing task journal schema and output filenames unchanged; optional plan field parallel_group. No OS sandbox, no independent repository, no cache authorization, no change to domain contracts or stage gates. [ADR-0008](adr/0008-isolated-blender-pair.md).

C04b corrective Core 0.1.7 (#80): Core passes the verified absolute staged builder path to Blender, with child cwd and PWD set to stage. Never resolve a relative --python against the original checkout. Actual adapter subprocess fixture checks both worker modes. No change to domain contracts, validators or declared output sets.

C04b decision update (30.11.2026): central CI now defaults to 1 (isolated serial); 2 remains opt-in via manual workflow dispatch. Overrides prior experimental CI default above; Core interface, thread request, outputs and all validation gates unchanged. Core 0.1.7 and exact component pins retained. See ADR-0008 and CI_OPTIMIZATION; new serial real CI/repeat pending.


## S01-13 diagnostic hero lighting A/B v1

Render owns the optional research scene behavior in existing hero capture (not runtime). After six existing official PNGs, same manifest views, same old_01 GLB and filmic Mobile/Vulkan, restore night profile and vary only key energy 0.52→0.78; for each of three views the fixed ABBA order produces ab_night_<view 1..3>_<a1|b1|b2|a2>.png and metadata.json hero_lighting_ab schema 1 (order, variable, baseline/candidate energies, per-capture stability). Quality owns check_hero_lighting_ab.py; validates real PNG size/variation/stability and metadata, measures repeat noise and minimum effect, outputs hero-lighting-ab.json and hero-lighting-ab.png. MEASURABLE/INCONCLUSIVE diagnostic only, never artistic approval. Core declares all 12 new output/input files and report/sheet in existing hero_godot/hero_compare tasks; same DAG IDs, existing 12-frame validator unchanged, no resume for either. Central transports existing artifact directories; all output hashes in engine journal included in integration manifest evidence. No dependency edge/runtime change, no transfer of Material Lab factors. Render 0.1.4, quality 0.1.2, core 0.1.8; initial actual CI/clean repeat pending. See ADR-0009. C04b isolated serial #83 clean repeat verified, C05b deferred as documented in CI_OPTIMIZATION.

S01-13 outcome (30.11.2026): #86 attempts 1/2 verified, same GLB and 18 identical Godot PNGs across this pair, MEASURABLE diagnostic; S01 remains REWORK. No runtime promotion, no interface or version changes in final documentation reconciliation. [STAGE_VALIDATION](STAGE_VALIDATION.md), [ADR-0009](adr/0009-hero-key-light-ab.md). Bounded central iteration complete; owner direction required for subsequent art work.

## Weather Studio staged integration (ADR-0014)
The nested research project is isolated from root Godot import/export; no production dependency or seventh lock component is introduced in W-INT01. Existing Object Surface Contract v1 is the research interface; asset compiler owns bounded physical zones and visual batches, weather owns stores/flux, visual adapter owns rendering, stable IDs across LOD. Do not silently extend v1. Production addon adoption needs versioned ICD, pins, tests, no lab APK resources and device evidence. See PR #18 and ADR-0014.

## C09a/C09b — component CI ICD
Central owns declarative CI metadata and workflow inventory; Core 0.1.9 consumes canonical lock plus metadata as a diagnostic extension of affected. Production dependencies/versions and ownership remain canonical lock fields. Task references resolve against existing profiles; workflow references resolve against actual workflow files. Weather remains isolated research. component_impact includes contract_valid, recommendation=FULL, full_workflows, changed_owners, affected_components, research_affected, unknown_paths, shared_paths and known hints. Malformed or incomplete reference contracts cannot authorize execution; SDK CI rejects invalid contracts. No gate/ownership/runtime change.

## Incremental build and registry policy
Root AGENTS.md CI-01…CI-09 is normative for component ownership, build identity, immutable GHCR artifact transport, restore/rebuild and complete assembly. Current lock remains local_snapshot; Core transport verified, artwork package pilot pending, cross-run production reuse not yet authorized. Ordinary integration CI does not require APK; packaging/device/release acceptance retains all signature, ABI, manifest and clean-repeat gates. See ADR-0015–0018 and COMPONENT_CI.md.

World Definition 0.1.0 owns sdk/worlddefinition and world-definition catalog/schema; Core consumes it through definition profile. No runtime, render or geometry dependency until approved migration. Definition keys are content diagnostics, not artifact reuse authority. ADR-0019.

## C11/O1/C12 CI evidence boundary
Central integration owns verify_weather_evidence.py and the verification job; inputs are full/compact run artifacts and exact source SHA. Output verification.json schema 1 reports diagnostic-only status, manifest hash, file counts and selected file hashes. Invalid/missing inventory, hash or source mismatch fails; no weather simulation, image or runtime change. Lighting C12 changes provisioning only; required backend checks unchanged. C13 deferred. See ADR-0015 and COMPONENT_CI.

### Hierarchical build units (ADR-0023)
Submodule catalog partitions canonical owned files, exact dependency versions and existing task hints; no new domain ownership or artifact production. A unit version is independent of unrelated siblings. Parent version tracks changed composition. Go source keys do not authorize task skips. Core v2 binary identity covers the Go compilation closure, not the entire product lock.

### Asset Compiler pilot (ADR-0024)
Render/materials still own model production; Core's existing art DAG is canonical. Central integration owns asset_compiler.py and immutable transport, sealing producer metadata plus exact DAG/journal output hashes. Asset consumer accepts the same clean checkout and full tracked source identity only, with an explicit trusted OCI digest; returns REUSED_VERIFIED diagnostic receipt, not a fresh art journal. Engine verifies transferred bytes and reruns the existing handoff and all engine validators. No runtime, material, geometry or public component API change.

### Asset Compiler v2 (ADR-0025)
Core 0.1.13, core.sdk 0.1.1: existing executor optionally calls central asset_tasks.py for the three existing isolated serial producer tasks. The package adapter uses Go-declared inputs/outputs, relevant canonical source files and unit versions; no independent DAG or new domain owner. Separate immutable task package manifests, source provenance and receipt; never copy old journal or claim a fresh Blender run. Engine consumes only verified asset bytes and fresh current packaging metadata. Frames and GLB remain atomic within each existing Blender action; separating frame generation is a future contract change.

### Verification completeness (ADR-0030)
Every production build unit in the canonical submodule lock must have a matching entry in [unit-verification.json](examples/unit-verification.json), pointing to real owned test or validator files and existing CI workflow/step. SDK CI reconciles the actual Go module/task plans, canonical ownership/dependencies and declared verification; missing/stale entries fail. A downstream consumer may verify a supplier through declared dependencies. The report proves reference consistency, not execution or semantic completeness. All actual tests and acceptance gates remain mandatory. Research and central orchestration retain their separate contracts.

### Automatic static import boundary check (ADR-0031)
`validate_import_boundaries.py` uses Go AST, Python AST and literal Godot resource references. Canonical component and unit locks determine allowed edges: direct for code, declared transitive for tracked data. Unknown/ambiguous imports and undeclared links block SDK CI. Generated files remain separately verified handoff contracts, not source imports. Report `build/import-boundary-validation.json` names source/line/target and owner units. This is not a full dynamic load/type/IO analysis; central orchestration and Weather Studio retain separate scopes. No broad exceptions or changes to gates.

### Versioned public contract compatibility (ADR-0033)
`validate_compatibility.py` checks bounded static Go declarations, JSON wire fields/schemas and real S01 task IO from both current and exact baseline Go plans. `docs/examples/compatibility-policy.json` pins the verified baseline and exact reviewed migration records; versions and dependencies remain in canonical locks. Changes that cannot be established additive require explicit migration, version bumps and consumer updates. Report `build/compatibility-validation.json`; no semantic or device acceptance claim.

C09–C13/O1 evidence: full/compact repeat 46456342246 verified independently, 2003/4 files, exact source 4ed893f84e34b9b68add0e72a226bb52e1d09e53. No interface change, no gate relaxation; C13 remains deferred. Details in CI_OPTIMIZATION.

### World Lab evidence (ADR-0035)
Render's diagnostic capture reads the immutable World Definition fixture for evidence hashing; declare the direct render -> world_definition and render.lighting -> world_definition.compiler dependencies. Existing runtime and hero acceptance boundaries remain unchanged.

### 01.12.2026 — C09a/C09b/C10/C11/C12/C13/O1 closeout: VERIFIED
Technical CI optimization scope closed at tested checkout `8ca866b2429e4a1d30a7bc0a5b5cd7957157f7c6` (PR13). All five workflows on this HEAD passed: SDK 46530735757, Godot 46530735771, Lighting 46530735692, ordinary integration 46530735736, [Component packages 46530727951](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46530727951). The last ran two sequential fresh FULL phases, independent jobs, exact checkout verified from logs and four evidence archives. Producer jobs 142243743071/142248093343 and engine jobs 142245816101/142250765302 PASS; fresh artwork, component agreement, software Vulkan verification and engine pipeline steps executed; prepared/exact/task result reuse, extracted-tool cache, APK export and artwork publication skipped. Verified vendor archive caches restored. Source texture seed and same-phase handoff are existing verified inputs, not reused generated art across phases. No load tests or EC20.

Downloaded 18 actual ZIP archives (9 per phase), checked every archive SHA-256 against Actions metadata and CRC, all 37 producer and 31 engine manifest entries against actual archived bytes per phase (136 file checks total), and all four journal SHA-256 values against actual journal bytes. Both journals per phase report TECHNICAL_PASS, art 6/6 and engine 7/7 tasks PASS. Across phases 45/68 paths identical, 23 differ; all 18 hero Godot PNGs and old_01.glb identical (GLB SHA-256 cd4dc290b29d8da79af131ae0a5227d1c36dbb786c2ddf1e28363a560d3b2329). 22/38 PNGs identical overall; Blender reference frames, lab GLB/frames and some metadata/comparisons differ. This is a fresh technical gate repeat, NOT a global bitwise reproducibility claim or visual acceptance. No APK/device check in this pair; mandatory release gates remain unchanged.

Final disposition: C09a/C09b verified contract and historical Linux/macOS race/negative checks 46434379641; C10 verified immutable vendor archive cache, no proven speedup (46431936073 attempts 1/2); C11 and O1 verified full/compact and clean repeat 46456342246 attempt 2, review 3,629,921 B vs full 343,006,431 B (~98.94% smaller); C12 bounded experiment completed, no proven speedup, keep backend verification; C13 DEFERRED pending complete trusted Gradle/Maven dependency/plugin closure and hashes. C04b closed, C05b deferred. No further experiment in this agreed scope. S01 remains REWORK, S02 blocked; prod/PR14 untouched. Stop this CI optimization cycle; other work requires its own scope. This documentation-only closeout is not a new tested checkout or release authorization.

### Asset Factory inventory (ADR-0044)
Core SDK owns optional author-family name selection and resources.json schema 1: candidate scope, concept/catalog, per-name exact ref, appearance path, recipe key, mesh SHA-256, per-mode prepared SHA-256 and actual file SHA-256 map. Exclude timing/cache state from identity. Reject missing or mismatching resource bytes. Inventory is evidence only, not a package key or release authorization. No new dependency edge.

### AF05 pinned registry restore (ADR-0045)
Core GRAC validates exact plan-to-OCI digest closure; Core SDK `prepared registry-restore CATALOG ABSENT_INPUT_DIR NEW_CAS OUTPUT_DIR PINS_JSON` consumes a trusted map of recipe key to immutable sha256 digest, rejects missing/extra/invalid keys and existing CAS/source, does not compile or publish. Existing provenance and dependency checks remain mandatory. Producer evidence binds catalog and GLB/prepared hashes; consumer checks actual bytes. No new dependency edge.

### City Definition (ADR-0047)
World Definition owns versioned city/profile/street/candidate declarations and offline deterministic resolution. Core SDK exposes the command and passes explicit catalogs. No dependency on render/material/runtime implementation, no new edge. Asset choice identity distinct from immutable geometry definition identity; surface indices are design intent, not physical coefficients or runtime wetness. City package references concept/climate/geography; these references are not yet runtime loaders. See [City Definition](CITY_DEFINITION.md).

### District material adapter (ADR-0048)
Core SDK diagnostic adapter consumes resolved City Definition and explicit pinned family catalog, concept/passport and policy; reuses existing Go GRAC/material producer. Emits content-pinned appearance, maps, prepared JSON, GLB and receipt. Road base ID/revision and indices drive diagnostic dry procedural maps with content hashes; no approved source-map mutation, physical weather or runtime state. No new component edge or public schema migration.

### Test ownership (ADR-0051)
Engine contract tests belong to their owning units and use small synthetic Definitions independent of any city package. Content validation and real visual acceptance consume explicitly selected city resources. Migration from asset-specific pipeline/registry/route/runtime contracts is open; do not create a new dependency on the retiring model.

### Pipeline job contract (ADR-0052)
Core owns explicit job declarations and adapter dispatch, World Definition/GRAC own mesh resolution, existing prepared exporter owns GLB. No new component edge, product registry or fixed asset identity in the new job path. CI validators derive target identity from explicit plans and preserve exact historic task IO checks. Product selection remains separate from generic engine contracts. Generic tests use synthetic inputs; current legacy adapter remains isolated migration work.

### Definition Independence gate (ADR-0053)
The existing import validator additionally reports concrete content paths/IDs and rejects newly detected dependencies. Generic code/test ownership does not confer permission to depend on a product instance. See [DI rules](DEFINITION_INDEPENDENCE.md). SDK and portable Weather have actual isolated test jobs; other service isolation remains pending.
