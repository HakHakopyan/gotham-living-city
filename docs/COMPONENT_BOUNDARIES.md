# Обязательные границы компонентов Gotham

Статус: нормативный регламент для всей дальнейшей разработки. Модель: **модульный монолит в одном Git-репозитории, готовый к поэтапному выделению репозиториев**. Физическое размещение не определяет архитектуру. `components.lock.json` — машиночитаемый реестр владения и версий; этот документ — обязательный ICD (Interface Control Document) верхнего уровня. `AGENTS.md` требует его соблюдения. Стадии из DEVELOPMENT_STAGES.md и проверки STAGE_VALIDATION.md остаются обязательными.

## 1. Владение и запреты

| ID | Единственная ответственность | Внешний контракт | Что не делать |
|---|---|---|---|
| architecture | Геометрия, фасады, модули, UV и пространственные размеры | Стабильные ID, метры, координаты, recipe/build_geometry, меши по группам материалов | Не скачивать текстуры, не управлять светом, не запускать сборки |
| materials | Каталог, лицензии, исходные карты, рецепты обработки, PBR-адаптер | catalog.json, recipe.json, provenance.json, material-studio.json, карты с SHA-256, material_adapter | Не строить здания, не менять сцену/свет, не управлять городом |
| render | Blender-экспорт, лабораторные сцены, камеры, освещение, рендеры | GLB + manifest, lab_spec, PNG + metadata, отчёт эксперимента освещения | Не утверждать художественное качество, не менять топологию города или исходные материалы |
| quality | Независимые проверки геометрии, ресурсов, визуальных свидетельств, интеграционных тестов | Валидаторы, отчёты, ошибки, метрики, вердикт эксперимента | Не исправлять чужие ресурсы незаметно, не подменять проверку генерацией |
| runtime | Godot-приложение, сцены, визуализация, поведение, Android | Импорт утверждённых ресурсов/manifest, параметры времени/света, Android package/version | Не зависеть от Blender, Python-инструментов, CI или лабораторных ресурсов при работе телефона |
| core | Оркестрация, зависимости, исполнение, журнал, безопасность путей | CLI, профили, DAG, контракты входов/выходов, журнал | Не содержать алгоритмы геометрии, PBR, рендера или художественного анализа |
| central integration | Сборка продукта, версии компонентов, доставка и проверка артефактов | components.lock.json, verify_components, CI, integration-manifest.json | Не содержать реализацию предметной логики компонентов |

Файлы могут пока оставаться на прежних путях. **Владелец каждого исходника ровно один**, определяется lock-файлом, а не названием каталога. Например, build_old_01.py и build_material_lab.py принадлежат render, material_adapter.py — materials, architecture.py — architecture. `tools/integration/`, CI и глобальные регламенты принадлежат центральному интегратору. Не использовать безымянные common/utils как обход границ. Выделять общий контракт только при наличии реальных потребителей; за ним закрепляется один владелец.

## 2. Зависимости и взаимодействие

Разрешённый граф потребления (стрелка означает «потребитель зависит от поставщика»):
- architecture, materials: без зависимостей на другие компоненты Gotham.
- runtime → architecture, materials (контракты данных, а не Python-код).
- render → architecture, materials, runtime (runtime используется для фактического Godot-рендера).
- quality → materials, render, runtime.
- core → все пять компонентов через адаптеры.
- central integration → core и контракты всех компонентов; обратных зависимостей нет.

Граф должен быть ациклическим; добавление нового ребра требует обоснованного ADR, обновления ICD, версий и проверок. Запрещены импорт приватной реализации чужого компонента, неявное чтение/запись чужих файлов, обратные вызовы оркестратора из компонентов и обход валидаторов. Существующие прямые импорты разрешены лишь как временные публичные адаптеры: architecture/recipe и material_adapter для render; validate_lab для quality. Не наращивать привязку к абсолютным путям, структуре соседнего репозитория и глобальному состоянию. Перед выделением компонента заменить оставшиеся жёсткие пути явными аргументами/адаптерами. Для Godot пути res:// остаются внутри смонтированного проекта; это не контракт произвольного внешнего каталога.

## 3. ICD — границы данных и исполнения

