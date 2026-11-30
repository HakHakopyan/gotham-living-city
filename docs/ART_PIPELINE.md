# Blender → Godot → Android art pipeline

## Goal
Use one fixed reference street, not city-wide scope growth. First authored asset: old_01 (23 × 25 × 29 m main envelope, origin at ground center, roof decoration above). Its position in district_layout.gd is unchanged. Blender creates original editable geometry, UVs and photographic CC0 PBR maps. Godot imports the actual GLB and uses existing time-of-day materials for named glazing meshes. The remaining buildings are unchanged.

## Workflow
[.github/workflows/android-preview.yml](../.github/workflows/android-preview.yml) runs on pull requests and manual dispatch, not every intermediate feature-branch commit. Superseded runs on the same ref are cancelled. Independent Godot checks run a quick procedural fallback without downloads; this is not the full asset gate.

1. Artwork job (Ubuntu 24.04, Blender 4.2.9): download official binary and verify published SHA-256; fetch ambientCG maps once and record hashes and CC0 provenance.
2. Run tools/blender/build_old_01.py headless with failure exit code. Output an editable packed .blend, GLB and two 720 × 960 CPU Cycles reference renders (day/night). Render-only ground, cameras and lights are excluded from GLB.
3. Validate GLB JSON/header, embedded resources, named mesh groups, geometry and size budgets. Publish the exact asset bundle and a separate artist review archive.
4. APK job depends on successful artwork. Download runtime assets from the same run, verify hashes again, import Godot 4.5.1 and execute both checks and integrated-scene smoke test. Missing GLB or PBR maps fail this job; local fallback is allowed only for development.
5. Export Gradle Android ARM64, check signature, AAPT/AAPT2 manifest, package ID, ABI and ZIP integrity, calculate SHA-256 and publish the debug APK.

## Artifacts (14 days)
- gotham-blender-review: old_01.blend, old_01.glb, day.png, night.png, manifest.json, validation.json, provenance.json, source-commit.txt.
- gotham-runtime-assets: exact generated and downloaded assets for the next job.
- gotham-artpipeline-arm64: signed APK and validation/provenance reports. APK filename: `gotham-v<versionName>-build<run_number>-r<run_attempt>.apk`; SHA256SUMS.txt references the same filename. The ZIP artifact label stays stable for automation. Package org.livingcity.artpipeline, independent of v0.1–0.4.

## Initial gates (engineering budgets, not measured GPU targets)
Per reference building: <=50,000 triangles, <=120,000 exported vertices, <=12 mesh primitives, <=9 embedded images, <=16 MiB GLB. Textures requested at 1K. No external GLB buffers or textures. No camera or animation in asset. Runtime checks require imported dynamic window nodes and verify canonical layout dimensions.

## MacBook M2
Install Blender 4.2.9 for Apple Silicon, Python 3, Godot 4.5.1 with matching export templates, Java 17 and Android SDK. From repo root:
```sh
python3 tools/fetch_pbr_assets.py
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python tools/blender/build_old_01.py
python3 tools/blender/validate_asset.py
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . --editor --import
GOTHAM_REQUIRE_PBR=1 GOTHAM_REQUIRE_BLENDER=1 /Applications/Godot.app/Contents/MacOS/Godot --headless --path . --script res://tests/preview_checks.gd
```
Open project.godot and run F5. Generated assets and private signing files are ignored. Blender source file can be edited locally; for durable edits update the generator or add a separately versioned authored source asset. For further production use, pin approved material content hashes and persist reviewed source assets; current external downloads record actual hashes but do not guarantee future byte-identical rebuilds.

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

## Послойные кадры (ADR-0008)
Сохранять на трёх контрольных ракурсах A: clay, B: реальные PBR без emission при том же нейтральном свете, C: действующие day/night. D: отражения/атмосфера, E: камера/цветокоррекция — планируются, не фиктивные кадры. Все слои используют один GLB; A/B одинаковые свет, экспозиция, камера, размеры. Сравнение B/C включает изменение постановки и emission. Существующий 12-frame Blender/Godot контроль не заменён. В одном Godot захвате — шесть дополнительных PNG; при неизменных параметрах будущая оценка D отдельно, E с изменённой камерой отдельно. 
- Render: build/godot-review/{a_geometry,b_materials,day,night}{,_2,_3}.png, metadata.json (контракт schema 1, источники SHA, actual GLB SHA, параметры, камеры, frame_hashes, within_run_stability).
- Quality: build/visual-review/layer-metrics.json и layer-contact-sheet.png; валидирует 12 реальных Godot кадров, общую идентичность, неизменность нейтрального света A/B, хеши, PNG 720×960, variation и stability <=0.5. D/E NOT_IMPLEMENTED.
- Core: прежние hero_godot и hero_compare; дополнительные declared inputs/outputs. Central CI: существующие bundles gotham-godot-review, gotham-visual-review, layer evidence также в APK integration manifest. Не изменять code gates или расширять город. Новая реализация требует реальных CI/PNG и чистого повтора.

## Reference-to-Realtime (ADR-0012)
В существующем art/engine pipeline: (1) реальный ассет + проверенные материалы; (2) Cycles reference с зафиксированными камерами, светом, экспозицией, color transform, renderer/version, seed/samples и SHA входов/кадров; (3) визуальная карта дефектов с выбором direct/bake/approximate/omit для каждого эффекта; (4) перенос проверяемой гипотезы в Godot Mobile; (5) matched A/B, restoration при обратимом эксперименте, A–E, clean repeat и device review. Сохранять лицензию, единицы, UV, source/derived SHA и параметры baking при его реализации. Не сравнивать несопоставимые камеры или межсборочный дрейф как эффект правки; #105 r1/r2 ранее сообщался как несовпадающий, причина не подтверждена. Фотографический эталон и карта причин — следующие рабочие результаты; не объявлять несуществующие карты или схемы реализованными. Никаких новых CI workflow и stage gates данным решением.


R2R11 diagnostic: C/night/view2 remains baseline; glazing_candidate.png and glazing_recheck.png show shared 64×64 periodic emission mask and restored baseline, glazing_mask.png records exact texture, glazing-ab.png and layer-metrics.json record comparison and hashes. All use the same camera/light/exposure; no claim of real interior depth, runtime change, or D/E implementation.
