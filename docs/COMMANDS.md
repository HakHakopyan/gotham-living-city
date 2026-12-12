# Команды разработки

Из корня репозитория. Go 1.23.12 обязателен для SDK; Godot 4.5.1 только для engine/lighting; Blender 4.2.9 только для явного art producer или переходного FULL/APK. Python с Pillow 11.3.0 для соответствующих валидаторов. Выбирать профиль до установки инструментов. JDK/Android SDK — по [CI](../.github/workflows/android-preview.yml). Linux vendor pins — [toolchain.lock.json](../toolchain.lock.json), на Mac использовать Apple Silicon бинарники.

## SDK и проверки

```sh
mkdir -p build
(cd sdk && go test -count=1 -race ./... && go vet ./...)
(cd sdk && go build -trimpath -o ../build/gotham-sdk ./cmd/gotham)
python3 tools/integration/verify_components.py
python3 -m unittest discover -s tools/integration -p 'test_*.py'
build/gotham-sdk check
build/gotham-sdk stage
build/gotham-sdk ci profiles
build/gotham-sdk ci verify-asset docs/examples/ci-content-proof.json
# Asset-ID-based legacy runner examples are historical; use explicit jobs below.
```

## Исторический интерфейс исполнения (не запускать для активного мира)

The following asset-ID commands document retired compatibility paths, not active authoring. Do not execute them or restore their removed inputs. Use the explicit content-independent job and current integration workflow below.

```sh
build/gotham-sdk pipeline plan old_01 review
build/gotham-sdk pipeline run old_01 review # explicit fresh art + engine
build/gotham-sdk pipeline status old_01 review
build/gotham-sdk pipeline diagnose old_01 review
build/gotham-sdk pipeline resume old_01 review
```

Локальные DAG-режимы: fast, definition, art, engine, review, lighting. Не путать с CI profiles из ADR-0029. Engine требует проверенный handoff; lighting — locked reference/ресурсы и профиль. Не запускать задачи одного workspace одновременно. Resume не равен чистой приемке. GOTHAM_BLENDER, GOTHAM_GODOT, GOTHAM_PYTHON задают пути; GOTHAM_ROOT — корень. На macOS Godot.app обычно содержит Contents/MacOS/Godot.

```sh
build/gotham-sdk verify-budget old_01
build/gotham-sdk apk-name 73 2
```

Первая команда требует построенный артефакт; вторая — пример имени, не скачивание APK.

## CI