| Поставщик → потребитель | Интерфейс | Инварианты и проверка |
|---|---|---|
| architecture → render | build_geometry(W,D,H), именованные группы мешей | Метры; Blender Z-up, при GLB переход к Y-up; канонические габариты old_01 23×25×29; индексы/нормали/UV; test_architecture |
| materials → render/runtime | catalog.json, recipe.json, material_adapter, source maps | Стабильный material ID/revision; sRGB albedo, линейные normal/roughness; физический UV scale; pin SHA-256 и CC0 provenance; validate_catalog/test_studio |
| materials → quality | material-studio.json + provenance.json | Исходные и производные хеши, размеры и лицензия; не считать обработанный цвет утверждённым |
| render → runtime | assets/generated/old_01.glb + manifest.json | SHA GLB, catalog/studio hash, размеры, группы материалов, версия схемы; validate_asset и registry budget |
| render ↔ quality | Blender/Godot PNG и metadata, lab.glb + lab manifest | Один GLB/catalog/spec/camera; реальные кадры, режим рендера, проверяемые размеры, RGB-метрики и хеши; check_frames/validate_lab |
| render → core | Lighting sweep, candidate, actual validation | Сопоставимые входы; результат эксперимента не изменяет runtime автоматически; отдельная визуальная проверка |
| core → central integration | План, art/engine/lighting journals | Объявленные входы/выходы, владелец выходного файла, SHA-256, статус, ошибка; TECHNICAL_PASS не равен художественной приемке |
| central integration → продукт | Версионированный APK + integration-manifest + SHA256SUMS | Совпадающие resolved-components на обоих runner; подпись, manifest, ABI; подтверждённое имя и checksum; повторная проверка и телефон |

Каждый новый или изменённый контракт обязан содержать: поставщика/потребителей, версию схемы, обязательные поля, типы и единицы, входные/выходные пути (передаваемые явно где возможно), допустимые значения, формат ошибки, ограничения ресурсов, способ проверки, совместимость и правила миграции. Не менять значение существующего поля без изменения версии контракта. Не передавать JSON/команды через невалидируемые произвольные строки. Файл результата публикуется только после проверки; промежуточный/старый файл не является успешным результатом. Передача файлов должна фиксировать хеши и источник. Чистая сборка использует точные входные ресурсы; повторное использование утверждённых исходных карт допустимо при проверке хешей, но не подмена свежих результатов.

## 4. Правила каждого изменения

1. Определить компонент-владелец и контракт до редактирования. Изменять минимальный набор файлов; межкомпонентная задача оформляется как несколько явных изменений и центральное обновление зависимостей.
2. Сначала тестировать компонент независимо, затем потребителей и весь центральный CI. Новый файл обязан получить владельца и тест; запрещено переносить ответственность между компонентами только ради прохождения CI.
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

CI уже проверяет уникальных владельцев файлов, версии, циклы, blob pins и полный central manifest; DAG проверяет файловые контракты и владельцев выходов. Полная статическая проверка межкомпонентных импортов, физически изолированные workspaces, собственные пакеты и автономные репозитории пока не реализованы. Этот регламент устанавливает обязательное правило ревью; нарушения не считать разрешёнными только потому, что CI не умеет их обнаружить. По мере развития добавлять автоматические проверки границ. Текущий режим local_snapshot — осознанное решение владельца, а не повод создавать новые монорепозиторные связи.

## Дополнение ICD: Lighting Lab v2

Render owns profile selection, sweep/candidate metadata and measurement algorithm; quality validates pinned Blender references; core passes explicit profile into the existing adapter and tracks all three reference PNGs. Profile is one of neutral/warm/night; colors, energies and emission scale come from lab_spec. Schema 2 metadata includes profile and profile_settings; candidate/actual must match exact profile and source hashes. Reports include fit and holdout errors (RGB levels 0–255), emissive per-material error and per-channel clipping fraction 0–1. Nonzero exit for mismatched evidence; REWORK for quality threshold miss. Previous schema 1 evidence remains historical only. No new dependency on runtime internals, no new component. CI matrix artifacts and journals are profile-suffixed. No automatic transfer to product lighting.

Lighting Studio detailed interface: [LIGHTING_STUDIO_ICD.md](LIGHTING_STUDIO_ICD.md). Render owns the policy and candidate selection. Core declares the policy and reference lock as inputs; no new dependencies or duplicated material logic.

## Дополнение ICD: Toolchain Cache v1 (central integration)

