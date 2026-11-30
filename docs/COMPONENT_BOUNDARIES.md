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

## Дополнение ICD: Material Surface Response v1 (ADR-0009)
- **materials → runtime/quality**: `assets/materials/surface_profiles.json`, schema=1, обязательные `profiles`: `material_id -> {wet_albedo_factor, wet_roughness, wet_normal_factor}`. Все значения конечные числа в [0,1], ID присутствуют в catalog schema 1, других полей нет. `validate_surface_profiles` и `test_surface_profiles.py` отклоняют ошибочные профили.
- **runtime**: `engine/materials/surface_state.gd`, `bind(root:Node3D, bindings:Dictionary)->Dictionary`; ключ — точное уникальное имя MeshInstance3D в subtree, значение — catalog material ID с зарегистрированным wet profile; ровно один surface и StandardMaterial3D. Неверный ID/дубликаты/неподдерживаемая геометрия дают ошибку и пустой результат без частичной мутации.
- `set_wetness(bound:Dictionary, wetness:float)->void`: доля [0,1] без единиц; значения вне диапазона ограничиваются, NaN/Inf отклоняются. Материал каждого экземпляра дублируется, алгоритм каждый раз использует сохранённое сухое состояние; metallic, textures, UV и emission не перезаписываются.
- **S01 facade adapter** `city/hero_materials.gd` только переводит именованные группы `Stone`/`Metal` в ID каталога, окна обслуживает отдельно; render вызывает тот же SurfaceState для capture. Кузов машины или киоск должны иметь собственные явно зарегистрированные материалы. Нет ни SSR, ни погодной симуляции.
- Components versions/blob pins, SDK input registry и Godot fixtures обновлены. Это обратимо и opt-in; catalog, GLB, география, бюджеты и gates не меняются.

## Дополнение ICD: Facade Kit v1 — ADR-0010

**Owner architecture**: `tools/blender/architecture.py` предоставляет геометрический sink, `tools/blender/facade_kit.py` параметрические генераторы, `tools/blender/old_01_geometry.py` рецепт эталонного здания. Python 3, без `bpy` и импортов runtime/render; внешний контракт `compose(arch, list[{type,params}])` и функции `rectangular_row/glazing_faces/cornice_bands/vertical_rib/stepped_parapet/entrance_portal/service_vent`; размеры в метрах, `side` 0..3, `u/z/depth` в локальных координатах фасада, результат `groups` = material-group -> (vertices,faces). `WindowDetail` — геометрические параметры рамы и именованные группы материала.

**Consumer render** использует выбранный recipe для GLB и световых артефактов. **Consumer runtime** только импортирует GLB/материал IDs, не зависит от Python-функций. **Consumer core** считает все файлы kit частью input fingerprint. Рецепт old_01 не является обязательной зависимостью kit и не копируется для каждого здания. Отказ по неизвестным type/params и неверным размерам; проверяемые source, нулевые Blender-зависимости, два альтернативных envelopes; прежние source/GLB/12 frames и signed APK gates сохраняются. v1 не включает внешние пакеты, UV-trims, мультипроектный релиз и новые здания в город.

## Дополнение ICD: Facade Component Assembly / Sockets v1 (ADR-0011)

**Provider architecture → render:** `tools/blender/facade_profiles.json` (`schema:1`, `profiles: {profile_id:{type,version,params}}`, версия >0), `tools/blender/facade_assembly.py` (`assemble(arch,elements,profiles)`). `elements` — ordered list max 1024, each `id/profile/params` with optional `attach {to,socket,offset_u,offset_z}`. Unique ID; referenced component must precede child. No external code execution; only predefined types `facade_kit.MODULES` and valid params.

**Metadata schema 1:** `{schema:1,units:"m",elements:[{id,profile,profile_version,type,params,sockets:{name:{name,kind,side,u,z,depth,position_m,normal}}}]}`. Socket `kind` in {facade,opening,fixture}, `side` integer 0..3, `u/z/depth` finite metres, `position_m` Blender x/y/z metres, `normal` outward unit axis. Snap only onto existing `facade` socket on the same side; offsets finite metres; `mount` is child anchor. Unsupported types, duplicates, incompatible attachments fail before geometry generation. Multi-side, flexible fixtures and arbitrary 3D assembly out of scope.

**Provider render → runtime/quality:** Blender generates `assets/generated/manifest.json.facade_components` and editor-only `SOCKET__...` empties in `old_01.blend`, *after* export of `old_01.glb`. Validate manifest socket structure in `validate_asset.py`; no empties in GLB/mobile, no new draw calls. `sdk/registry.json` pins assembly/profiles as source inputs; `components.lock.json` owns/pins all new and changed files. Lighting, wetness, PBR IDs, S01 geometry budgets and real 12-frame/art/device gates unchanged.

## ADR-0011 compatibility clarification
When `window_row` is repositioned by attachment, its `mount.u` is the arithmetic centre of the row's final opening centres (not a hardcoded 0). This keeps socket metadata aligned with the actual generated geometry. Current assets must carry `facade_components` schema 1; the only supported socketless legacy input is the exact SHA-256-pinned run-65 Lighting Studio reference while that dedicated profile is executing. `validate_asset.py` rejects editor-only `SOCKET__` names in exported mobile GLB. This exception is not a general schema downgrade or release approval.