[PR #13](https://github.com/HakHakopyan/gotham-living-city/pull/13), [Actions](https://github.com/HakHakopyan/gotham-living-city/actions). Проверять HEAD, checkout, run/attempt; при failure читать failed job log; при активном CI не переносить ветку. Полная Android сборка и clean repeat — по действующему workflow.

Полные параметры: [GOTHAM_SDK](GOTHAM_SDK.md), [PIPELINE_CORE](PIPELINE_CORE.md), [LIGHTING_STUDIO_ICD](LIGHTING_STUDIO_ICD.md), [STAGE_VALIDATION](STAGE_VALIDATION.md).

## Историческая диагностика затронутых задач (C05a)

```sh
build/gotham-sdk pipeline affected old_01 review EXACT_BASE_COMMIT_SHA
```

Подставить полный SHA предка текущего HEAD. Команда показывает известные изменения входов, зависимые задачи и причины полного плана. Это read-only диагностика: не запускает сборку, не пропускает проверки и не разрешает кеширование результатов.

## C04b — historical A/B isolated Blender tasks (retired fixture)

From a provisioned clean workspace:
```sh
GOTHAM_ART_WORKERS=1 build/gotham-sdk pipeline run old_01 art
GOTHAM_ART_WORKERS=2 build/gotham-sdk pipeline run old_01 art
```
Use a separate clean checkout per acceptance run. 1 (default, including unset) = isolated serial, 2 = isolated pair. Legacy non-isolated default was retired by EC11. The same validators and fresh generated resources apply. CI PR and manual dispatch default to 1; manual dispatch can choose 2 for diagnostics. Affected plan remains diagnostic only.

### GRAC diagnostic commands
From the repository root, using the existing built SDK and explicit approved catalog selected for the diagnostic:
```sh
: "${CATALOG:?Select an exact existing catalog}"
build/gotham-sdk grac plan "$CATALOG"
build/gotham-sdk grac ab "$CATALOG" /tmp/grac-cas /tmp/grac-out
build/gotham-sdk grac pack "$CATALOG" /tmp/grac-cas /tmp/grac-package
build/gotham-sdk grac unpack "$CATALOG" /tmp/grac-import /tmp/grac-package
```
`grac pull` accepts a verified immutable GHCR digest; only trusted CI publication. GRAC geometry is active in the art producer since EC11; these commands are local/diagnostic, not release authorization. Prepared static GLB export: `build/gotham-sdk grac export-compiled INPUT_JSON OUTPUT_GLB` (new output path; explicit prepared triangles/normal/UV/PBR, not raw Mesh IR).

### CI profiles
`gotham ci profiles`; `gotham ci route auto EXACT_BASE_SHA`; `gotham ci route asset-build`; `gotham ci verify-asset PROOF_MANIFEST`. The last command builds and restores the current S01 mesh without Blender/Godot and checks the approved baseline; no release authority.

Android workflow dispatch `profile`: `asset-build` (Go only), `art-production` (offline candidate generation, no Godot), `engine-integration` (prepared package, Go/Godot), `apk-release` (signed APK, current fresh gates), `full` (all integration checks, APK only if explicitly requested). PR auto route is conservative and emits profile evidence before tool setup. Only the approved cache-only scope can skip graphics after exact baseline proof. Prepared consumer blocks on missing/invalid package; use the actual selected profile and current permitted producers, not retired content commands. See [CURRENT_STATE](CURRENT_STATE.md).

## Documentation validation

From the repository root, after building the Go SDK:

```sh
mkdir -p build
build/gotham-sdk ci profiles > build/ci-profiles.json
python3 tools/integration/validate_docs.py --profiles build/ci-profiles.json --output build/documentation-validation.json
python3 -m unittest discover -s tools/integration -p 'test_validate_docs.py'
```

No network, Blender or Godot. Stage newly added documents in Git before local validation; the CI checks the committed tracked inventory. The report lists each broken link/contract with a source path and, where applicable, a line number.

### Architecture unit verification (historical fixture commands; use existing SDK CI for current contract)
After producing `build/submodule-plan.json` via `gotham pipeline modules old_01 fast EXACT_BASE_SHA` and `sdk/pipeline-{fast,art,engine,review,lighting,definition}.json` via `gotham pipeline plan old_01 MODE`, run:

```sh
python3 tools/integration/validate_unit_contract.py --module-plan build/submodule-plan.json --plans sdk --output build/unit-contract-validation.json
```

The report verifies references and declarations; it is not evidence that the referenced tests ran. See [ADR-0030](adr/0030-unit-verification.md).

### Prepared static DAG (EC18/EC19)
`gotham prepared build CATALOG INPUT_DIR CAS OUTPUT_DIR` — existing Definition v2, output prepared, immutable source leaf JSON <SHA256>.json with compiler prepared/<SHA256>, composition prepared-assembly/v1. Output validated prepared JSON and GLB per root. `registry-build` restores individual compatible nodes via existing GHCR (ORAS authenticated read), rebuilds supported parents and blocks on missing offline leaf; `registry-publish` is trusted CI-only after local build. Use fresh output directory. No Blender/Godot or load test. Ordinary PR13 prepared whole-package consumer is separate until S01 node migration is validated.

## Content-independent job (ADR-0052)
From project root, after building SDK:
```sh
build/gotham-sdk pipeline job plan sdk/cmd/gotham/testdata/pipeline-contract.job.json
build/gotham-sdk pipeline job run sdk/cmd/gotham/testdata/pipeline-contract.job.json
build/gotham-sdk pipeline job resume sdk/cmd/gotham/testdata/pipeline-contract.job.json
```
Inputs are repository-relative explicit declarations; output is confined to `build/jobs/<id>/`. Supported operations: `compile_mesh`, `validate_mesh`, `export_prepared`. The job uses Pipeline Core's journal and does not read the city registry. The previous asset-ID-based commands are legacy content compatibility only. `ci verify-asset PROOF_MANIFEST` (or `ci verify-asset CATALOG BASELINE`) is actual content proof, not a generic fixture gate; the current product proof file is transitional.

## Data-only phone delivery (current S01)
After actual prepared-street capture, `python3 tools/integration/street_runtime_bundle.py FACTORY_OUTPUT NEW_BUNDLE_DIR --kit SELECTED_KIT --layout SELECTED_LAYOUT --bindings SELECTED_BINDINGS --style SELECTED_STYLE --capture SELECTED_CAPTURE --zip NEW_CITY_ZIP`. Resolve the uppercase placeholders from the selected world's pinned job/contract, not from generic defaults. Explicit `--style` is also required for `--stage-review`, `--verify-review`, `--verify-bundle`; historical commands without it predate the explicit input contract. Existing Godot CI publishes `gotham-city-data` with actual checkout and SHA-256, diagnostic only. Trusted local Relay publisher accepts the verified ZIP; it must not be copied to phone Downloads automatically or treated as an APK/release.

## Data-driven geography local review

The selected world's layout can declare `geography` with `schema: 1` and a list of surface polygons. Each polygon has an `id`, a `material` slot from the selected style, `elevation_m` and `points` as `[x, z]` pairs in world metres. Use simple horizontal polygons with no closing vertex. Use separate polygons for ground, road, water and elevated decks. The selected style controls visual appearance. Existing tiled `road`, `pavement` and `curb` slots remain available.

An optional `walk_route` holds eye positions in metres, `speed_mps` and `look_ahead_m`. Sample that route in a local quick review with `--review-walk-samples=2..240`. A cinematic package can bind `art-direction.json` and `street-presentation.json` by SHA-256 through `presentation`.

Set `views` to fixed cameras with an ID, position, target and FOV. Run the existing Godot capture script with `--review-quick`, two explicit view IDs, selected conditions and a fresh review directory. Prepared mode reads the same layout as the preview. Use the existing factory build and package commands with explicit inputs and omit `--zip` for local geography review.

Layouts with explicit geography need neither straight-street dimensions nor the straight-street light field. Older layouts retain their rendering through the legacy adapter. The phone exporter rejects explicit geography until the mobile package and viewer can agree on compatibility.