Central integration owns `toolchain.lock.json`, `tools/integration/toolchain.py`, provisioning shell adapters, their tests and CI cache transport; none is owned by the six domain components. Provider is central integration, consumers are CI workflows provisioning the existing Core/render/runtime toolchain. Schema 1 fields: platform, tool ID, exact version, archive basename, positive size in bytes, SHA-256 (64 lowercase hex), HTTPS URLs and digest provenance. Public adapter: `toolchain.py TOOL VERSION CACHE_DIRECTORY` returns the verified archive path on stdout; diagnostics/timings on stderr; nonzero exit on mismatch or unavailable verified download. Cache keys include OS/arch, tool ID, lock hash and schema namespace; no partial matches or reuse of unverified executable trees. On every hit/miss verify archive bytes against the checked-in lock before extraction. No generated project outputs or signing secrets in this cache. Source versions and all component pins remain independently controlled. Change schema explicitly for incompatible formats; revalidate affected workflows after any tool pin change. A clean project acceptance run may restore exact verified vendor inputs, but must regenerate all project artifacts and pass all existing validators; cache benefit needs separate measured cold/warm evidence.

## Дополнение ICD: Android export profiling (C03a)

Central integration owns `tools/integration/gradle_timing_wrapper.sh`, its regression tests and workflow. Instrumentation is installed only into fresh verified Android template directory. Input: original executable wrapper in the same directory and `GOTHAM_GRADLE_TIMINGS` path outside project outputs; delegate all original argv/streams and return code unchanged. Profile TSV schema v1: header elapsed_seconds / exit_code, nonnegative integer seconds, integer exit code per actual invocation; aggregate directory sizes in KiB are diagnostic only. Never log arguments/signing data. Missing original, missing/invalid successful timings or nonzero exit fails export; preserve APK verification independently. No runtime/component dependency changes or Gradle/Maven caching. Affected-task/isolation design: [ADR-0007](adr/0007-bounded-incremental-pipeline.md).

## Дополнение ICD: hero scene radiance

Render manifest for old_01 may include night_window_scale, a finite number in [0,1] (default 1 for earlier assets). It scales catalog emission only for the S01 hero scene, not global material definitions or Material Lab. Quality checks bounds; runtime binds the asset manifest with catalog materials. Render and runtime use the same scene parameter. A focused hero camera uses stable layout center; no new city geometry or dependency edge. The lab remains independently pinned. Any promotion requires actual art/device review.

## Дополнение ICD: Layer Evidence v1
Additive diagnostic contract, no new dependency edges. Render emits actual 12 Godot PNGs and metadata with layer_contract schema 1, A=clay, B=pbr_neutral, C=day_night, D/E=NOT_IMPLEMENTED; source_sha, asset/actual_glb/manifest SHA-256, frame_hashes (exact filenames), views, vertical FOV, renderer/driver, lighting settings, stability. A/B settings identical, no emission; C keeps same GLB/cameras. Quality owns check_layers.py and fixture tests; validates exact source/GLB/manifest bytes, all PNG hashes, stability and image variation, produces layer-metrics.json (TECHNICAL_EVIDENCE_ONLY, hashes) and layer-contact-sheet.png. Core declares ownership via existing hero_godot/hero_compare task IO; central publishes same bundles and adds evidence SHA. Legacy 12-frame review contract unchanged, future D/E actual output requires explicit contract extension. Not an artistic verdict, no runtime dependency on build evidence.

## Дополнение ICD: N03a local entrance practical
Runtime owns engine/lighting/hero_practical.gd: create(parent: Node3D) -> SpotLight3D and set_daylight(light, daylight in [0,1], clamped). The parent uses canonical old_01 local meters. Render consumes the same helper in isolated hero capture, existing runtime dependency unchanged; records actual entry_practical settings within per-mode lighting metadata (additive, schema 1 unchanged). Exactly one non-shadowed bounded spot, off during day/A/B, no global city lighting changes. Quality tests placement, range, day/night fade; actual matched render and device review remain mandatory. Registry tracks helper as source input, no CI/task graph/cache change.

N03b (prepared, Runtime 0.1.4): same N03a contract, emitter and budget; revised aiming angle only, with regression test for streetward ground footprint within range. No schema/API change; existing capture metadata records actual rotation. Real rendered verification required.

## N03b — controlled practical comparison
Render keeps one actual C/night/view1 candidate, then captures practical_before.png at -65 degrees and practical_recheck.png after restoring -110 degrees in same process/view. Metadata practical_ab schema 1 identifies night.png/hash and the two sample hashes, rotations and stability; restoration reduced-RGB MAE <=0.5. Quality independently verifies dimensions/PNG/hash/angles/variation, full-frame restored MAE <=1, records full-frame before/after MAE without artistic threshold, produces practical-ab.png with sheet hash in existing layer-metrics.json (already bound by central manifest). Core declares the two files as existing hero_godot outputs and hero_compare inputs, sheet as hero_compare output. Existing 12 frame contract and CI artifacts remain, D/E NOT_IMPLEMENTED. This is diagnostic C evidence, not visual acceptance. No new dependency edge.


