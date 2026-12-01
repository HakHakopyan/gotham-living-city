# Gotham art production and engine integration

## Goal and ownership
[Product Direction / ADR-0049](PRODUCT_DIRECTION.md): the legacy pipeline described below is preserved as required regression/technical evidence, not the default artistic work target. New art uses shared prepared candidate families and existing World Lab, independent of viewpoint. S01 only: old_01 canonical main envelope 23 × 25 × 29 m, ground center origin, unchanged placement and city geometry. World Definition + GRAC produce geometry; materials own licensed PBR; Blender offline adapter owns UV/material binding, complex authoring and reference renders; Godot consumes actual GLB. No per-building Python geometry generators.

## Workflow (current)
[Android integration workflow](../.github/workflows/android-preview.yml) selects a profile before provisioning. See [CI policy](COMPONENT_CI.md), [commands](COMMANDS.md), [current state](CURRENT_STATE.md).

1. Asset Build: Go definition/graph/CAS/tests; no Blender or Godot. Automatic skip is bounded to validated cache-only scope.
2. Art Production: explicit offline producer, pinned Blender 4.2.9 on Linux, verified PBR maps. Go GRAC produces centimetre Mesh IR; `grac_bridge.py` consumes it, binds UV/materials, exports GLB and renders six hero day/night views plus three material-lab reference frames. Render ground/camera/lights are excluded from GLB.
3. Validate GLB header, embedded resources, named groups, exact catalog/provenance and geometry budgets. Fresh producer + integration can publish the prepared package (materials/models/references) to GHCR. Retain immutable provenance; reference evidence bound to exact GLB/materials.
4. Engine Integration: restore verified prepared resources, no Blender install/invocation. Missing or incompatible package → BLOCKED_ASSET; no procedural fallback for required assets. Godot 4.5.1 imports, tests, captures real frames and validates evidence. FULL currently still uses fresh producer and engine path.
5. APK Release: only explicit request; current fresh acceptance, signing, AAPT/AAPT2, package ID, ABI, ZIP integrity, SHA-256 and release checks stay mandatory. No routine APK.

## Artifacts (run evidence, usually 14 days)
- gotham-blender-review: six hero reference PNGs, lab evidence, GLB and manifest; .blend included only by offline fresh producer.
- gotham-runtime-assets: exact generated/downloaded runtime inputs.
- gotham-godot-review, gotham-material-lab, gotham-visual-review: actual Godot frames, comparison metrics and contact sheets.
- gotham-compiled-receipt: prepared consumer provenance and facet hashes, not a fresh art PASS journal.
- gotham-artpipeline-arm64: explicit signed APK only, name `gotham-v<versionName>-build<run_number>-r<run_attempt>.apk`; SHA256SUMS.txt uses that name. Package org.livingcity.artpipeline.

## Initial gates (engineering budgets, not measured GPU targets)
Per reference building: <=50,000 triangles, <=120,000 exported vertices, <=12 mesh primitives, <=9 embedded images, <=16 MiB GLB. Textures requested at 1K. No external GLB buffers or textures. No camera or animation in asset. Runtime checks require imported dynamic window nodes and verify canonical layout dimensions.

## MacBook M2
Install only the selected profile tools. Go asset proof needs no graphics executable. Explicit art and engine require the pinned tool versions, Python/Pillow for validators and compatible environment. Use the existing Go Core instead of invoking a retired Python geometry entry point.

```sh
mkdir -p build
(cd sdk && go build -trimpath -o ../build/gotham-sdk ./cmd/gotham)
build/gotham-sdk ci verify-asset
# Explicit offline production:
GOTHAM_BLENDER=/Applications/Blender.app/Contents/MacOS/Blender build/gotham-sdk pipeline run old_01 art
# Existing verified art handoff:
GOTHAM_GODOT=/Applications/Godot.app/Contents/MacOS/Godot build/gotham-sdk pipeline run old_01 engine
```

Open project.godot and run F5. Generated assets and private signing files are ignored. Current regular CI is Linux; macOS execution is not revalidated by a Linux result.

## Release and art approval
CI green is not art approval. Compare offline reference renders and real Godot device screenshots at night and day; test 30 FPS, uncapped benchmark, sustained thermal behavior and battery drain. Offline Cycles lights and shadows are NOT baked into GLB; Godot uses its own mobile lighting. No lightmap baking or automatic LOD export in this iteration. Model geometry is an original scripted prototype, not a finished photorealistic street. The PBR comparison toggles procedural city materials outside the authored building; embedded Blender maps remain active. Keep previous versions for comparison. No WallpaperService yet. Do not merge until the user reviews art and verifies on the phone.

## Security and reproducibility
Read-only GitHub token; no release secrets, no public signing key. Debug keystore is temporary, so later builds of the same package may require uninstall/reinstall; no automatic releases. Record all failures and validated fixes in docs/BUILD_TROUBLESHOOTING.md. Do not bypass strict checks. Official Blender release index: https://download.blender.org/release/Blender4.2/ .

