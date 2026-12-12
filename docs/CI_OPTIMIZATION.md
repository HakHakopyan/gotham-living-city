# Gotham — журнал оптимизации CI

Дата первого замера: 2026-11-29. Ветка: `feature/component-integration`, PR #13. Владелец журнала и provisioning: central integration. Текущий допустимый этап S01, художественный статус REWORK. Этот журнал не заменяет STAGE_VALIDATION.md и BUILD_TROUBLESHOOTING.md.

## C00 — измеренный baseline, до оптимизации

- HEAD `178ba3095778302cf5cae4f3936050f5f0247e4e`, фактический PR checkout `51a34163d5232ec59b12855e4c30c0a5603b2072`. [Full integration #73, attempt 1](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46297589662); [Lighting #8](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46297589721); SDK #12 и Godot #122 success.
- Замеры: started_at/completed_at из GitHub Actions Jobs API, логи jobs 141454968645/141456067185 и реальные journals из APK archive 15325460004. Время в секундах, без ожидания runner/между jobs. Сумма последовательных job durations — 453 с (7 мин 33 с), не полное wall-clock PR. Одна попытка, не медиана.
- Артефакты и контрольные суммы проверены отдельно; подробности в STAGE_VALIDATION.md. Кэш результатов рендера в baseline не используется. Девять исходных CC0-карт восстанавливаются по точным хешам; производные материалы, GLB и кадры строятся заново.

| Job / шаг | Фактическое время, с | Наблюдение |
|---|---:|---|
| artwork, весь job | 228 | Предшествует apk |
| Установка Blender 4.2.9 + проверка официального checksum | 77 | 33,8% artwork |
| Pipeline Core artwork | 126 | 55,3% artwork |
| └ hero_blender | 91,45 | Реальные ракурсы здания |
| └ lab_blender | 30,20 | Реальные кадры лаборатории |
| └ materials | 0,72 | Проверенный seed уже эффективен |
| apk, весь job | 225 | После artwork |
| Установка Godot + экспортных шаблонов | 30 | Шаблоны ~1292 MiB |
| Android setup + sdkmanager | 14 | 13 + 1 |
| Установка и проверка Vulkan | 17 | Сохранить проверку фактического backend |
| Pipeline Core engine | 52 | Импорт и фактические кадры |
| └ engine_import | 7,14 | После исправления .gdignore |
| └ engine_tests | 4,67 | Регрессионные проверки |
| └ hero_godot | 27,30 | Реальные кадры |
| └ lab_godot | 10,12 | Реальные кадры лаборатории |
| Экспорт, подпись, проверки APK | 64 | Не сокращать проверки |
| Lighting Studio warm / neutral / night | 86 / 83 / 92 | Три jobs выполняются параллельно |
| └ Core lighting warm / neutral / night | 32 / 36 / 45 | 24 sweep frames + независимый actual на профиль |
| └ Vulkan setup warm / neutral / night | 27 / 17 / 14 | Возможная дальнейшая оптимизация provisioning |

Blender setup по timestamp лога: около 30 с apt update/install; около 32 с получение архива (338 MiB), затем примерно 14 с распаковка/прочее. Основной URL дал HTTP 403, Clarkson mirror успешно отдал архив, проверка SHA-256 прошла. В арт-рендеринге hero_blender и lab_blender суммарно занимают 121,65 с; нельзя считать возможным их ускорение простым одновременным запуском на одном CPU без замеров.

В критическом пути уже около 138 с занимают Blender setup, Android setup, Godot/templates и Vulkan (77 + 14 + 30 + 17), то есть ~30,5%. Загрузка/распаковка готовых инструментов — лучший первый объект оптимизации, поскольку она не меняет ни графику, ни контракт продукта.

## C01 — параллельный provisioning Blender (первый ограниченный эксперимент)

Статус: IMPLEMENTED, локальные тесты PASS; замер реального CI и повторная чистая валидация ожидаются.

- Вынести прежний install step в `tools/integration/provision_blender.sh`. Установка тех же OS-пакетов и скачивание + checksum + распаковка того же Blender выполняются в двух независимых subprocess. Оба кода возврата обязательно проверяются; PATH публикуется только после успеха обоих.
- Не менять версии, URL fallback, таймауты curl, checksum, зависимые CI jobs, Pipeline Core, рендер, материалы, подпись и манифест. Без нового кэша, без сокращения числа кадров, без изменений runtime.
- В stdout отдельные времена libraries / verified archive / total, статусы обоих subprocess. Проверка: `bash -n tools/integration/provision_blender.sh`; `python3 -m unittest discover -s tools/integration -p 'test_provision_blender.py'`. Локально реально выполнены 4 теста: одновременный запуск с fallback, отказ apt, неверный hash, невалидный tar с верным hash. Все PASS; используются заглушки сети и sudo, настоящие tar и SHA-256. Это не замер производительности CI.
- Теоретическая экономия не более ~30 с (перекрываемая часть setup), приблизительно 6,6% baseline; возможны сетевое contention, вариативность runner и стоимость новых тестов. Это гипотеза, не подтвержденный результат. Не заявлять ускорение до замера.
- Central integration владеет новым shell adapter, тестом, workflow и журналом. Никаких изменений файлов шести компонентных владельцев, их версий, контрактов или blob pins; `components.lock.json` остается неизменным. Не создавать новых репозиториев и не менять prod.

## Очередь дальнейших оптимизаций (порядок по пользе и риску)

| ID | Приоритет | Изменение | Владелец / критерий |
|---|---|---|---|
| C02 | высокий | Toolchain archive cache | Central integration. Точные версии + платформы + заранее проверенные digest; только архивы Blender/Godot/templates, не готовые project outputs. Проверять хеш перед распаковкой при любом cache hit/miss; при несовпадении fail либо безопасный verified refetch. Измерить restore/save vs download. |
| C03 | высокий | Профиль сборки Android и Gradle | Central integration. Разделить время Gradle, Godot export, signing, manifest, ABI; проверить возможность reuse только зависимостей с lock/checksum, не APK, не signing key, не .godot/import output. |
| C04 | высокий | Раздельные workspaces и DAG | Core, по существующему ICD. Сначала изоляция lab/hero, явные входы/выходы, проверка конфликтов и ownership. Проверить CPU/RAM и реальный net gain, потом разрешить bounded parallelism. |
| C05 | высокий | Affected-task diagnostics | Core и central integration. Рассчитывать closure по компонентам, входам и задачам; fast/lighting для диагностик, full clean для приемки. Не подменять полную сборку частичной. |
| C06 | средний | Проверенный shared artifact cache | Core + владельцы артефактов. Immutable manifest, точные хеши всех входов, toolchain/driver/environment, версии схем и исходники. При отсутствии полного ключа — пересобрать. Только после проверки isolation, poisoning, invalidation, rollback. |
| C07 | средний | Профилирование и агрегация timings | Central integration. Вытягивать jobs/steps и Core journal, формировать историю median/p95, wall-clock, cache-hit/miss, runner-minutes, объем артефактов и время очереди. Без нового сервиса или БД. |
| C08 | средний | Долговечное хранилище | Central integration + владельцы. Проверенные CC0 seed и approved reference bundles с immutable checksums; не полагаться на 14-дневное хранение Actions artifacts. |

Отдельно: не сокращать 24 реальных кадра Lighting Studio и independent actual, не менять render samples/resolution или освещение ради CI speed. Оптимизация графических алгоритмов — только отдельный S01 A/B эксперимент с visual gate.

## Протокол проверки каждой оптимизации

1. Один ограниченный change на HEAD, предварительно убедиться, что текущий CI завершен. Зафиксировать точный scope, owner, исходный и проверяемый SHA; при изменении компонентного файла bump версии, точные blob pins, зависимые версии и ICD.
2. Выполнить локальные unit/negative tests, затем полный CI и все затронутые профили. Новую сборку подтвердить фактическим скачиванием APK, SHA256SUMS, integration manifest, journals, checkout SHA, signature/ABI/manifest, всеми evidence hashes и реальными PNG. При failure прочитать конкретный job log, вести BUILD_TROUBLESHOOTING.md.
3. Повторить на чистом checkout того же исходного кода, без reuse generated outputs. Для сравнения времени желательно >=3 сопоставимых прогона до/после; если меньше, записать наблюдение как предварительное, без вывода о median/p95. Для C02/C06 отдельно измерять cold и warm; не смешивать их.
4. Сравнить timing каждого затронутого шага, полный critical path, очередь и runner-minutes. Зафиксировать net gain с учетом тестов и cache overhead; не принимать оптимизацию, если эффект отсутствует или качество/надежность ухудшились. При ухудшении — revert, не ослаблять проверку.
5. Сравнить geometry/GLB hashes, resolved components, контрольные кадры, PNG evidence, профили и метрики. Побайтовый APK не обязан совпадать из-за временной подписи; фактический SHA и содержимое каждого архивного результата проверяются отдельно. Межсборочная нестабильность neutral lighting уже наблюдалась; не выдавать изменение окружения за улучшение.
6. Результат и решение записать сюда и в STAGE_VALIDATION.md. Обязательные художественная/физическая приемка S01, запрет S02 и запрет установки при REWORK неизменны.

## Шаблон следующей записи

- ID, дата, HEAD / checkout SHA, CI run + attempt, владелец, гипотеза.
- Baseline и после: wall-clock, очередь, job durations, task durations, runner-minutes, hit/miss; условия и число попыток.
- Первичная и повторная чистая проверка: ссылки, артефакты, SHA-256 и сравнение evidence.
- Фактическое ускорение / ограничения / регрессии, решение KEEP / REVERT / PENDING.

## C01 follow-up — run #74, provisional timing and portability defect

- [Full integration #74](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46299578863), HEAD `ad484172dfce296628a9a67ab238fffe8442e8f5`, checkout `25a9b8d345d7f6831837bb2cfdf6050f75f2950f`. Artwork completed in 220 s (baseline #73: 228 s); Blender provisioning 15 s vs 77 s, OS libraries 10 s and verified archive/extraction 15 s in parallel, both exits zero. First mirror worked on #74 (it returned HTTP 403 on #73); Core artwork grew from 126 to 176 s. The observed provisioning improvement of 62 s is not attributable exclusively to parallelism; net artwork gain was only 8 s. Single-run observation, not repeat or causal evidence. APK still running when this entry was prepared.
- SDK #13 macOS failed due to incompatible BSD sha256sum --strict; Ubuntu matrix job cancelled. See BUILD_TROUBLESHOOTING.md. Do not waive verification. C02 uses Python hashlib, eliminating this portability defect.

## C02 — immutable toolchain archive cache, initial implementation

Status: implementation prepared; 13 offline regression tests PASS on Linux, first CI and clean repeat/cold-vs-warm measurements pending. Owner: central integration. No change to six component source groups, component versions, dependencies, pins or runtime.

- `toolchain.lock.json` schema 1 pins platform linux-x86_64, exact versions, archive filenames, published sizes, SHA-256, source URLs and digest provenance. Blender 4.2.9 SHA from the published checksum at the existing dotsrc distribution mirror; Godot 4.5.1-stable and templates SHA/size from the official godotengine/godot-builds release assets API. No placeholder hashes. Version mismatch fails.
- `tools/integration/toolchain.py TOOL VERSION CACHE_DIRECTORY` is the shared fetch/verify interface: returns only the verified archive path on stdout, logs identity/cache hit/miss/fetch+verify seconds to stderr, exits nonzero on any invalid pin, corrupt restored cache or exhausted verified URLs. SHA and size are checked on both cold and warm runs; no symlinks accepted for archive/cache directory, temporary downloads are atomically promoted only after verification. Mirror fallback retains Blender sources. Unlike fetching a new checksum for each build, the checked-in digest is authoritative. Corrupt immutable cache: fail closed; investigate, evict exact key or increment cache format revision with documentation; never accept arbitrary bytes or silently trust cache-hit.
- `actions/cache@v4` caches only vendor archives in runner.temp/gotham-toolchain/{blender,godot,godot-templates}. Separate keys include cache format v1, runner OS/architecture, tool ID and hashFiles(toolchain.lock.json). No broad restore-keys; all lock changes invalidate these keys. Godot editor cache shared across Android, Godot checks and Lighting matrix where GitHub cache scope permits; parallel cold misses may race to populate same key. SDK checks test the adapter but do not need Godot/Blender archives. PR-scoped cache may not be reusable across unrelated refs.
- Locked compressed archive sizes: Blender 355259956 B, Godot 69572744 B, export templates 1355592535 B; total 1780425235 B (~1.66 GiB) before cache transport overhead. Do not cache extracted tool directories in this iteration: verifying only one executable would leave unverified libraries/resources. Fresh extraction, apt/Vulkan packages and backend verification remain mandatory. No source/derived project outputs, .godot, Gradle outputs, signing keys, APK, PNG or journals in cache. Central APK artifact includes toolchain lock for traceability.
- Local tests on exact prepared blob bytes: bash -n both provision scripts; 6 Blender tests and 7 toolchain/Godot tests PASS (13 total). Includes simultaneous apt+archive startup, mirror fallback, failed apt, corrupt hash, invalid tar, warm hit without curl, corrupt same-size cache, symlink, invalid name/version, failed sources with no promoted file, and fixture editor/templates extraction. No real network, real vendor archive or macOS execution in these tests. Full Linux/macOS SDK and actual Godot/Blender jobs required.
- Measure each cache restore/save plus verification, extraction and whole-job time. #73 Godot templates setup 30 s; #74 step 17 s, so cache transport could be slower than direct release download. Keep only entries with measured net benefit or meaningful resilience; evaluate cold/warm separately. Do not treat successful fixture tests as evidence of cache hit on GitHub Actions. No new tool versions, no changes to artwork/engine/Android gates. C03 Gradle dependency cache and C04 isolation remain separate.

### Completed #74 observation (supersedes earlier pending entry)

Full integration success; APK archive and 13 manifest evidence hashes physically checked, actual visual and lighting artifacts inspected (see STAGE_VALIDATION.md). SDK #13 macOS failure remains to be fixed in C02. Job durations: artwork 220 s + apk 176 s = 396 s (6:36), observed -57 s vs #73 (453 s, 7:33), without queue. Godot/templates 17 s; engine Core 50 s; APK export and validation 56 s. Differences include network/runner variations and increased art Core time; no causal claim or clean-repeat performance verdict. C02 must be measured against both runs and separately against cold/warm runs on its own exact SHA.

## C02 — measured warm repeat #75 (29.11.2026)

[Run #75](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46300673884), same HEAD `da9879ececaeb09b86a8f6fa3aaf4d55cb699479` / checkout `be53a72370a0154ee57edcd08a17853806f7f134`. Both attempts successful; SDK Linux/macOS, Godot, Lighting #10 successful. Actual repeat APK, all 13 evidence hashes and real contact sheets verified, see STAGE_VALIDATION.md. No acceptance gate relaxed.

| Metric (seconds, without queue) | attempt 1 | attempt 2 |
|---|---:|---:|
| Blender cache restore + provisioning + save | 32 | 23 |
| Godot/templates restore + provisioning + saves | 38 | 24 |
| Combined toolchain overhead | 70 | 47 |
| Core artwork | 132 | 220 |
| Core engine | 63 | 81 |
| Export + validation | 69 | 80 |
| Artwork job | 196 | 274 |
| APK job | 243 | 250 |
| Sequential job sum | 439 | 524 |

Repeat logs verify all three actual cache hits and pinned SHA-256; fetch+verify Blender 0.284 s, Godot 0.054 s, templates 0.957 s (extraction and restore separate). First attempt already included a Godot hit, so it is not a fully cold baseline. Observed toolchain gain 23 s, but whole pipeline slower by 85 s, mainly render/runner variability; not causal or median evidence. Decision: retain verified archive mechanism provisionally for resilience; need repeated controlled timing before declaring end-to-end speedup or removing a cache. C03 profiling prepared at 24c26389d4ace59b1d35609f1b9221743a681800; not applied, rebase on actual HEAD before use.

## C03a — Android export / Gradle profiling (rebased)

Owner: central integration. Scope: instrumentation only. Baseline HEAD `3a3a2b484362c509510f3894e460f0d57961abde`, PR #13. Rebase of prepared 24c26389; exact wrapper and test blobs retained.

- #74 APK export + validation 56 s; export progress ~51.88 s, external apksigner ~1 s after export. Preset uses Gradle. [Godot 4.5.1 wrapper config](https://github.com/godotengine/godot/blob/4.5.1-stable/platform/android/java/gradle/wrapper/gradle-wrapper.properties) specifies Gradle 8.11.1; actual extracted wrapper version still needs confirmation before any Gradle pin/cache.
- Fresh verified template's gradlew retained in same directory as gradlew.gotham-original; CI-only wrapper delegates exact argv, streams and exit code; records seconds and status only, never signing arguments. Missing original, invalid report or any failed invocation fails export. No project outputs or dependencies cached by this change.
- Separate export and verification steps; preserve every existing error, signature, manifest, ABI, ZIP, checksum, naming and integration-manifest check. Publish gotham-android-profile TSV (duration/status, aggregate wrapper/dists and modules-2 size) even on failure when available.
- Local Linux self-review: exact blobs 3982faee26acc09aae65a9a56c7c7303e0d98e5f / dba06019183953be50c8ea4f2324cc975024410a; git hash-object verified; bash -n PASS; five fixture tests PASS (argument forwarding without logging, failure status, two invocations, missing wrapper, unwritable log). No real Gradle run locally. Real CI and repeat pending.
- C03b only if measured distribution/dependency cost warrants it: verify Gradle official archive digest and exact wrapper version; no unverified Maven cache, signing data or build state. For C04/C05/C07 follow [ADR-0007](adr/0007-bounded-incremental-pipeline.md). Retain C02 evidence above; no component source/lock or runtime changes.


### #76 baseline before C03a

Same domain sources as #75; docs-only HEAD `3a3a2b484362c509510f3894e460f0d57961abde`, checkout 69baca2d42618ac0783a67ad986d59173c649671. [Full #76](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46303062820) success, actual APK/13 hashes checked (STAGE_VALIDATION). Warm hits: Blender restore 5 + provisioning 29 = 34 s; Godot/templates restore 1+8 + provisioning 16 = 25 s; no save time. Total 59 s vs #75 repeat 47 s. Core artwork 131 s, engine 82 s, export+validation 81 s; jobs 199+258=457 s (vs 439 and 524 s for #75). Variability remains; no confirmed whole-pipeline speedup from cache. C03a must measure actual Gradle invocations rather than infer from aggregate export.

## C04a — isolated source workspace probe (prepared; do not activate while C03a CI runs)

Owner: central integration, source extraction-readiness verification only (Core remains the sole production executor). Base `c5e5ba494ec49e642e9034673bccc7f1669d643f`, PR #13. Follow ADR-0007.

- Reuse the full existing component verifier; for each selected component take only its exact locked source files and declared transitive dependencies, recheck SHA-256 before copying, and verify exact files/hashes before and after the test. Each probe uses a fresh temporary source directory, stripped Python environment and `-I -B`; no project/generated assets copied or reused. Fixed offline source-test entrypoints for architecture and materials only. SDK Linux/macOS adds this probe without removing existing tests. The resulting component-source-probe.json is source-test evidence, not independent package, OS sandbox or production artifact.
- Nine fixture tests PASS on Linux (exact source and test blobs 85880c6897e0a62fadb9f7b4e4e5884eb787ce87 / 1fc9f5d405e662f1ef9e764ca3fc1581464dbd3e). Local harness used the same read_file/require helpers and synthetic resolved report, not a checkout of domain sources. Tests include dependency closure, absent siblings, changed source, nonempty workspace, undeclared output, changed/missing input, symlink, real subprocess missing hidden import, successful isolated subprocess. Actual architecture/materials isolation and CI clean repeat pending.
- No new source groups, version changes or component lock edits; this is a central validation harness, not a second task runner. No parallel production execution or task-result caching enabled. Measure overhead; if real source tests reveal a hidden dependency, fix the owning contract rather than copying the full repository. C05a remains read-only planning until per-task inputs (including source scripts and environment) are complete. Existing CI must complete and its artifacts be verified before applying this prepared commit.

## C05a — read-only affected task planning (prepared together with C04a)

Owner: core (planner); central integration (CI and evidence). Base c5e5ba494ec49e642e9034673bccc7f1669d643f, PR #13, ADR-0007. Core 0.1.5; exact Git blob pins updated, no new domain dependencies. No changes to the execution DAG, rendering, caches, Android export or existing validators.

- New command: `gotham pipeline affected old_01 PROFILE BASE_SHA`. Compare exact committed ancestor and HEAD using NUL-separated Git path diff; includes adds/deletes and detects dirty checkout, unavailable/non-ancestor base or changed HEAD. No tasks execute.
- Reuse existing DAG and its declared inputs/outputs; add explicit known source annotations (not a complete execution-input contract). Show directly affected files, dependent tasks in topological order, additional prerequisites, unmapped paths and global integration/toolchain changes. Lock/config/core changes force conservative full plan; do not infer unaffected status from missing annotations.
- Schema 1 always emits full_clean_required=true and execution_authorized=false, including empty diff. There is no artifact reuse, cross-run cache or partial execution in C05a; environment-complete per-task identities and isolation still required by ADR-0007. SDK CI checks all five profiles using actual checkout parent (fetch-depth 2) and publishes affected-*.json with source-isolation evidence. Existing checks remain mandatory.
- Local tests: exact Go source/test blobs 3f990fc6a4ba4938fe5cd9c27dd5d1697305e72b / ca574b6219aa72de3e83fa3f095c8595772082f0, Go 1.23.2 Linux fixture harness using the existing DAG validation algorithm: 7/7 PASS (direct/downstream, prerequisites, duplicate inputs, global/unmapped fallback, empty diff, unsafe paths, cycles, real temporary Git snapshots with deleted/added filenames and dirty/missing-base fallback). Not a full SDK checkout test. C04a existing 9/9 fixtures repeated locally on exact blobs. Real component source tests and real CLI/CI/clean repeat pending.
- No performance claim: diagnostic planning overhead is small in fixture, but end-to-end benefit requires a separate measured execution experiment. Apply only after active #77 repeat has completed and evidence verified. Do not start C05b until C04a and task-scoped closure have passed verification.

### C03a measured repeat before C04a/C05a

Run #77, exact head `c5e5ba494ec49e642e9034673bccc7f1669d643f`, same merge checkout c6685dfe85409f35f4b6e61f4c92ab6bfd8428fb in both attempts. Actual repeat APK, all 13 evidence hashes and contact sheets verified (STAGE_VALIDATION); profile artifacts 15326858557 (attempt 1), 15328335753 (attempt 2). C03a KEEP as instrumentation; C03b remains deferred until a secure dependency-cache experiment is justified.

| Seconds, no queue | attempt 1 | attempt 2 |
|---|---:|---:|
| Gradle main / copy | 65 / 1 | 56 / 1 |
| Export | 70 | 60 |
| APK validation | 2 | 2 |
| Toolchain overhead incl cache restore/save | 49 | 55 |
| Core artwork | 219 | 110 |
| Core engine | 65 | 51 |
| Total sequential jobs | 509 | 388 |

Repeat saved Gradle directories: wrapper/dists 282300 KiB, caches/modules-2 152740 KiB (measured footprint, not download time). No cache of these directories introduced. Large variation in render times persists; no attribution of whole-build difference to profiling. C04a and C05a are a bounded combined diagnostic change per owner request, not production isolation or execution reuse. Full clean acceptance unchanged.

## #79 verified baseline and C04b — isolated Blender pair

Both [#79](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46306677463) attempts succeeded; actual APK, 13 evidence hashes, source isolation reports on Linux/macOS, ten affected plans and real visual evidence checked (STAGE_VALIDATION). SDK #18, Godot #128 and Lighting #14 success. C04a/C05a verified at source/diagnostic level; no execution reuse.

| Seconds, no queue | #79 r1 | #79 r2 |
|---|---:|---:|
| Core artwork | 129 | 116 |
| lab_blender | 30.297 | 25.313 |
| hero_blender | 92.928 | 84.747 |
| Core engine | 85 | 82 |
| Gradle main / copy | 81 / 1 | 76 / 1 |
| Export + validation | 88 | 83 |
| Artwork + APK job sum | 486 | 410 |

C04b experiment on base `1d2d492d207350328ad785dc8b99e53154423fed` / PR #13: Core 0.1.6, exact blob pins, no changed domain sources/dependency edges. [ADR-0008](adr/0008-isolated-blender-pair.md). New pipeline_workspace.go owns strict nonempty file copies and checks, stage/scratch temp dirs and publication; runArtPair permits only the known lab/hero group and checks read/write, write/write, ancestor collisions and completed deps. New adapter inputs include each builder and actual shared source/material files. Journal is written by the caller, independent worker errors block packaging, no new resume-safe tasks. Existing geometry, PNG, material, manifest, APK validators unchanged.

Workflow runs GOTHAM_ART_WORKERS=2 on PR; manual workflow_dispatch art_workers=1 for serial isolated comparison. Two processes each request 2 threads, one process requests 4, local unset = legacy. The flag is in source fingerprint. No cross-run task cache; generated outputs always fresh. Temp tree check is not OS sandbox and does not prove complete environment closure. The old .blend render target may reference an ephemeral path (packed textures); verify portable reopen before making any claim.

Local Linux Go 1.23.2 fixture with the exact modified pipeline_core.go and new workspace/test blobs: 7 test functions plus subtests passed under go test -count=1 -race (including actual runPipeline dispatch, simultaneous actions and fail-closed downstream gate). Fixtures used helper shims for unavailable full checkout; not actual SDK compile or Blender run. Additional actual pipelineTasks profile tests added to CI, pending. Compare overlap using journal Started/Finished, two-task wall span, job sum, actual GLB and real PNG; benchmark serial/parallel on same SHA before KEEP. No claimed speedup yet. C05b deferred until C04b evidence and environment-complete task input keys; existing materials-only local resume unchanged.

### C04b first real attempt #80: BLOCKED, no timing claim

[Run #80](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46308668088), same checkout as failed journal in BUILD_TROUBLESHOOTING §19. Verified journal: lab 96.215 s, hero 227.085 s, pair span 227.093 s; task intervals overlapped but both failed and rendered to the parent checkout. These are **invalid** isolation performance samples, not valid speedup evidence or an APK. Baseline #79 pair sum 110–123 s. Core 0.1.7 corrective change: absolute staged script and explicit PWD, actual adapter subprocess fixtures for workers 1/2. Full SDK, corrected real CI and repeat pending. No new reuse, no production approval. If corrected pair is slower than isolated serial or baseline, remove default parallelism and record the reason instead of pursuing unbounded tuning.

### C04b #81: isolation verified, parallel default rejected (30.11.2026)

[Run #81](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46315091652) attempts 1/2 success on HEAD cb812b2105077426c003ed33e0b3fd22cb92dc86, checkout 2a63a227dd66da17d07a2943fff7f280c5dba99b. Actual journals and repeat APK/PNG verified (STAGE_VALIDATION).

| Seconds, excluding queues | #81 r1 parallel | #81 r2 parallel |
|---|---:|---:|
| lab_blender | 56.439 | 95.123 |
| hero_blender | 141.458 | 231.618 |
| Pair wall span | 141.465 | 231.626 |
| Core artwork step | 146 | 238 |
| Core engine step | 52 | 85 |
| Export + validation | 64 | 84 |
| Artwork + APK job sum | 430 | 554 |

Baseline #79 sequential non-isolated pair 123.225 / 110.060 s, jobs 486 / 410 s. No measured parallel benefit; runner variance large, CPU utilization/peak memory not measured, no causal attribution. Same SHA parallel repeats: identical GLB, six Blender mean luma deltas below 0.001 (0–255), Godot six views +8.121 to +30.827, actual sheets reviewed. Cause unknown; not proof of parallelism causing brightness variation.

Decision: keep Core 0.1.7 checked staging; CI PR and workflow_dispatch default to isolated serial (1), parallel (2) diagnostic opt-in. Connector has no workflow_dispatch action; compare new PR run with unchanged component/toolchain pins, only workflow and docs differ, not identical checkout SHA. Full serial CI/repeat pending; no claim of faster serial until measured. C05b DEFERRED: project file staging does not prove complete environment/tool identity or Godot reproducibility. No new reuse, C03b deferred. After serial validation move to one S01 visual A/B with repeated baseline/candidate captures, no lab factor promotion.


### C04b #83: isolated serial default verified; C05b deferred (30.11.2026)

[Run #83](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46325719046), HEAD 7580bf91957fc97f3d52eeaab4bd2d123ea6d43d, checkout a6c28f95c103d13e9a177de5c923058a2980e948 attempts 1/2. All four workflows successful; exact APK/evidence and both hero sheets checked (STAGE_VALIDATION). Same component/toolchain pins as #81, central workflow default 1, parallel opt-in only.

| Seconds, no queue | #83 r1 serial isolated | #83 r2 serial isolated |
|---|---:|---:|
| lab_blender | 55.174 | 32.375 |
| hero_blender | 160.087 | 97.376 |
| Pair sum | 215.261 | 129.751 |
| Core artwork step | 223 | 135 |
| Core engine step | 52 | 55 |
| Gradle main / copy | 57 / 1 | 57 / 1 |
| Export + validation | 64 | 63 |
| Artwork + APK job sum | 516 | 406 |

#79 legacy pair 123.225/110.060 s, jobs 486/410 s; #81 parallel pair 141.465/231.626 s, jobs 430/554 s. Runner variance large, no proven end-to-end benefit; no controlled CPU or peak-memory samples. KEEP isolated serial for verified source/output boundary, no performance claim; parallel remains opt-in diagnostic. C05b DEFERRED: staging verifies declared project bytes, not complete environment closure; Godot six views still show between-attempt mean luma changes of 8.121–30.827, unchanged GLB. No new reuse, partial execution or Gradle/Maven cache. C05a remains read-only. This closes bounded C04/C05/C07 optimization iteration; next single S01 key-light A/B per ADR-0009, not more infrastructure tuning.

### C09a / C10a / O1 — first bounded combined CI change (30.11.2026)
Base 83c896d0301bd61fa03408d53b954578fb44c147; all five workflows success (Weather 46422679116, Android 46422688957). Weather artifact 15379318240 reported 343006432 bytes. Publish separate compact review videos while retaining full evidence and hashes unchanged. Add exact existing vendor archive cache keys and paths to Weather CI; shared loader still verifies bytes on every invocation, no extracted binaries or generated results cached. Weather triggers include lock and shared loader. C09a contract draft and ADR-0015 added; no skip or new orchestrator. Actual cold/warm timing, cache hit, review size, full CI and repeat pending. No artistic changes. C09b/C11/C12/C13 pending.

### C09a/C09b — diagnostic implementation; O1/C10a first run (30.11.2026)
Base 6645c87b802bf4c40e30206bb62ba49efab07905; Core 0.1.9, exact new blob pins, production lock graph unchanged. Contract references actual workflow inventory and all existing task IDs, affected reports direct owner and reverse transitive dependency closure, research separately. Negative tests and five profile checks on Linux/macOS added; actual test execution pending. FULL mandatory.
Weather [46431936073](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46431936073) success. Job 345 s; setup 41 s, capture 269 s, full upload 13 s, compact upload 2 s, cache save 4 s; both cache misses confirmed in job log, saved successfully. Full archive 343008073 bytes, compact 3631495 bytes (94.45x smaller, 98.94% less review download bytes); API metadata only, both actual archives downloaded but checksum verification interrupted by container access error. No warm speedup claim. Full gate unchanged; warm hit and checksum comparison pending. Prior baseline 123 s is not a comparable full 2-cycle capture. C11/C12/C13 pending.

### C14–C18 diagnostic prototype (30.11.2026)
Core 0.1.10, base d489bbeaf13c79d261f9a6df3f777076ea919b7f. Local content-addressed store for isolated serial Blender tasks, verified declared outputs, missing/tampered entry falls back to fresh work; all validators and packaging still run. Separate diagnostic journal/state, conservative entire checkout and run/tool identity, no cross-CI reuse or accepted APK. Negative fixtures added; actual tests and equivalence benchmark pending. C11/C12/C13 and cross-run registry remain open.

### C15-GHCR transport pilot
Use existing GHCR instead of custom service. First Core package tests, publish and pull in same job; unique tag and digest reference. No performance claim, remote resolver and artifact closure pending. Existing local diagnostic store stays separate. C11/C12/C13 remain pending.

### C19 — Linux-only regular SDK checks (30.11.2026)
Owner explicitly approved removing macOS from current CI. Previous 46436009327 Linux success, macOS cancelled without accessible log (404), targeted repeat ultimately workflow success. Retain every existing Go race/vet, Python, contract and plan validation on ubuntu-24.04; macOS/Windows compatibility unverified and not currently scheduled. No Android gate changes. GHCR transport pilot in same increment; actual publication and CI pending.

### C10b/C10c/C20/C21 — optional packaging and extracted cache experiment
Base f9a26d8b26f1ecab044bf960a9054d5cc5e3ed1f; previous five workflows success, GHCR Core publish/pull digest verified in job log. Ordinary PR retains artwork and engine evidence, omits Android setup/export/signature/artifacts; manual package_apk=true retains previous full checks. Extracted cache opt-in for manual run, verified against original pinned archive, invalid hit rebuilt. Added inventory/tamper/path fixtures. Timing and actual CI pending, no speedup claimed. C15–C18 remote GLB/PBR reuse still pending.

### C15–C18 artwork transport pilot
Base 07622c9b1ca5d20fee2dc9c1b12d1c25083e3fd2. Add manual trusted publisher of already generated art outputs, exact journal inventory and hashes, immutable digest roundtrip and isolated restore diagnostic with fresh fallback. No extra Blender run in publication job. No cross-commit reuse or timing claim yet; source/environment and provenance closure unresolved. C11/C12/C13 remain pending.

### C20 first ordinary integration run / CI-policy
Run 46443309349 success; artwork 199s, engine job 214s, sum 413s. Android Java/SDK/templates/signing/export and APK artifact steps skipped; existing engine checks ran. Historical 528s job sum is not controlled same-source A/B, so no causal speedup claim. Manual APK and extracted-cache benchmark pending. Root AGENTS now defines CI-01…CI-09; retain all acceptance gates. Artwork transport pilot included, actual publication/reuse unverified.

### C22a/C24a/C31a — diagnostic keys, model impact and timing
Base 4ee42b8b835344842fbb8df3110429f4e188a23a. Add diagnostic transitive component keys, model key diff, task journal timing artifacts, and fix stale component count test. No execution authorization, no cross-CI artifact reuse or visual skip. Actual CI and A/B pending. C23/C25–C30 and complete environment closure remain open. Prior successful run 46445167807 artwork 225s, engine 217s; task steps 176s and 170s respectively.

### C27a/C29a/C23a — verified Core handoff and artwork comparison
Base 0ed64013bf4dc4c4f6b7398c70e5bcd7850121dd. Build Core once per integration run, transport package to engine, verify exact lock/toolchain identity and binary SHA256, rebuild on miss. Trusted manual GHCR digest optional. Keep all existing tests. Compare isolated GHCR artwork restore to fresh outputs; no Blender skip yet. Record actual Core origin/timing. New CI pending; no measured acceleration claim.

### C23b — layered artwork transport
Base 44d1920c664d25a580c2e520da7580aa212a016a. Partition exact fresh journal inventory into materials, geometry and visual evidence, with separate immutable GHCR packages and supplier keys. Add tests for content invalidation and partition. Retain whole bundle and full validation. Whole-checkout source identity intentionally conservative; output keys are not predictive cache keys. Manual publisher and actual equivalence pending. No skip or acceleration claim.

### C09a/C09b/C10/O1/C11/C12/C13 — scoped reconciliation and evidence implementation (30.11.2026)
Base 9f6fb7b3ad02440686b7a38dc9751837ded249b0, PR #13. All four current HEAD workflows successful: SDK 46454566765, Godot 46454566653, Lighting 46454566713, ordinary integration 46454566847. C09a/b original 46434379641 Linux and macOS contract, race and vet steps passed; current Linux-only policy CI-07 retained (no new macOS claim). C10 cold/warm Weather 46431936073 attempts 1/2: 345/338s total, 41/40s setup, 269/267s capture; both warm archive hits, restore 2s/1s, verified fetch 0.259s/0.052s. No proven material net gain. Full/compact archive sizes 343008069/3631495 bytes on attempt 2, actual byte reconciliation still pending.
Carry forward only C11/O1/C12/C13 from prepared a5a8189 (do not overwrite later commits). O1 separate job downloads real full and compact archives, checks complete inventory/SHA256, compact subset, exact checkout SHA. C11 profiles select validated frames/videos/metadata, never modify captures, physics, or FULL repeat/cycles. Push runs comparison by default; manual options remain. C12 one bounded neutral Lighting probe in PR13: skip apt only if all required dpkg packages installed; log inventory and provisioning/backend timings; warm/night remain standard, same mandatory Vulkan checks for all. After first measurement remove PR auto-probe, retain opt-in or revert if inconclusive. C13 DEFERRED: no trusted complete Gradle/Maven dependency/plugin closure with verified hashes. No generated-result cache, no component version changes, no art/runtime change. Actual first and clean same-SHA repeat pending. C04b closed; C05b deferred.

### ADR-0023 — versioned build units and scoped Core package identity
Base 4ed893f84e34b9b68add0e72a226bb52e1d09e53; all four PR checks and Weather 46456342246 weather/verify-evidence success. Weather full 343006433 bytes, review 3629921, report 1584049; exact SHA in artifact metadata, independent verifier job passed; clean repeat still pending. C12 neutral install 12s + verify 1s, warm 31+5, night 15+1, complete_before=0 all; no skip or causal gain. Restore manual-only probe. C13 remains deferred. New submodule graph + version gate + Core v2 key/publisher/opt-in resolver; real tests/publication/lookup and timing pending. No claim Blender avoided or speedup measured.

### AC01 — offline Asset Compiler exact-checkout pilot
Base d97d5c3837efa91eb1006b361eb3b119aaf59a99; all four PR checks PASS (SDK 46459412263, integration 46459412789, Godot 46459412345, Lighting 46459412377). New central adapter validates actual Go art plan/journal output inventory, bytes and producer metadata; trusted manual package seal, explicit immutable digest restore before Blender, separate receipt, clean engine handoff verification, FULL/APK unchanged. Six contract/negative/roundtrip test methods added; actual CI and manual producer/consumer A/B pending. No timing or cross-commit reuse claim. Next: same-SHA manual fresh producer then manual asset_reuse with its digest, compare actual output hashes and Godot metrics, record skipped provisioning and runner time. If supported by evidence, scope per-task keys to source closure, material digests and tool/environment identity.

### AC02 — scoped task identities and diagnostic incremental execution
Base 3dc1001fe962e1cb4a76ca97770f18a8e58f5162; v1 [46462140734](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46462140734) all fresh art/engine steps success, exact PR merge checkout 27a68d503b5751d270ef83916b39cce484249c72, actual inventory check 39 files, 64 integration tests logged. SDK 46462140827, Godot 46462140858, Lighting 46462140730 PASS. v1 manual publisher/consumer skipped, no no-Blender or timing claim. Core 0.1.13/core.sdk 0.1.1 exact pins; three candidate package keys from actual DAG inputs, relevant source and unit versions, measured runner and tool identity; manual independent publication after successful fresh integration, automatic candidate lookup inside existing DAG, fresh fallback, separate diagnostic receipt and journal; quarantine observed same-key output mismatches. v2 still provisions Blender to verify environment and permit fallback; no proven environment completeness or production reuse. FULL/APK/default PR unchanged. Tests added, real CI pending. Next run trusted manual fresh asset_task_publish then asset_layers consumer, compare GLB/material SHA and frames/metrics, per-task actual seconds, runner time and output counts. Existing interface lacks workflow_dispatch action; manual invocation needed unless supported browser connection becomes available.

### AC02 A/B — одноразовый реальный контроль
Owner authorized execution; base 3cb07981a7f1df7fa21119c022174c06ddc6422d. Current AC02 SDK/Godot/Lighting PASS; integration in progress at preparation time. Connector cannot dispatch with inputs. Reuse existing android-preview workflow via workflow_call from existing Component packages push only on exact marker commit message, trusted integration branch. Run sequential fresh task publication and reuse on same SHA, without APK, with separate artifact names, fresh engine checks, independent journal/digest/actual GLB/material/artwork SHA comparison and task/job times. No extra permanent workflow, no default PR skips. Pending execution, no speedup or reuse claim. Reusable workflow's static publisher permission requires caller permission packages:write; active reuse artwork/engine jobs retain workflow-level packages:read and publisher is skipped. Do not trigger automatically on subsequent commits.

AC02-AB correction: push run 46465729208 rejected at configuration validation, zero jobs; no measurements. Local YAML parser reproduces colon-in-plain-scalar error and validates the folded scalar correction for three marker predicates. Exact GitHub annotation unavailable. New run pending; ordinary PR CI not cancelled.

### EC10 — verified raw geometry and registry roundtrip
HEAD 56163d03a7d4b71a1a24a5d41a110fcf333fa07f, PR merge 044a8ac5f5992e3b1f8072c8d804ff49e87f911d. SDK 46477431756 PASS: 87 declared nodes -> 84 unique recipes, 715 shared requests; cold 222 ms, warm 40 ms, local pack import 84 and restored root 41 ms (task only). Legacy and Go polygon/slot/winding multiset 20128/20128, missing/extra zero at 1e-6 m quantization. Trusted push 46477413152 PASS, producer 228/40 ms; independent runner imported 84, zero builds, 58 ms after network/import; actual root SHA ee33f706fdeee621ce5bf322f1d6f3a8f0d9df73f15d514687369547cbcc20f9, OCI sha256:fb2db66f27f2e696b7206f7f8dc06401a10cd719afc4aaf62f0a08be282d7faa, evidence artifacts 15405108743/15405852077. No Blender, UV, rendered or end-to-end equivalence claim. Next bounded reference probe compares actual GLB attribute tuples, materials/textures, six frame differences; no default runtime change.

AC02 historical task-level reuse confirmed separately: run 46467761713 (source cd414d47c7257320d7b147de6423ab6bd5987ea5), consumer artwork job 142026625891 logged ASSET_REUSED_VERIFIED for materials, lab_blender, hero_blender; handoff reused all three and rebuilt none. Both engine jobs and comparison report passed. No net end-to-end speed claim without measured report contents.

EC09-R scheduling: PR integration branch successors queue rather than cancel a running integration job; other ordinary PRs retain their existing cancellation policy. This permits prompt fast-forward without discarding in-flight legacy engine checks. At most one pending run in the same concurrency group is retained by GitHub.

EC09-R verified: run 46478503474, artwork 142060540788, artifact 15406739214. Both GLBs 7429780 bytes; all 7 groups zero missing/extra quantized position/normal/UV tuples, equal bounds/triangles/materials/transforms, embedded texture bytes equal. Different binary SHA. Six frame RGB mean absolute channel error <=0.01250/255, peak <=5/255. All four PR checks passed. EC11 switches fresh geometry to GRAC in existing task; remote recursive auto-reuse remains diagnostic, measure actual task/whole CI before default promotion.

EC11 integrated new Go geometry: run 46482065278 completed art and engine successfully. EC12–EC16 next controlled benchmark uses same-SHA fresh offline producer and no-Blender consumer with current validator/engine captures, measures actual wall/runner time including registry. No claim of default CI promotion until results.

CP02 profile routing: measure route job overhead and avoided Blender/Godot/Vulkan jobs on a bounded cache-only change. Actual output proof and Go tests mandatory; current large integration PR likely routes FULL due to mixed diff. No timing claim until observed. Manual asset-build and art-production remain distinct diagnostic profiles; full/release acceptance unchanged.

### EC16 — actual independent prepared consumer timing (30.11.2026)
EC16 [46484324131](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46484324131), exact checkout `f1411ea90cf1b69e320ef58620ead104b08f1dc0`: fresh artwork 142079698726 and engine 142081492945, trusted publication 142083574608, independent consumer artwork 142084543626 and engine 142084926691 all PASS. Prepared digest `sha256:b1d897cde0266d57a1b8fc62b16d58d69dc42443cb3970abaff7c28a06f3597d`; consumer Blender install/art task SKIPPED, receipt zero Blender invocations, verified handoff and 12 real hero comparison frames. No APK export. Current document-audit baseline HEAD `b997dee20cec391d29caec4b66b115621e00e943`: SDK 46486333220, Godot 46486333174, Lighting 46486333175, full integration 46486333278 all SUCCESS. No artistic inspection or device approval from these results.

| Job | Fresh producer path, s | Prepared consumer path, s |
|---|---:|---:|
| Artwork | 167 | 33 |
| Engine (historical job ID apk, export disabled) | 188 | 199 |
| Sum of job durations | 355 | 232 |

Source: GitHub Actions Jobs API started_at/completed_at, same controlled run. Artwork 5.06x faster; combined job time -123 s (-34.6%). Excludes queue, publication, other jobs and profile planning; one pair, not median or release benchmark. Current full PR path remains fresh. No claim of default production speedup. CP02 routing still needs isolated controlled scope and measured overhead.

### C09–C13 / O1 — final historical evidence reconciliation
30.11.2026 — C09a/C09b/C10/C11/C12/C13/O1 reconciliation (PR13, base 1d2105d745d23ffde508094343f205b3d15b9b9f). Historical C09 contract/race/negative checks: 46434379641 Linux and macOS PASS at d489bbeaf13c79d261f9a6df3f777076ea919b7f; routine CI remains Linux-only per CI-07. Weather 46431936073 at 6645c87b802bf4c40e30206bb62ba49efab07905 attempts 1/2 SUCCESS, C10 verified vendor archives only; 345/338 s total (41/40 setup, 269/267 capture, no material causal speedup). O1/C11 first and independent clean repeat 46456342246 at 4ed893f84e34b9b68add0e72a226bb52e1d09e53 SUCCESS; actual repeat verifier job 142022890484 checked 2003 full and 4 compact files, comparison 21 selected files, full_required=true. Repeat artifact IDs 15402985467 full 343006431 B, 15402411157 compact 3629921 B, 15402930881 verification 1584052 B. Full manifest SHA256 d2f915dccc0c4b0e16ab42b6a1b52d8e158773900dd8f092d32f0df4b5fa1e76; full archive SHA256 12403f3cb78286c1cd2a3f05d0c9a8b2efbac07176468691211e9a81bc20cc84; compact archive SHA256 243815f18721a59bc99a4d051d5ed9c4c7de4a0f104d74b8f0a62b25a39446e5. Approx 98.94% smaller review; full retained, no change to rendering or physics. C12 bounded probe recorded 12+1/31+5/15+1s, no complete preinstalled inventory or proven benefit; manual-only. C13 DEFERRED: incomplete trusted dependency/plugin closure and hashes. C04b closed, C05b deferred. No further experiment in these stages needed. Overall current integration clean repeat still pending; subsequent parallel work introduced a failing CI fixture; do not infer acceptance from historical results. S01 REWORK, S02 blocked.

### 01.12.2026 — C09–C13/O1 closeout, fresh FULL repeat
PR13 base `97221fb3705e58b10371389895d663b484eec4da`: SDK 46526932085, Godot 46526931782, Lighting 46526931733 PASS; integration 46526931800 failed in existing RQ diagnostic (job 142232898955, step 41). Log shows missing PulseAudio/ALSA device and Godot ERR_CANT_OPEN, despite successful Vulkan Mobile initialization; existing strict error scan correctly fails. Select Dummy audio explicitly for this silent CI capture, not suppress errors; renderer, backend, hashes, frames and all validation remain unchanged. No art/runtime/source pin changes. Rebase prepared 8b0e812 closeout onto latest HEAD without reverting concurrent work. Exact trusted push marker runs existing fresh FULL twice, sequential independent runners, no prepared/task/generated reuse, no APK, no publisher. Each phase records actual checkout and SHA-256 inventories plus existing journals/artifacts. Historical C09–C13/O1 evidence remains valid for recorded SHAs; current FULL results pending. S01 REWORK, S02 blocked.

### 01.12.2026 — C09a/C09b/C10/C11/C12/C13/O1 closeout: VERIFIED
Technical CI optimization scope closed at tested checkout `8ca866b2429e4a1d30a7bc0a5b5cd7957157f7c6` (PR13). All five workflows on this HEAD passed: SDK 46530735757, Godot 46530735771, Lighting 46530735692, ordinary integration 46530735736, [Component packages 46530727951](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46530727951). The last ran two sequential fresh FULL phases, independent jobs, exact checkout verified from logs and four evidence archives. Producer jobs 142243743071/142248093343 and engine jobs 142245816101/142250765302 PASS; fresh artwork, component agreement, software Vulkan verification and engine pipeline steps executed; prepared/exact/task result reuse, extracted-tool cache, APK export and artwork publication skipped. Verified vendor archive caches restored. Source texture seed and same-phase handoff are existing verified inputs, not reused generated art across phases. No load tests or EC20.

Downloaded 18 actual ZIP archives (9 per phase), checked every archive SHA-256 against Actions metadata and CRC, all 37 producer and 31 engine manifest entries against actual archived bytes per phase (136 file checks total), and all four journal SHA-256 values against actual journal bytes. Both journals per phase report TECHNICAL_PASS, art 6/6 and engine 7/7 tasks PASS. Across phases 45/68 paths identical, 23 differ; all 18 hero Godot PNGs and old_01.glb identical (GLB SHA-256 cd4dc290b29d8da79af131ae0a5227d1c36dbb786c2ddf1e28363a560d3b2329). 22/38 PNGs identical overall; Blender reference frames, lab GLB/frames and some metadata/comparisons differ. This is a fresh technical gate repeat, NOT a global bitwise reproducibility claim or visual acceptance. No APK/device check in this pair; mandatory release gates remain unchanged.

Final disposition: C09a/C09b verified contract and historical Linux/macOS race/negative checks 46434379641; C10 verified immutable vendor archive cache, no proven speedup (46431936073 attempts 1/2); C11 and O1 verified full/compact and clean repeat 46456342246 attempt 2, review 3,629,921 B vs full 343,006,431 B (~98.94% smaller); C12 bounded experiment completed, no proven speedup, keep backend verification; C13 DEFERRED pending complete trusted Gradle/Maven dependency/plugin closure and hashes. C04b closed, C05b deferred. No further experiment in this agreed scope. S01 remains REWORK, S02 blocked; prod/PR14 untouched. Stop this CI optimization cycle; other work requires its own scope. This documentation-only closeout is not a new tested checkout or release authorization.

**Actual artifact IDs (first / repeat):** producer evidence 15431626626 / 15432517701; engine evidence 15433020567 / 15431263285; art journal 15431571730 / 15431459677; engine journal 15432865641 / 15432243975; runtime assets 15431267104 / 15431918581; Blender review 15431237047 / 15431459686; Godot review 15433005576 / 15432254068; visual review 15431087644 / 15432044144; lab 15432975573 / 15431243484.

Manifest SHA-256 first producer b512bfcbf68e0bb27e4ba6295c4cff15e9c1f6910d24623714418cf9b789bb8a, repeat producer 5631c523924a763a17f8d35327f9bbd1533010aeae87211138c9a464cfca1879; first engine faf7925441dbf968bb1c8e7b698d203966908ef04944a75f51e1541e748bafd0, repeat engine 032fe4555b4044d0816701434fff79193f3197f2e1fa7f4c26055e7b75d22f5b.
Journal spans (first → repeat, seconds, excluding provisioning/queue): art 130.5 → 216.8; engine 179.0 → 112.3; hero Blender 98.3 → 157.3; lab Blender 31.1 → 57.9. Sum of art+engine spans 309.5 → 329.1 s. Not comparable directly with baseline job durations; variation on identical SHA is substantial, no causal acceleration claimed. Alternatives already tested/rejected or deferred per ADR-0015; do not extend experiments.

## 2026-12-02 — CI compiler/dependency cache consistency
Asset Factory run 46935873949 passed; cold Gradle 113s, NDK provisioning 42s, Go tests 27s, host JNI 10s, ARM64 compile 9s. Enable Go compiler/dependency cache in active Gotham workflows (existing verified Godot archive cache and GRAC asset cache unchanged). Android repositories use trusted same-repository Gradle cache writes, exact NDK version checks where needed, and verified Godot archive reuse in Render Agent. No reduction of mandatory checks or changes to product versions. APKs remain explicit runtime/IPC/toolchain diagnostics, not city-content outputs. Cache scope is repository/ref-local; warm timing and cache size/benefit not yet measured. Do not equate cache hits with fresh evidence.