## Координация параллельных потоков S01 (30.11.2026)

Согласовано владельцем: [PR #14, регламент](https://github.com/HakHakopyan/gotham-living-city/pull/14#issuecomment-7269823717). Действует в художественной ветке; не меняет ICD, ownership компонентов, scope или gates.

| Поток | Зона ответственности |
|---|---|
| PR #14 / feature/s01-cinematic-facade | Форма old_01, материалы, локальный мотивированный свет, художественная композиция; неизменные canonical ID/габариты и бюджеты. |
| Отображение элементов | Общие render/runtime механизмы, эффекты и захват кадров: сверять параллельные реализации и использовать существующий контракт. Владелец исходника определяется lock и ICD, не названием потока. |
| PR #13 / feature/component-integration | Core, workspace, зависимости, CI и кеширование; только чтение из художественного потока. |

Перед итерацией сверить HEAD/PR/CI и изменения обеих веток относительно общего предка. При пересечении проверить фактический diff, записать зависимость и продолжать независимую художественную задачу; не дублировать механизм, не перезаписывать чужую работу, не выполнять самовольное merge/rebase. Активный CI не прерывать перемещением HEAD. Сверка 30.11: art e15f6e52, integration 27ea10b4, общий предок c5e5ba49; 14 общих изменённых файлов (не подтверждённые построчные конфликты).

Особое согласование: capture_hero.gd (слои A–E и key-light A/B должны сохраниться), pipeline_adapters.go, pipeline_core_test.go, sdk/registry.json, components.lock.json, workflows и журналы. При интеграции сверять фактические blob SHA и версии зависимостей, не выбирать максимальный номер автоматически. Два разных ADR-0008 в ветках: сохранить оба решения, согласовать уникальные номера и ссылки, не переписывать историю. После объединения обязательны чистая повторная проверка точного SHA и просмотр реальных PNG. Никаких изменений prod, S02/N05 или ослабления gates.

## Reference-to-Realtime — функциональные границы
[ADR-0012](adr/0012-reference-to-realtime.md): architecture поставляет рецепты/геометрию; materials — физические профили и карты; render — Cycles reference, подготовку/экспорт производных ресурсов и capture; runtime — экономичное отображение и постановку через существующие интерфейсы; quality — независимое сравнение и бюджеты; core — оркестрацию. Cinematic Studio логически изолирован, физическое выделение и новые машинные контракты требуют согласования с интеграцией. Не дублировать facade kit, sockets или surface profiles из PR #15–17. Данные и ownership текущих шести компонентов не меняются этим решением.

## R2R03 — reference finish candidates
Render's existing offline reference adapter accepts explicit (mesh batch, family) pairs and applies curated base/aged/soiled tint/roughness multipliers using the existing linked PBR maps after GLB export. Connected source mesh elements receive coherent deterministic choices; long spans retain base. The existing additive reference_render metadata records seed, span limit, candidate profiles, element and face counts. These are experimental render derivatives, not new catalog IDs or runtime surface profiles. No new ownership, dependency, public contract version, geometry, runtime or stage gate. Coordinate any approved transfer with PR #15–17; do not merge or duplicate them from PR #14.

## R2R04 — interior radiance reference
Render's existing offline backing adapter assigns ReferenceBackingUV per vertical pane (local normalized horizontal and Z), then multiplies original emission noise by bounded vertical radiance profile. Only already-emissive backing materials get the extra nodes; day emission remains zero, no new geometry or runtime mechanism. Additive reference_render.backing_light metadata; unchanged contract and dependency graph. Existing recipe blind partitions remain authoritative. No new registered component or stage change.

## Целевые границы World Definition и масштабирования (не активированный ICD)
- World Definition / ADR-0013: авторские данные, наследование, композиция, стабильные IDs, resolved specs; не меши, симуляция или исполнение сборки. Регистрация и машинный ICD — отдельная согласованная интеграция PR #13.
- Architecture: геометрические рецепты, семантика поверхностей, сокеты, правила допустимого упрощения; LOD сохраняют габариты, силуэт и привязку. Materials: общие физические профили, текстуры, атласы; не индивидуальные копии без причины.
- Render: offline построение/экспорт LOD и согласованные манифесты ресурсов. Core: единственный оркестратор, точные входы/выходы и зависимости; раздельные ключи geometry/material/placement, никакого доменного алгоритма внутри Core.
- Quality: независимо проверяет геометрию, соответствие LOD, хеши, бюджеты и реальную визуальную пользу. Runtime: ограниченный активный набор, выбор LOD, совместное использование ресурсов и симуляция отдельно от рендера; никаких offline генераторов в телефоне. Weather: общий контракт возможностей, не цикл на каждый элемент.
- Central integration: версии, ownership и совместимость, упаковка и проверка манифестов. Новые поля/ребра/компоненты требуют ADR и согласованной регистрации, а не этого описания. Численные ориентиры ART_DIRECTION §11 не являются gates. Никакой реализации стриминга или расширения S02 в PR #14.


## R2R11 — diagnostic glazing radiance
Render owns the lab-only 64×64 neutral periodic emission mask generated in the existing capture, applied to existing lit glazing materials only for a matched C/night/view2 sample and restored. Quality owns hash/mask seam/range/stability/restoration checks and comparison sheet. Core declares the 3 diagnostic PNGs and sheet, no domain algorithm. Existing metric tiled UVs, no runtime/catalog/GLB change or new dependency. Diagnostic evidence additive to schema 1; D/E unchanged, no transfer until art review.


## R2R12 — spatial interior reference only
Render consumes explicit source core and pane batches after mobile GLB export. Guard core topology and extents; inset core only in the editable offline scene, construct bounded matte interior bays and ceiling emitters for lit panes; dark backing and exterior glass remain separate. Existing reference_render manifest gets additive interior_bays metadata. No runtime, catalog, geometry recipe, ownership, contract or new dependency change. Quality/Core compatibility pins follow Render; review same cameras and original GLB hashes. Not a complete room system and not an approved transfer.


## R2R13 — reference recessed luminaire
Render extends the existing offline interior bay with an optional matte downstand and soffit; original five surfaces and emission area are retained. The candidate uses the same material and a recessed fixture, not a second lighting system or a new runtime resource. Additive existing reference_render.interior_bays profile. Unchanged dependencies, ownership, schema, canonical geometry and budget; Quality/Core compatibility pins follow Render. Actual reference comparison and clean repeat required.

## R2R14 — reference road macro variation
Render owns a post-export material derivative on the existing offline reference ground, with one shared bounded metric UV warp across the original color/roughness/normal maps and a continuous world-position patch mask for color/roughness. Additive reference_render.road_macro metadata records tile_m, warp_m, scale_per_m, color_min_factor, roughness_min_factor, offline_only and shared_uv. No new image, geometry, weather state, runtime, catalog or contract version; Quality/Core compatibility pins follow Render. Actual matched reference review and clean repeat required; not D/E implementation.


## R2R15 — independent photographic shot
Render owns a bounded pedestrian-camera profile and two actual offline PNGs street_day.png/street_night.png in build/artwork, with additive reference_render.photographic_shot schema 1 (local meters, mm optics, vertical FOV/pitch degrees, exact filename and SHA-256 per state, offline_only=true, matched_control=false). Core declares these files as existing hero_blender outputs and art_package/hero_compare inputs; Quality validates independent camera bounds, PNG/hash/variation and duplicate rejection, writes street-shot-metrics.json in existing hero_compare output. Existing 12-frame metrics, three control cameras, A/B/C, canonical GLB, dependencies and gates unchanged. Manifest hash binds extra frame digests. Not E implementation or runtime transfer; separate visual review and clean repeat required.


## R2R16 — public bay hierarchy recipe
Architecture owns public opening position/dimension profile, major-break pier selection and restrained parapet/ground-floor proportions in the existing old_01 recipe. No new component, shared kit, socket mechanism, dependency edge, material ID, or contract schema. Render updates existing manifest revision and consumes the same geometry output; Quality and Core compatibility versions follow; Runtime compatibility pin only (no runtime source changes). Preserve existing core topology, pane semantics, occupancy ordering, seven material batches, camera baseline, budget and all gates. Parallel recipe overlap with PR #13/#16/#17 is explicit; future integration must reconcile recipe data with their mechanisms rather than duplicate or overwrite them.


## R2R17 — structural pier profile and entrance approach
Architecture extends its existing pier helper with optional stepped profile (meters), adds a bounded two-riser entrance approach and existing cornice proportions. Same build_geometry contract, seven named material groups, dimensions/IDs, no new dependencies or component. Render changes only existing revision; Runtime compatibility pin only; Quality and Core dependencies updated. No new sockets, materials or independent kit. Parallel PR heads #13 803a8aed, #15 4a525179, #16 01fe5b0f, #17 f1059906 read-only; reconcile future shared recipe integration rather than duplicate mechanisms. Actual matched PNGs and clean repeat required, D/E unchanged.


## R2R18 — public bronze spandrel recipe
Architecture owns the central public bay cladding dimensions and attachment clearances, using the existing facade_box and Metal group; no new material ID, component, dependency edge, contract schema, geometry batch, or runtime mechanism. Existing masonry backing, window/pane ordering, canonical dimensions/IDs and seven material batches unchanged. Render updates existing revision only; Runtime compatibility pin only; Quality and Core dependencies updated. Future integration must preserve parallel kit/socket mechanisms rather than duplicate them. Matched actual evidence and clean repeat required; D/E unchanged.


## R2R19 — recessed attic envelope
Architecture owns a recessed upper storey with the existing facade geometry helper, separate upper opaque core and a continuous terrace edge. Same seven group contract, upper opening centers and main envelope/IDs. Render consumes the lower core height from the recipe rather than assuming the former full-height box; this is a source-side dependency already declared, not a runtime/manifest contract change. Runtime compatibility pin only; Quality and Core dependencies updated. Existing material IDs, cameras, lighting, budgets and gates preserved. Actual A/B/C and clean repeat required, D/E unchanged.


### R2R20 / S01 architectural PBR candidate
Materials owns authored periodic running-bond generator and candidate output maps plus locked source verification. Render selects candidate explicitly only for S01 facade export; canonical catalog IDs, UV scale, historical Lab default maps/lighting lock remain unchanged. Candidate identity is additive manifest field and map SHA records in material-studio.json; no new runtime mechanism or implicit lab transfer. Quality validates candidate metadata and exported albedo/normal identities without relaxing old checks. Core declares/packages the six new candidate PNGs, not a workflow/cache change. Future approved catalog revision requires separately refreshed actual lab/lighting evidence. No new public contract or gate change.


### R2R21 / S01 weathered architectural PBR candidate
Materials retains v1 profiles and adds v2 wrapping deterministic material variation in the existing authored surface generator; same map roles, physical UV, source locks, stable material IDs, file paths and reporting schema. Render selects explicit v2 candidate identities; Quality requires those identities and existing evidence checks. Core and Runtime compatibility versions only; no new dependencies, runtime state mechanism, new component, or workflow change. R2R20 actual evidence and v2 matched render/clean repeat remain distinct; no lab-factor transfer or art/device approval.


## R2R31c — virtual storefront diagnostic
Render owns metric 3.8 m ray-box furniture and the optional shop flag in existing lab-only glazing adapter. Depth diagnostic schema 4 adds fixed day/night view2 shared, shop, shared_recheck states (five additional PNGs over schema 3), per-state boolean shop_furnishing, and shop_restoration_drift reduced RGB MAE <=0.5. Quality requires all previous states, exact hashes/PNG/dimensions, visible nonidentical shop and shared restoration full RGB MAE <=1; existing final original baseline restoration remains. Depth-ab sheet and metrics hash are bound through existing layer-metrics.json, Core IO includes extra paths. No new edge, component, runtime transfer, geometry, material IDs, control cameras or weather layer. Actual Mobile and repeat required; no acceptance implied.

R2R32 reference-only diagnostic: Render produces runoff-mask.png and matched Cycles view 2 day/night before/recheck; original view 2 is candidate. Quality verifies mask/frame SHA, restoration RGB equality and nonzero candidate change, writes runoff-ab.png / runoff-metrics.json. Core declares these outputs/inputs. Runtime, GLB and gates unchanged.

## S01 R32-repeat — light contribution isolation
Render's existing capture emits four diagnostic PNGs after canonical A view2: light_probe_key_off, light_probe_shadow_off, light_probe_rim_off, light_probe_restore. Additive metadata light_probe schema 1 ties baseline hash, states (key/rim energy, key shadow flag), exact PNG SHA and reduced RGB stability/restoration <=0.5. Quality independently verifies exact state and PNG/hash/dimensions, full restoration MAE <=1 and records full RGB MAE including legitimate zero response; light-probe.png sheet SHA is bound by existing layer-metrics.json. Core declares four files in hero_godot outputs / hero_compare inputs and sheet output. No change to canonical 12 frames, A/B lighting, D/E status, runtime, GLB, dependencies, gate or registered components. This diagnoses the actual repeat divergence; does not establish cause or approve art/device.
