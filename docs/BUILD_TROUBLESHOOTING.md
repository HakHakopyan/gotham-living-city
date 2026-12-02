# Журнал проблем сборки Android APK

Дата: 2026-11-29. Ветка: `feature/city-preview`, [PR #1](https://github.com/HakHakopyan/gotham-living-city/pull/1).
Цель: воспроизводимая сборка подписанного ARM64 debug APK для Nothing Phone (3).
Это журнал инженерных решений, а не утверждение о готовности приложения.

## 1. sdkmanager: command not found

- [Сборка №6](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46240405361).
- Ошибка: `sdkmanager: command not found`, exit code 127.
- Причина: на образе ubuntu-latest (Ubuntu 26.04 в журнале) утилита не была доступна в PATH.
- Решение: закрепили runner на ubuntu-24.04, добавили android-actions/setup-android@v3, оставили явную установку SDK platform-tools, android-35 и build-tools 35.0.0.
- Коммит: [2e184ef](https://github.com/HakHakopyan/gotham-living-city/commit/2e184ef36556474809c0f2a7b108bde3f4807219).
- Проверка: sdkmanager стал доступен на следующем запуске. Полностью этап SDK прошёл в сборке №10 после исправления №2.

## 2. Устаревший пакет Android SDK tools

- [Сборка №8](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46240543896).
- Ошибка: `Warning: Failed to find package 'tools'`; setup-android завершился с кодом 1.
- Причина: action пытался установить устаревший пакет tools через sdkmanager.
- Решение: явно задали packages вместо набора по умолчанию:

```yaml
- uses: android-actions/setup-android@v3
  with:
    packages: "platform-tools platforms;android-35 build-tools;35.0.0"
```

- Коммит: [ab439f0](https://github.com/HakHakopyan/gotham-living-city/commit/ab439f01d7ec67567e875cecc449094b996e030c).
- Проверка: **подтверждено** — в сборке №10 setup-android, установка SDK, шаблоны, подпись (подготовка ключа) и тесты прошли.

## 3. Godot не экспортирует Android preset

- [Сборка №10](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46240652573).
- Ошибка: `Cannot export project with preset "Android" due to configuration errors`; подробного объяснения в журнале нет.
- Рабочая гипотеза: отсутствует включение импорта мобильных сжатых текстур ETC2/ASTC.
- Решение: добавили в project.godot:

```ini
[rendering]
textures/vram_compression/import_etc2_astc=true
```

- Коммит: [f5d69d1](https://github.com/HakHakopyan/gotham-living-city/commit/f5d69d12fbcb31c81e2e48ce42789381deccf6f1).
- Проверка: **экспорт после изменения подтверждён** — в сборке №12 Godot создал, выровнял и подписал APK. Точный первопричинный диагноз остаётся гипотезой, поскольку исходный лог не уточнял ошибку конфигурации.

## 4. Отсутствует иконка приложения

- [Сборка №12](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46241653880).
- Ошибка: `No project icon specified. Please specify one in the Project Settings under Application -> Config -> Icon`.
- Godot фактически создал и подписал APK, но строгая проверка журнала на ERROR остановила pipeline до публикации артефакта. Внешняя проверка apksigner из workflow не успела выполниться.
- Решение: добавили оригинальную SVG-иконку assets/app_icon.svg и свойство `config/icon="res://assets/app_icon.svg"` в секции [application] файла project.godot.
- Коммиты: [ff14638](https://github.com/HakHakopyan/gotham-living-city/commit/ff1463812f7d4ad604563a1feb1bea5eb09ac7f5), [1645149](https://github.com/HakHakopyan/gotham-living-city/commit/164514991f105a0a5a26bf10e8aa92b2f716a62f).
- Проверка: Godot checks №19 успешно завершён; [Android preview APK №15](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46246811156) на момент записи выполнялся, артефакта ещё не было. Окончательная проверка исправления ожидается.

## 5. Дополнительные меры воспроизводимости

Это профилактические изменения, не отдельные подтверждённые сбои.

- Godot 4.4.1-stable и Java 17; шаблоны экспорта той же версии. Имя каталога Godot: 4.4.1.stable (точка вместо дефиса).
- Временный debug keystore создаётся заново; существующий файл удаляется на CI runner. Никаких ключей в публичном репозитории.
- ARM64-only debug APK, обычное приложение, не системные живые обои.
- Не отключать проверку ERROR ради зелёной сборки; устранять причины.
- После экспорта обязательны test -s, apksigner verify, aapt dump badging, SHA-256 и upload-artifact. Артефакт gotham-preview-arm64 содержит APK и SHA256SUMS.txt; срок хранения 14 дней.
- [250a377](https://github.com/HakHakopyan/gotham-living-city/commit/250a377c645ed27b91ca9d9ee07740783111a12c) — корректировка каталога шаблонов и подготовки debug key.
- В логах встречались предупреждения об устаревших Actions на Node 20 и отказ подключения к локальному adb daemon. Они не установлены как причина провала сборки №12; наблюдать при последующих запусках.
- Новый debug key в каждом запуске означает, что APK из другой сборки обычно нельзя установить поверх предыдущего. Для тестовых версий потребуется удаление старого приложения (с потерей локальных данных) либо позднее стабильный ключ в GitHub Secrets. Не публиковать закрытый ключ.

## 6. Проверка после каждого исправления

1. Получить статус GitHub Actions для нового commit SHA.
2. Если failure — открыть failed job и найти первую значимую ошибку; записать ссылку, точное сообщение и причину отдельно от гипотезы.
3. Исправить только необходимое; сохранить commit SHA и проверить следующий запуск.
4. При success проверить наличие неистёкшего артефакта, подпись и архитектуру; затем установить на Nothing Phone (3).
5. На телефоне проверить запуск, отображение сцены, движение камеры, переключение освещения и нагрев. Успешный CI не доказывает работоспособность на устройстве или экономичность живых обоев.

## Текущие файлы

- [.github/workflows/android-preview.yml](../.github/workflows/android-preview.yml)
- [.github/workflows/godot-checks.yml](../.github/workflows/godot-checks.yml)
- [project.godot](../project.godot)
- [export_presets.cfg](../export_presets.cfg)
- [assets/app_icon.svg](../assets/app_icon.svg)
- [Инструкция по preview](preview.md)

При новых сбоях дополнять этот файл, не удаляя историю и отмечая, какие решения проверены.

## 7. Проверка AndroidManifest.xml после успешного подписания

- [Сборка №15](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46246811156) и [№17](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46246969506).
- Исправление иконки подтверждено: экспорт завершился без прежней ошибки, тесты Failures: 0, apksigner verify прошёл (v1/v2/v3). Публикация не выполнена.
- Новая ошибка aapt dump badging: `AndroidManifest.xml:0: error: failed to read attribute 'android:required': attribute is not an integer value`.
- Причина: валидатор не может прочитать тип атрибута android:required. Пока не установлено, является ли это дефектом бинарного манифеста или несовместимостью инструмента. Нельзя считать APK готовым к установке лишь на основании подписи.
- Следующий шаг: исследовать бинарный манифест через aapt2 dump xmltree и сравнить с исходным шаблоном, затем при необходимости перейти на Gradle export (https://docs.godotengine.org/en/stable/tutorials/export/android_gradle_build.html), чтобы манифест компилировался стандартным Android toolchain. Сохранить строгую проверку манифеста, подписи и архитектуры. Gradle также пригодится для WallpaperService и нативных интеграций.
- Статус: открыто, исправление ещё не реализовано и не проверено. APK не опубликован.

## 8. Переход на Gradle для проверки манифеста

- Выбран стандартный Gradle export Godot 4.4.1 вместо модификации готового бинарного APK. Это изменение архитектуры сборки, а не подтверждённое устранение причины ошибки из раздела 7.
- В export_presets.cfg включён gradle_build/use_gradle_build=true ([89d0df7](https://github.com/HakHakopyan/gotham-living-city/commit/89d0df7ad74b2005d8d9835a7a8ad4e51b1e0d36)).
- CI распаковывает android_source.zip из шаблона соответствующей версии, создаёт android/.build_version и android/build/.gdignore, устанавливает SDK 34 и 35. Проверки подписи и aapt сохранены; добавлены aapt2 dump xmltree, aapt2 dump badging, проверка имени пакета и ARM64, проверка ZIP, публикация отчётов о манифесте вместе с APK. [51ed4a0](https://github.com/HakHakopyan/gotham-living-city/commit/51ed4a0864397e568c7a9e9e46d02ae782d54eaf).
- В AGENTS.md добавлено обязательное ведение журнала ошибок ([203cfb7](https://github.com/HakHakopyan/gotham-living-city/commit/203cfb79add0cf0706f92ec7be22dfe9583b0658)).
- Справка: https://docs.godotengine.org/en/4.4/tutorials/export/android_gradle_build.html
- Статус: изменения отправлены; успешная сборка Gradle и установка APK на телефон ещё не подтверждены.

## 9. Успешная сборка Gradle — 29.11.2026

- [Android preview APK №26](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46247412964), проверенный commit b05d9f73be3ab91b31133b62fe98362b958ca0bc.
- Godot checks №30: success. Android import/test: Failures: 0. APK export, apksigner verify (v2, один подписант), aapt2 xmltree/badging и aapt badging, проверка ZIP и загрузка артефакта: success. Прежняя ошибка android:required больше не воспроизводится в Gradle pipeline. Точная первопричина бинарного экспорта не установлена.
- Package org.livingcity.preview, version 0.1.0-preview (1), min SDK 24, target SDK 34, native-code arm64-v8a, launchable activity com.godot.game.GodotApp.
- [Артефакт gotham-preview-arm64](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46247412964/artifacts/15304611623), ZIP 28150818 bytes, срок хранения до 13.12.2026. Содержит APK, SHA256SUMS.txt и два отчёта манифеста. SHA-256 ZIP: f8a2427285ddd03aebc74e5a82f20286e6bc0f21346e6f532a487c716e9093e9.
- Статус: исправление и публикация подтверждены CI; тестирование на реальном Nothing Phone (3) остаётся отдельной задачей. Prod не изменён.

## 10. Blender binary download HTTP 403

- [Pipeline run 48](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46255682020): system dependencies installed, then curl returned HTTP 403 downloading Blender 4.2.9 from download.blender.org (exit 22). No Blender render or APK produced.
- Proposed fix: try published Blender mirrors as alternate distribution endpoints, still requiring the SHA-256 manifest and a successful strict checksum comparison before extracting. No checksum bypass. Actual network availability remains to be verified.
- Official mirrors: https://projects.blender.org/infrastructure/mirror/wiki

- Коммит зеркал: [4b4c563](https://github.com/HakHakopyan/gotham-living-city/commit/4b4c5635362314b712e2dc1538b6ebf0f0fd4db2). Проверка подтверждена в [запуске №49](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46255818839): artwork success, оба архива опубликованы; повторная проверка хешей на Android job прошла.

## 11. Godot 4.4.1: сбой создания превью при headless импорте GLB

- 29.11.2026, [запуск №49, job apk](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46255818839/job/141324422405), шаг Import and test. Точное сообщение: `ERROR: Parameter "t" is null.` at `texture_2d_get (servers/rendering/dummy/storage/texture_storage.h:107)` во время Saving сцены old_01.glb. Строгий grep ERROR остановил job с exit code 1 до тестов и экспорта. Подпись и AndroidManifest в этом запуске ещё не проверены.
- GLB прошёл обе проверки: 17 604 треугольника, 35 208 вершин, 7 примитивов, 6 встроенных изображений, 5 754 612 байт. Архивы [Blender review](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46255818839/artifacts/15308330294) и [runtime](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46255818839/artifacts/15307722438) существуют, но APK нет.
- Диагноз: точное совпадение с известной регрессией Godot 4.4.1 [#108994](https://github.com/godotengine/godot/issues/108994), где dummy renderer при импорте 3D-сцены не может получить изображение viewport для миниатюры. Исправлена upstream в 4.5. Проблема не указывает на повреждение GLB; окончательное подтверждение после повторного CI.
- Исправление [cd08791](https://github.com/HakHakopyan/gotham-living-city/commit/cd08791f7fe91bfa4bf6cc3bb1fbc4614a4c72a3): установить Xvfb/Mesa и выполнить импорт редактором с настоящим программным OpenGL renderer (X11, gl_compatibility, Dummy audio). Это флаг только для импорта в CI, не изменение мобильного рендерера проекта. Headless тесты, экспорт, строгие проверки ERROR, хешей, геометрии, подписи и манифеста сохранены без исключений. Версию Godot и шаблонов не меняли.
- Статус исправления: отправлено; ожидается подтверждение повторным CI.

## 12. Software renderer: missing VK_KHR_surface during GLB import

- [Run 51](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46256996192/job/141331074078): Blender artwork and exact asset handoff succeeded (17,604 triangles, 35,208 vertices, 7 primitives, 6 embedded images, GLB 5,754,612 bytes). Godot import using Xvfb and OpenGL failed with `ERROR: Required extension VK_KHR_surface not found.` and `Condition "err != OK" is true. Returning: err`. Import log shows texture compression setup before repeated Vulkan initialization errors. APK export was skipped.
- Diagnosis: a functional software OpenGL context does not guarantee Vulkan availability; Godot may initialize Vulkan for texture compression. Missing Vulkan extension is confirmed; exact driver configuration cause remains a hypothesis.
- Fix [6a0b7e0](https://github.com/HakHakopyan/gotham-living-city/commit/6a0b7e0682b6d0122ec61f6592c8d30627e5337a): install Mesa Vulkan drivers and loader, select lavapipe ICD explicitly, validate VK_KHR_surface and software device with vulkaninfo under Xvfb, use Mobile/Vulkan for editor import. Preserve strict error checks, Godot 4.4.1 and Android rendering settings. No APK readiness or device performance claim until verified.
- Status: fix committed; CI verification pending.

## 13. Godot 4.4.1 render-thread shutdown error after GLB import

- [Run 53, apk job](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46258571804/job/141333277678): artwork, resource hashes and Vulkan validation passed. Editor recognized Vulkan 1.4.318 Mobile on llvmpipe. GLB texture imports ran, then `ERROR: This function (finalize) can only be called from the render thread.` at `rendering_device.cpp:7094`, followed by leaked ObjectDB warning. Strict log check failed, no APK.
- The missing Vulkan driver problem from section 12 no longer reproduced. Render-thread finalization is a different failure; exact cause not established.
- Change: migrate experimental branch only to pinned Godot 4.5.1 and matching Android templates/editor settings; upstream GH-109116 fixes the original headless GLB preview regression. Return to headless import with safe render-thread mode; keep software Vulkan available for texture compression. No log filters relaxed. Commits d284a477, 582ca113, d215d3c, c2e0b565. This is a proposed remedy, not a confirmed fix for the finalize error.
- Status: CI verification pending; no APK readiness claim.

## 14. Successful Blender pipeline and APK naming convention

- [Run 56](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46258978816) succeeded after migration to Godot 4.5.1; artwork and APK jobs passed, and the APK archive was published. The previous finalize error did not reproduce. Phone validation remains separate.
- User requirement: every future published APK must include the Android version, GitHub workflow run number and rerun attempt in its filename. Example: `gotham-v0.5.0-art-pipeline-build57-r1.apk`. The checksum report must reference that exact filename. Existing artifacts are unchanged. This naming change is not an Android versionCode increment or a package-ID change.
- Enforce in CI, document in AGENTS.md; verification of the new naming convention is pending the next run.

## 15. Run 68 — locked material source download timeout

- [Run 68 / artwork job](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46281209045/job/141403566188): component contract and SDK checks succeeded; the materials task failed before Blender. Exact error: `curl: (28) Failed to connect to ambientcg.com port 443 after 136145 ms: Couldn't connect to server`; all four attempts timed out, followed by `subprocess.CalledProcessError ... returned non-zero exit status 28`. APK skipped. Confirmed connection failure, not a demonstrated defect in architecture or material bytes; reason for network failure unknown.
- Fix: reuse only nine pinned original CC0 JPEGs and their original provenance from reviewed run 65 runtime artifact 15314148192 in an isolated seed directory. Verify every SHA-256, expected source URL/license and provenance before copying. If artifact retrieval is unavailable, use normal network acquisition; if a retrieved seed is corrupt, fail closed. Explicitly declare seed files as material task inputs. Regenerate derived materials, Blender GLBs, PNGs, Godot results and APK from scratch. No relaxation of integrity, geometry or Android checks.
- New tests cover accepted seed, corruption, missing file and wrong license. This temporary source seed expires with Actions retention; durable approved source storage remains a follow-up. Verification pending on new central HEAD; do not claim a working APK yet.

## 16. Lighting Studio run 5 — typed Array assignment aborts sweep

- [Run 5, job 141408222221](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46282660677/job/141408222221): actual Vulkan Mobile renderer started, then `SCRIPT ERROR: Trying to assign an array of type "Array" to a variable of type "Array[String]".` at capture_lighting_sweep.gd:99. SceneTree did not quit after error and job was cancelled at timeout. This explains the hang in this run; do not assume earlier cancellations have the same cause without logs.
- Fix: initialize typed modes and factors explicitly and use Array.assign() to populate them in both sweep and actual-candidate paths; no lighting settings or quality criteria changed. Pin render revision and dependent compatibility versions. Preserve source seed, asset checks and actual PNG comparison.
- Run 70 artwork successfully verified all nine source maps and rebuilt GLB: 43,616 triangles, 79,392 vertices, 7,429,780 bytes; SHA-256 e9cdfb947ef7f27464c128e0b4d79e55d8a2b7b7ad56b8b6eb6927a78358b8be. APK job still running at time of preparing this fix. Do not cancel active full build; apply prepared commit after it completes. Fix CI/actual candidate verification pending.

## 17. Run 70 — editor import scans offline evidence, job times out

- [Run 70 / APK job 141409241424](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46282660720/job/141409241424): confirmed handoff PASS. `RUN engine_import` at 16:17:13 UTC, then editor scan lists `build/artwork/old_01.blend`, duplicate `old_01.glb`, and offline PNGs; scan ends at 16:17:16 UTC. No further output before `The operation was canceled.` at 16:46:07 UTC (30-minute job limit). [Engine journal](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46282660720/artifacts/15320012946) confirms engine_import RUNNING, no engine tests or Android export. No APK published. Reason for editor stall not conclusively proven; attempting to import offline .blend without Blender on the Android runner and redundant artwork is the leading hypothesis. Git .gitignore does not exclude Godot imports.
- Fix: Core owns workspace initialization for import. Before either engine or lighting editor import, safely create `build/.gdignore` (reject symlinks/non-regular marker). Preserve all offline evidence and runtime assets under assets/generated and assets/pbr_downloaded. Capture scripts write/read build via filesystem paths, not ResourceLoader. The same import adapter is used for engine/review/lighting. No validation, import of actual runtime GLB/PBR, signature, or visual requirement removed. Regression test checks idempotence, preservation of files, runtime assets not excluded, symlink rejection. CI and actual import verification pending.
- Run 70 artwork artifact verified: source merge commit 8697d53c4ea4a3fd7e8025c38c34f2ddf913af0e (PR head 7d004ca5ffc6f70e1cf86e48c10e2722c6301756); GLB 43,616 tris, 79,392 verts, 7,429,780 bytes, SHA-256 e9cdfb947ef7f27464c128e0b4d79e55d8a2b7b7ad56b8b6eb6927a78358b8be. Retain as partial baseline, not a successful integrated APK.

## 18. SDK #13 — macOS checksum CLI incompatibility in provisioning regression test

- [SDK #13, macos-15 job 141461149840](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46299578859/job/141461149840), HEAD `ad484172dfce296628a9a67ab238fffe8442e8f5`: Verify component contract failed; component lock verification succeeded, then `test_parallel_success_and_fallback` returned 1 instead of 0, stderr `usage: sha256sum [-bctwz] [files ...]` repeated for mirror attempts, 11 tests / 1 failure. Ubuntu SDK matrix job 141461149634 cancelled; likely matrix fail-fast, no Linux failure inferred. Linux artwork job completed and checksum verified. Cause confirmed: command existed on macOS but did not support GNU --strict.
- Fix in C02 toolchain cache change: platform-independent Python hashlib verification of exact pinned vendor digest and size on every use, replacing platform-specific CLI. Fixture tests use real digest checks, no suppression or platform skip for checksum; 13 local provisioning tests PASS, macOS repeat and real vendor archive validation pending. Existing fallback, negative tests and fail-closed archive integrity retained. New central files only; component lock unchanged. Current full #74 not interrupted; apply only when current CI has finished.


## 30.11.2026 — PR #14: нет новых pull_request runs (не failure job)
- HEAD f7713ce0f37da10a1da52836b0dcc83b1ea49c4d; [PR #14](https://github.com/HakHakopyan/gotham-living-city/pull/14). GitHub REST: mergeable=false, mergeable_state=dirty, merge_commit_sha=null. На HEAD нет зарегистрированных workflow runs, active/queued=0; failed job log отсутствует. Гипотеза: конфликт блокирует создание merge checkout для pull_request triggers.
- Минимальное исправление: scoped push на feature/s01-cinematic-facade для уже существующих четырёх workflows, родитель 3ed7b11b04aa4f143ce4d5fe7e3f007ba41c95af. Без изменений jobs, кешей, подписей, валидаторов и чужих веток. Проверка: PENDING, actual push run, source SHA, реальные артефакты и чистый повтор. PR merge conflict остается отдельным блокером интеграции.

### 30.11.2026 — N02 #84 / diagnostic clay close-up rejected

- [Run #84, APK job 141548217273](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46326716299/job/141548217273), exact push SHA `d12f981a7cec43a8584018b71f1547a1da1d02a3`. Artwork PASS, engine handoff/import/tests/lab/capture PASS; hero_compare first validated 12 day/night Blender/Godot frames, then check_layers.py:52 failed with `AssertionError: Flat frame: a_geometry_2.png`; process exit 1. Engine journal 15336745624 confirms BLOCKED. No export/APK. SDK #23, Godot #133 and Lighting #19 passed.
- Confirmed: existing non-flat frame gate is doing its job. Precise cause remains unproven because success-only upload discarded the failed Godot PNGs; cannot claim those frames were inspected. Actual #82 A/B/C sheet shows poorly readable shadow-side clay geometry; actual #84 Blender day/night shows recesses still present. Hypothesis: single-sided neutral light plus ambient insufficient to show relief reliably, not a missing GLB or reason to relax threshold.
- Fix experiment: Render 0.1.8 uses lower neutral ambient (0.25), key 0.9 and opposing white shadowed rim 0.45 for BOTH A/B only, records rim_shadow in metadata; existing C rig, all camera positions, geometry/materials and all thresholds unchanged. Quality 0.1.4 adds flat close-up negative fixture with valid SHA, no validator edits. Local exact check_layers blob 2b51b74f6adde236037dd94e606f1eedc05ffeaf and test blob abeab3f6964c7fb447942a1d8e4e37778524e2b5: 7/7 PASS. No local Godot available; real correction remains PENDING. Separate failure-only PNG upload named gotham-godot-failed-review retains rejected evidence without making it accepted or allowing APK export. No cache or CI optimization changes. Base `d12f981a7cec43a8584018b71f1547a1da1d02a3`, PR #14; next commit is the fix, full fresh CI/repeat required.

### 30.11.2026 — #85 / actual clay evidence and directional-light isolation

- [#85 APK job 141566257164](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46332544464/job/141566257164), push SHA `dfba67a41b9239e30ce57d10c13950bb1b214273`. Artwork PASS; engine capture PASS; check_layers.py:52 again rejected `AssertionError: Flat frame: a_geometry_2.png`. No APK/export. SDK #24, Godot #134, Lighting #20 success.
- Actual failure-only PNG artifact 15338069983 downloaded and inspected. A close-up luminance stddev 1.450 (range 107–116), compared with 22.333 in #82 repeat. A/B metadata identical, 12/12 frame hashes verified; C unexpectedly darker than #82 despite matching recorded C lighting and camera, same Godot/llvmpipe versions. Root cause not proven; suspect second shadowed directional light or state carryover, not missing geometry. N02 GLB matches #84 exactly. Do not weaken threshold >3.
- Bounded fix: Render 0.1.9, capture C first, retain only the original primary shadowed directional light, neutral A/B use one key plus the existing positional fill moved near facade (white, range 36 m, energy 7) and unshadowed rim. No change to C settings, cameras, material/catalog, GLB or validators; all 12 actual frames still required. Avoid repeated unsupported shadow-rig changes. Source review confirms C is captured before neutral modifications; local Godot unavailable, real effect pending. Base `dfba67a41b9239e30ce57d10c13950bb1b214273`, PR #14. Compare A stddev/relief and C actual frames with #85 and #82, then clean repeat if success.

### 30.11.2026 — N04a: Godot #148 / Android #99, floating-point test precision
- [Godot #148](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46358911993), job 141651040452; [Blender to Android #99](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46358911996), APK job 141650489550. Both use e29dd3ffde5a6786f604300db262afa0e456807c. Logs show exactly one regression assertion: `ERROR: rain does not invent metallic stone`, `tests/preview_checks.gd:82`. Godot import and Blender artwork succeed; APK workflow fails at engine_tests, before capture/export. No new dry/wet PNG or APK from this run. Other jobs: SDK #38 and Lighting #34 success.
- Diagnosis: test compares `StandardMaterial3D.metallic` with `0.6` via exact `==`; floating-point representation/precision is the most probable reason. Logs do not print the actual value, so this is not independently measured. Changed only the regression test: approximate nominal and pre/post wetness metallic comparisons, still require stone≈0 and bronze≈0.6; compare full-wet roughness against 0.55/0.27 with approximate equality as well. Preserves wetness algorithm and all visual/technical gates; do not bypass the test. Quality snapshot 0.1.9, dependent core version 0.1.11 with pins. Verification: PENDING fresh CI, clean repeat, new actual material comparison images.


### 30.11.2026 — #110 attempt 2 / Maven Central rate limit during export

- [#110 r2 APK job 141743082343](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46378280648/job/141743082343), exact source `9ebe21a761c56e1fcd983e8de3c2fea5f17aa78c`. Artwork, engine import/tests, capture and evidence completed. `Export signed debug APK` failed: `Could not GET 'https://repo.maven.apache.org/maven2/com/google/code/findbugs/jsr305/3.0.2/jsr305-3.0.2.pom'. Received status code 429 from server: Too Many Requests`; Gradle reports 15 more failures with identical causes and exit 1. No r2 APK/signature/ABI verification possible. Confirmed external dependency resolution error; no evidence of an art or Gradle configuration regression. Do not alter dependency versions, mirrors, CI checks or cache for this transient failure. The pending R2R03 art candidate is allowed to proceed with a fresh full run; #110 r2 is not a successful repeat, and new exact-SHA full pass plus clean repeat remain required. If 429 recurs, retry the same SHA after service recovery. Source fix: none (external rate limit); documentation only in next art commit.

### 30.11.2026 — #113 APK export, Maven rate limiting
[Run #113](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46403021504), SHA c2d583b85856c9411dcb7d5ed0cef9e9cab59649, [apk job](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46403021504/job/141797993434), step Export signed debug APK. Actual log: `Could not GET 'https://repo.maven.apache.org/maven2/com/google/dagger/dagger/2.28.3/dagger-2.28.3.pom'. Received status code 429 from server: Too Many Requests`; multiple other Maven POM requests also 429; `BUILD FAILED in 3m 46s`, `ERROR: Project export for preset "Android" failed.` exit 1. Confirmed upstream HTTP rate limiting, no proof of project defect. Art and engine evidence passed; APK not produced. No dependency/workflow workaround or gate change. Next fresh CI/retry after rate limit; exact SHA repeat remains pending.

### 30.11.2026 — #118 APK export / upstream HTTP 429
[Run #118](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46414101156), SHA 51031f26470a8c672ed70530af44d81570d9c144, [APK job 141835249506](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46414101156/job/141835249506), step Export signed debug APK. Actual log: `Could not GET 'https://repo.maven.apache.org/maven2/commons-codec/commons-codec/1.10/commons-codec-1.10.pom'. Received status code 429 from server: Too Many Requests`; 15 more failures with identical causes; `BUILD FAILED in 3m 47s`; `ERROR: Project export for preset "Android" failed.` Artwork succeeded and Godot evidence uploaded; no APK from this attempt. Confirmed upstream rate limiting; no source fix indicated. No workflow/dependency/gate changes. Fresh exact-SHA full pass and clean repeat remain pending.

### 30.11.2026 — #62 SDK macOS cancelled, no failed step
[Run #62](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46434615857), SHA b084bf479a50cb321f169ba7495354b0bfd9335e, [job 141903137412](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46434615857/job/141903137412) cancelled, no failed step. GitHub job log fetch twice returned HTTP 404 BlobNotFound; exact failure cause not available, no source regression established. Linux SDK succeeded, #125 art/APK succeeded. Retry cancelled job at exact SHA, no test/CI/dependency change; clean repeat and full validation pending.


#62 follow-up: attempt 2 completed successfully at same SHA; no source or workflow modification needed. Cancellation cause remains unknown; do not infer a code regression. #125 attempt 2 both jobs success, evidence and APK repeat recorded in STAGE_VALIDATION.


### 01.12.2026 — SDK #105 macOS cancellation
[Run #105](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46503262029), SHA db7f0d5b408a0551f39270c81c9dee2adb257c10, [job 142146641761](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46503262029/job/142146641761) cancelled; no failed step. Actual job log fetch returned HTTP 404 BlobNotFound, so no exact compiler/test error or source regression established. Linux job and #173 pipeline passed. Requested rerun of cancelled job and separate artwork/downstream repeat at exact SHA, pending. No source/CI workaround or weakened gate.


### 01.12.2026 — #173 repeat, upstream Maven rate limiting
[Run #173 r2](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46503261929/attempts/2), exact SHA db7f0d5b408a0551f39270c81c9dee2adb257c10, [APK job 142222449772](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46503261929/job/142222449772). Artwork and engine evidence succeeded; Export signed debug APK failed: `Could not GET 'https://repo.maven.apache.org/maven2/org/bitbucket/b_c/jose4j/0.9.5/jose4j-0.9.5.pom'. Received status code 429 from server: Too Many Requests`, multiple dependencies likewise, `BUILD FAILED in 4m 2s`, exit 1. Confirmed upstream dependency rate limit, not a proven art/source failure. No APK from r2; do not claim clean full repeat. No dependency, CI, or gate change. Proceed with already prepared R2R11 diagnostic as prior transient-failure policy permits; new exact-SHA full pass and repeat required. SDK #105 attempt 2 success, cancellation resolved without source changes.


### 01.12.2026 — #221 r1, upstream Maven rate limiting
[Run](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46673661926), exact SHA 1b55d10d294456b90c0d5c17bac0b397c4fb27db, [APK job](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46673661926/job/142739651590). Exact error: `Could not GET 'https://repo.maven.apache.org/maven2/commons-codec/commons-codec/1.10/commons-codec-1.10.pom'. Received status code 429 from server: Too Many Requests`. Other Gradle dependencies also returned 429; BUILD FAILED in 3m 47s, Android export exit 1. Art and engine evidence passed, no APK. No source fix indicated; no dependency, cache, CI or gate change. Clean exact-SHA artwork/downstream repeat requested and accepted by API. Verification pending.


#221 follow-up: clean exact-SHA attempt 2 completed both artwork and APK successfully (142780550640 / 142787477391); actual APK checksum, CRC, ABI and CI signing step verified, see STAGE_VALIDATION. Re-read original failed job log: multiple Maven 429 responses including javawriter 2.5.0 and jsr305 3.0.2; BUILD FAILED in 3m 47s. No dependency or CI source fix needed, no gate changed. Initial attempt remains failed; no claim of two complete successful attempts.


### 02.12.2026 — #234 attempt 1 dependency availability / repeat
[#234 attempt 1 APK job](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46822563814/job/143262893717) at c98f2fe95609f541775fbdfe7953d457c9eef565, Export signed debug APK: exact log `Could not find com.google.errorprone:error_prone_annotations:2.3.1.` searched Google Maven, Maven Central, Gradle Plugin Portal and Sonatype snapshots; `BUILD FAILED in 10s`; `ERROR: Project export for preset "Android" failed.` Confirmed dependency resolution failed, underlying cause unknown, no source defect established. No dependency or gate change. [Attempt 2](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46822563814/attempts/2) exact SHA succeeded, APK job 143283667842; actual APK SHA/name/CRC/ABI and CI v2 signing log confirmed; all 16 integration evidence hashes verified. Attempt 1 remains failed; no claim of two complete successful APK exports.