## Краткий регламент визуального CI (29.11.2026)

Цель: не просить владельца устанавливать каждую промежуточную APK. Сначала технические проверки и визуальный разбор реальных кадров агентом; на телефон — только кандидат, прошедший этот фильтр. Ниже указан фактический статус, а не утверждение о готовности будущих функций.

| Шаг | Что делает | Результат / артефакт | Статус |
|---|---|---|---|
| P01. Входные ресурсы | Фиксирует SHA исходников, версии Blender/Godot, лицензии и хеши карт | provenance.json, source-commit.txt | Работает в v0.5; постоянная фиксация утвержденных хешей ещё нужна |
| P02. Моделирование | Создаёт эталонный объект, UV и PBR; сохраняет редактируемый источник | .blend, GLB | Работает; новая модель S01 ожидает CI |
| P03. Геометрия | Проверяет GLB, именованные меши, лимиты, размеры и целостность | validation.json | Базовые проверки работают; расширенные проверки S01 нужны |
| P04. Рендер Blender | Снимает три фиксированных ракурса днём и ночью | gotham-blender-review: шесть PNG, параметры камер | Два PNG подтверждены в v0.5; шесть предусмотрены в коде S01, ещё не проверены |
| P05. Импорт Godot | Передаёт тот же GLB и текстуры, сверяет хеши и запускает тесты | gotham-runtime-assets, CI logs | Работает в v0.5 |
| P06. Рендер Godot | Снимает реальные кадры Mobile/Vulkan на тех же ракурсах и состояниях, без UI | gotham-godot-review: шесть PNG, метаданные | Запланировано; ещё не реализовано |
| P07. Автопроверка кадров | Проверяет наличие, декодирование, размеры, пустые/однотонные кадры, хеши, регрессии по утверждённому baseline | visual-metrics.json, контактный лист | Запланировано |
| P08. Художественный анализ | Агент скачивает PNG, открывает их, сравнивает пары Blender/Godot и предыдущую версию; оценивает силуэт, глубину, материалы, свет, артефакты и композицию | visual-review.md с вердиктом REWORK / CANDIDATE / BLOCKED | Ручной вызов агентом подтверждён для Blender v0.5; автоматическая оркестрация не реализована |
| P09. Повторная валидация | После правок — чистая сборка проверяемого SHA, повтор тестов, сравнение кадров, контроль регрессий | Два CI-отчёта и запись в STAGE_VALIDATION.md | Обязательное правило; S01 ещё не прошёл |
| P10. APK и телефон | Проверяет подпись, манифест, ABI, SHA, уникальное имя; выдаёт только визуально проверенного кандидата; владелец подтверждает FPS, нагрев, батарею и внешний вид | Версионированный APK, отчёт устройства | Сборка APK работает; уникальное имя и визуальный шлюз ещё не подтверждены |

### Правила визуального анализа

- Для каждого изображения сохранять идентификатор ассета, SHA, рендерер, версию движка, разрешение, положение камеры, направление, FOV, режим света, экспозицию, цветовое преобразование и параметры качества. Сравнение допускается только при сопоставимых условиях; Cycles и Godot могут отличаться физикой света и тонмаппингом.
- Использовать реальный GPU-рендер или программный Vulkan с явной пометкой среды; headless dummy не является источником визуальных кадров. Серверный кадр не подтверждает производительность или идентичность Android-рендера.
- Сначала проверить технические метрики. Затем агент визуально открывает кадры и записывает конкретные дефекты, их приоритет и план исправления. Метрики и художественная оценка независимы; не вводить произвольный процент фотореализма.
- REWORK: остаются существенные дефекты — исправить в текущей ветке, повторить P02–P09. BLOCKED: отсутствуют кадры, сбой CI или нет возможности открыть артефакт; не выдавать кандидата. CANDIDATE: агент не выявил блокирующих дефектов, повторные проверки успешны; можно передать APK для финального физического теста.
- GitHub Actions сам по себе не обладает зрением ИИ. Пока агент анализирует скачанные файлы в сессии ChatGPT. Для полностью автономного запуска потребуется отдельно реализованная интеграция с моделью анализа изображений (разрешения, секреты, бюджет), либо доступный мониторинг с проверкой артефактов. Не обещать фоновые проверки без подтверждённого механизма.
- Не переходить к S02 без художественной и физической приемки S01 по DEVELOPMENT_STAGES.md. Промежуточный APK может существовать в CI, но не направляется владельцу как готовый кандидат.


S01-13: one separate diagnostic ABBA night key-light comparison after six official hero captures; 0.52/0.78 only, same GLB and cameras. Diagnostic JSON and sheet accompany existing artifacts; MEASURABLE is not CANDIDATE. See ADR-0009 and ICD. No runtime promotion or device acceptance.
