# Gotham — актуальное состояние
Срез подтверждённых результатов: 01.12.2026. Ветка feature/component-integration, [PR #13](https://github.com/HakHakopyan/gotham-living-city/pull/13). Это навигационный срез, а не новый gate. Точные исходники и версии — components.lock.json и submodules.lock.json; последние run/attempt проверять в Actions.

## Продукт
S01 — REWORK; активный художественный объект — переиспользуемый Stylized Noir style kit в World Lab, а не старая модель old_01. Отвергнутая модель и её участок исключены из основного предпросмотра; исходный старый producer/registry и baseline остаются временным долгом миграции, а не художественным объектом. S02 и дальнейшее расширение заблокированы до художественной/физической приемки. Технический Android APK ранее получен; WallpaperService, Glyph Matrix и батарея не подтверждены. Не запрашивать рутинный APK и не обещать приемку.

## Что уже подтверждено
| Контур | Доказательство | Граница результата |
|---|---|---|
| EC09-R | [46478503474](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46478503474) / [артефакт 15406739214](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46478503474/artifacts/15406739214) | 20 128 исходных полигонов; ноль missing/extra; 7 групп GLB совпадают по сравниваемым атрибутам, материалам и текстурам; 6 кадров не побитово одинаковы |
| EC11 | [46482065278](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46482065278) | Go — единственный активный генератор old_01; удалён Python-рецепт, экспорт/эталоны ещё производит Blender |
| EC10 | [46477413152](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46477413152) | 84 уникальных рецепта; проверено восстановление индексированного пакета GHCR, без новых компиляций |
| EC12–EC16 | [46484324131](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46484324131), точный checkout f1411ea90cf1b69e320ef58620ead104b08f1dc0 | Свежее производство, публикация, независимое восстановление подготовленного S01-пакета, отсутствие установки/вызова Blender, fresh Godot handoff/import/tests/кадры — PASS |
| CP01–CP02 | [SDK и профили на текущем срезе](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46486333220) | Go router, контракты, Go-only asset proof проверены SDK; широкое автоматическое исключение графических инструментов ещё не принято |

EC16: GHCR digest `sha256:b1d897cde0266d57a1b8fc62b16d58d69dc42443cb3970abaff7c28a06f3597d`. Artwork 167 → 33 s; engine 188 → 199 s; сумма двух jobs 355 → 232 s, без очереди/публикации, одна пара, не медиана. APK не экспортировался. Художественная оценка новых PNG не выполнялась в рамках этого документационного аудита.

## Что работает, но не стало универсальным
- Prepared GLB Go exporter — статические треугольники с явными normal/UV/PBR; для S01 штатная сырая геометрия пока проходит Blender producer. Риги, анимация и универсальное преобразование raw → prepared не заявлены.
- Prepared package — одна OCI ссылка на три фасета материалов/моделей/эталонов; не произвольное независимое разрешение каждого элемента по сети.
- Consumer — явный Engine Integration / compiled_assets; при отсутствии совместимого пакета блокируется. Обычный смешанный PR пока FULL. Автоматический Asset Build — только узкие cache-only изменения с проверкой lock и идентичности выходов. Изменение Go компилятора не означает автоматически право пропустить Godot.
- FULL / APK Release остаются свежими; выпуск требует повторной чистой проверки, искусства и устройства. Никаких изменений prod.

## Текущая задача (единственный активный указатель)
<!-- active-direction:start -->
art_direction: stylized_noir
camera_contract: view_independent
legacy_asset: retired
active_task: AD01
<!-- active-direction:end -->

[Product Direction / ADR-0049](PRODUCT_DIRECTION.md) задаёт приоритет. AD01: явный художественный профиль и проверка уже подготовленных районных окон, входов, дорожных карт на соответствие Concept Lock. AD02: реальные сравнительные кадры и непрерывный обзор в существующем World Lab с пространственным светом/погодой. AD03: исправление наблюдаемых дефектов и приемка. Не начинать новые районы, не возвращаться к тюнингу old_01 и закрытым CP/EC/C/O1 экспериментам. Старые технические команды и CI сохраняются. Следующий указатель менять только с записью доказательств или явным решением владельца.

## Источники
[Обязательные правила](../AGENTS.md) · [Архитектура](ARCHITECTURE.md) · [Команды](COMMANDS.md) · [GRAC ICD](RECURSIVE_ASSET_COMPILER.md) · [CI](COMPONENT_CI.md) · [ADR](adr/README.md) · [Доказательства](STAGE_VALIDATION.md) · [Замеры](CI_OPTIMIZATION.md).

### CP03/CP04 and EC17–EC19 implementation (verification pending)
DOC-05a SDK 46500309673 PASS. New ordinary integration PR path chooses verified prepared S01 package; explicit fresh producer and full acceptance unchanged. Added negative-only route prefilter, committed functional route fixture, recursive prepared static assembly and per-node immutable registry transport. Existing S01 still uses the whole prepared package and explicit raw Blender producer; per-node prepared pipeline is a separate small functional fixture pending GHCR proof. No EC20/load test; no S02/art acceptance.

### C09–C13 / O1 — closed 01.12.2026
Verified fresh FULL + independent repeat at 8ca866b2429e4a1d30a7bc0a5b5cd7957157f7c6, run 46530727951. All 5 current workflows PASS; 18 actual archives verified, 136 file checks, both art 6/6 and engine 7/7 PASS. C13 deferred, no proven cache/Vulkan acceleration, review size -98.94%. See CI_OPTIMIZATION for precise evidence and limitations. CI optimization scope complete; no S01 acceptance, no S02, no APK/device gate change. Separate CP/EC or artistic tracks not included in this closure.

### AF05 verified / District Definition introduced
01.12.2026: all five workflows PASS on f78c1fd; [Component packages 46629947606](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46629947606) producer/consumer restored four actual prepared variants, eight nodes and eight output file SHA checks, zero compilations. Prepared transport only; raw/bake remote CAS and art approval not proven. District Definition ADR-0047 introduces city-agnostic offline candidate policies and six Gotham profiles, CI pending. No new geography or runtime city loading. S01 REWORK.

### District material adapter implementation
ADR-0048 extends offline City Definition to six local prepared window/entry variants using shared geometry and native bake CAS; SDK comparison pending. Road policies produce three dry procedural candidate map sets, not production road rendering. Lighting, Weather, district GHCR transport and visual review remain pending; S01 REWORK.

### ADR-0047/0048 technical evidence update
All five workflows PASS at d7e99e5 and b2984a5; [district SDK 46634491756](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46634491756) completed successfully. These are offline diagnostic candidates, not approved artistic materials or a runtime city. Previous alternate family commit 489c908 is not integrated; reconcile it against active AD01 before publication. No actual district Godot frames reviewed here.

### AD01 baseline review and illustrated profile implementation
All four triggered checks on 6c5f296 PASS. Actual district/material and library/Godot archives on b2984a5 downloaded and hashes verified; observed regular road stone-grid/square patch artifacts and flat context facade, REWORK. ADR-0050 adds explicit concept-bound art profile and actual offline material/road production A/B, not a new renderer. New checks and visual inspection pending; keep AD01 pointer, no old_01 tuning. See [Art Bible](STYLIZED_NOIR_ART_BIBLE.md) and [ADR-0050](adr/0050-illustrated-material-policy.md).

### AD01-R1 — legacy removal requested
Owner explicitly requested retiring the rejected building and its active dependencies. ADR-0051 overrides indefinite retention as active fixture; structured direction remains regression_only temporarily, not an instruction to keep it forever. First step separates synthetic engine tests and actual reusable-content diagnostics; remaining legacy producer/registry/route/runtime/compatibility coupling must be migrated before deletion. No old art work. Current AD01 evidence and art profile preserved. New CI pending; full removal not yet accomplished.

### AD01-R2 — content-independent job/validation contract
Previous a2a1a89 five workflows PASS. ADR-0052 introduces independent Pipeline Core job manifests, explicit GRAC/Prepared operations, synthetic city/material/author tests, generic palette roles, selected CI proof and target-independent validators. New CI pending. Legacy production Blender/Android and Godot placement/capture contracts still require migration before full removal of the rejected object. No new building or art work. AD01 remains active; legacy cleanup is owner-authorized prerequisite, not a new city expansion.

### AD01-R3 — Definition Independence gate
All five triggered workflows on 1e20de8 PASS, SDK independent job step confirmed in [run 46643257907](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46643257907). ADR-0053 adds binding DI-01–10, static no-new-debt checks against original and previous commits, SDK content-free all-package tests/build and two interchangeable synthetic jobs, portable Weather tests without lab/city, neutral synthetic IDs. New CI pending. Remaining legacy producer/scene/content deletion and independent Material/Lighting/runtime coverage remain open. No stage or art acceptance.

### AD01-R4 — portable studios and active retirement
Prior 7de492f: all six workflows PASS including SDK content-free and Weather; downloaded import-boundary report showed 160 remaining literal occurrences, 9 removed, zero new. ADR-0054: explicit material binding/source recipe, injected lighting sample roles and portable six-task lighting job; no product JSON for Python math tests. Runtime prepared scene/roles injected, rejected placement removed from active preview, World Lab legacy asset opt-in. Deleted rejected stylized building candidates (85 of 104 nodes pruned, 19 reusable nodes retained; second catalog and dedicated capture deleted). District diagnostics now use independent review entity identities. New CI pending. Original legacy production geometry/generator/registry/package/Android gate and explicitly historical capture remain open; complete physical removal NOT achieved. S01 REWORK.


### ADR-0055 — Native prepared runtime handoff

The active integration path uses current native prepared candidates and independent Godot byte/import validation. The retired placement is removed from active layout/catalog/lab; the empty site is intentional. Old CLI executions and producer/release jobs are blocked. Legacy static plans and pinned sources remain migration debt, not current content. APK release remains blocked. New CI verification pending.

### AD01-R5 — direct retirement
01.12.2026 / PR #13 / base c13fec955c1be91d4f071c57c2962bc3b02182c6. Removed original rejected model Definition, registry, Blender producer, fixed captures, obsolete artwork/compiled transports and exclusive tests; removed legacy workflow jobs and task compatibility plans. Current native prepared producer, independent Godot handoff, GRAC/CAS, material laboratory and portable lighting/weather remain. Unsupported pre-release task modes intentionally retired per owner instruction; public Go/schema checks retained. No replacement building, release approval or APK. New CI pending.

### AD01 — recover reusable architectural Definitions
01.12.2026 / PR #13 / base 3f182a5c4a0051697b5b2ea5b10bf071fdc4db05. Recovered 94 versioned nodes from 7de492f (original and revised stylized catalogs), 113 total; 27 reusable module roots, 15 floor, 7 facade, 1 roof, 2 window, 2 storefront. Excluded both rejected building assemblies and their exclusive core meshes. Restored two building presets as style defaults without the old locked dimensions. No new building or production placement. Existing GRAC/CAS/compiler code unchanged; explicit content CI verifies all roots cold/warm/local pack restoration with actual hashes. GHCR transport already exists but this check is local, not new remote publication. New CI pending.

### AD01 — first complete diagnostic street
All five triggered CI workflows on fb5d218 PASS, including recovered architectural catalog cold/warm/local-pack validation (SDK 46678492177). Owner approved revised S1–S3 reference images; exact SHA-256 and roles are recorded in the existing Concept Lock. Next coherent implementation increment is the first whole diagnostic street (not a new production stage): fixed layout, three reusable building typologies, shared definitions and prepared resources, actual Godot neutral and wet-night/dusk overview, street and reverse views, compare with S1–S3. No new framework, no rejected asset, no unrelated work. Reference approval only; street implementation and actual art/device evidence remain pending.

### AD01 — first fixed street implementation
01.12.2026 / PR #13 / base 6da025e. One diagnostic street, 150 m, 12 placements and three new reusable building roots referencing the recovered architectural kit. Native GRAC assembly and existing compiled GLB exporter; shared diagnostic style shader, nine actual Godot Mobile captures requested with fixed geometry signature. Street layout only; no production geography, APK or stage acceptance. First CI and visual comparison to S1–S3 PENDING. Existing style is a first pass; texture/material and reflection fidelity remain to be inspected.

### AD01 — street service depth / layout v2
01.12.2026 / PR #13 / base 903e186. Prior nine Godot captures showed monotonous frontage and absent service depth; owner requested alleys, yards and fire escapes. Replace the first diagnostic layout with ten buildings including two compact 15.6 m prototypes (existing floor openings recomposed, not scaled); 4–12.2 m nominal facade gaps, two open alleys and gated service pocket; 12 fire-escape placements, 10 drainpipes, two canopies, five rear yard arrangements. All service meshes are reusable native GRAC assemblies. Fifteen Godot captures including alley and rear-yard views. Static slot/reference checks performed before publication, CI and visual acceptance PENDING. No production expansion or release; S01 unchanged. Nominal envelope clearance is not navigation certification; fire escapes are decorative assets, not building-code designs.

### AD01 — local composition preview gate (01.12.2026)
Owner identified skipped Preview First and CI-as-authoring-loop. Local preflight reuses Go author and Inspector on the actual placed Definition, preserves binary/CAS, hashes exact inputs and evidence, requires explicit READY observations; four existing CI routes check it before expensive tooling. Exact 59f8882 art/SDK baseline alone is grandfathered UNREVIEWED for bootstrap; no stage or art acceptance. Two orchestration tests pass locally; actual complete-world Go run and CI verification pending. SDK artifact exports exact source snapshot for offline local iteration. Branch-protection configuration requires repository admin access; tracked local pre-push hook is opt-in.

## 02.12.2026 — Unified private Android delivery and street source reconciliation
Owner approves private exchange, data-only content updates without repeated APK installs, whole-street visual focus and outcome-oriented coordination. Independent Android development branches remain active; no parent repo. Exact baseline of this increment: Gotham 6fcd5c62d26fdfe310be1d51a59f804697eb13d5; Storage Manager v0.4.0 [3912a786](https://github.com/HakHakopyan/android-storage-manager/commit/3912a786e5040b5097e617ef4732a5a1d68dc102e2c0990cd16402983d0ebc78) CI [46900797655](https://github.com/HakHakopyan/android-storage-manager/actions/runs/46900797655) PASS; Render Agent v0.5.0 [6b77227d](https://github.com/HakHakopyan/android-render-agent/commit/6b77227d61bd398b57a2d85c8d873d3a0c88d676174fb0ceda00c08942adfcac) relay [46901247671](https://github.com/HakHakopyan/android-render-agent/actions/runs/46901247671) and bridge [46901247702](https://github.com/HakHakopyan/android-render-agent/actions/runs/46901247702) PASS, paired APK CI pending at record time [46901247879](https://github.com/HakHakopyan/android-render-agent/actions/runs/46901247879). Recheck current HEAD/CI before work. Storage private CAS quota and conservative cleanup; Relay atomic rolling catalog, Agent private report outbox and idle-poll preview preservation. No shared-folder writes. Remote endpoint, durable shared owner signer, device roundtrip of new versions, reference-aware GC and per-object delta remain unverified/open.

**Content source gap:** the actual v3.5 phone-tested data package `gotham-street-v35-data.zip` was produced locally, with source candidate archive `gotham-cinematic-v35-candidate.zip`, not published into integration. The archived bytes have not been recovered/verified in this increment. Integration's exact available [first-street review artifact](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46714491932/artifacts/15523922608) is the older v2 diagnostic street (150 m, 10 buildings, 55 entities, 12 GLBs). Downloaded actual archive SHA-256 128d3a088044ab8e387e0a7ecea6438b78fdde826da43b2e175fc5eaefb89775; CRC clean, 15/15 PNG and 12/12 GLB hashes verified, contact sheet actually reviewed. Repetitive bright facade grids, empty road, sparse context, dark blue/over-fogged night; REWORK, not the current phone scene. Do not claim newer source exists in Git or regress to v2. Next bounded deliverable: recover exact v3.5 source and resource receipts, reconcile against current integration, run local preflight/real captures, publish reproducible compatible package (no APK rebuild for content-only), then review actual whole-street evidence. Do not bypass visual/device gates.

Existing Go Relay delivery (owner-controlled host, private catalog and result directory; no new service): build the pinned Render Agent relay with `cd relay && go build -o relay .`; after verification of a compatible prepared data-only ZIP, locally run `relay -catalog PRIVATE_CATALOG -publish VERIFIED_CITY.zip`. Run existing TLS server with `relay -catalog PRIVATE_CATALOG -out PRIVATE_RESULTS -listen ADDRESS -cert CERT -key KEY` and owner-managed bearer secret `GOTHAM_RELAY_TOKEN` (never commit or include in logs). Agent uses HTTPS foreground opt-in session with same-certificate Storage API v1; no endpoint deployed by this record. Existing publication validates manifest and content SHA; do not claim phone delivery until actual receipt/frames received. This path does not authorize an APK/release, auto-delete referenced data or add a new build pipeline. If endpoint unavailable, explicit SAF import/export is the existing manual fallback.
