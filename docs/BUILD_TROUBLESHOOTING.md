# Журнал проблем сборки и CI

Исходная запись: 2026-11-29. Историческая ветка: `feature/city-preview`, [PR #1](https://github.com/HakHakopyan/gotham-living-city/pull/1).
Цель: воспроизводимая сборка подписанного ARM64 debug APK для Nothing Phone (3).
Это хронологический журнал инженерных решений, а не утверждение о готовности приложения. Актуальный статус и следующие проверки: [CURRENT_STATE](CURRENT_STATE.md). Старые ошибки и исправления сохраняются как история.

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

## 19. Run 80 — isolated Blender script resolves into checkout

- 29.11.2026 UTC: [#80 artwork job 141489792551](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46308668088/job/141489792551), head `830c615a5aa96649d40f9011bcd63d5f57f376e4`, checkout `62362e90e71d26876c80f3c6bdfa11b6241d54b7`. SDK #19, Godot #129, Lighting #15 passed. Both processes started, but all nine Saved paths were under /home/runner/work/gotham-living-city/gotham-living-city/build/artwork rather than the staged roots. Exact terminal errors: `task lab_blender: lstat /tmp/gotham-blender-2104657539/source/assets/generated/material_lab: no such file or directory`; `task hero_blender: lstat /tmp/gotham-blender-2452180338/source/assets/generated/old_01.glb: no such file or directory`. APK skipped. [Failed journal 15328863020](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46308668088/artifacts/15328863020) downloaded; ZIP SHA-256 8bcc7760ee304828929eafb6ae26978fd4e1da95f868f5856cf5c6340dc72332 matches Actions, CRC OK, BLOCKED, both tasks FAIL, materials/preflight PASS, no validation/package. No approved outputs.
- Confirmed: Blender wrote to parent checkout despite staged cwd; staged files absent. Likely cause: relative --python combined with inherited PWD (specific Blender resolution mechanism not yet proven). Existing Go callback fixtures did not exercise the subprocess invocation. Fix: Core 0.1.7 resolves the exact regular staged script with workspaceFile, passes its absolute path to --python, and explicitly sets PWD to the absolute stage directory. Add actual pipelineTasks subprocess fixture with fake Blender rejecting relative/parent script, checking cwd/PWD/threads and publishing all expected outputs for both modes. Keep all existing isolation, hash and validation gates; no changed domain sources. Fix based on 830c615a5aa96649d40f9011bcd63d5f57f376e4, PR #13; exact fix commit and SDK/real Blender verification PENDING. No reusable artifact or acceleration claimed.

- Verification addendum: fix commit `cb812b2105077426c003ed33e0b3fd22cb92dc86`, [#81](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46315091652) attempts 1/2 success, SDK #20 Linux/macOS race/vet success, real repeat APK/13 hashes/PNG verified; see STAGE_VALIDATION. Original #80 isolation failure resolved; speedup not established. Serial default decision recorded separately in CI_OPTIMIZATION.

### 30.11.2026 — World Definition seventh component regression
SDK run 46447683012 job 141949369545 and integration run 46447683076 job 141949369974: both failed in component verification tests, `test_actual_lock: AssertionError: 7 != 6`. Confirmed obsolete hardcoded count after registering seventh owner. Fix compare exact resolved and canonical lock ID sets, preserving independent REQUIRED check in verifier. The expected negative isolation fixture logs an import error, not the outer failure. Core and Definition publication workflows succeeded. Base 4ee42b8b835344842fbb8df3110429f4e188a23a; verification pending.

### AC02-AB — push workflow YAML rejected (30.11.2026)
[Run 46465729208](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46465729208), HEAD 694c9934f0f38e7a0f123befa6df9cdb7edbdd55, failure before scheduling any jobs. Job list empty; workflow logs endpoint 404, server validation annotation not accessible. Local PyYAML reproduces ScannerError "mapping values are not allowed here" on the exact plain-scalar marker expression containing "CI: run AC02 controlled benchmark". Folded YAML block scalar parses correctly. Convert all three marker predicates to folded scalars; no permission, validation or task changes. New controlled run pending after current PR checks finish. No benchmark sample from rejected run.

### DOC-05 — Go API scanner compile failure (30.11.2026)
[SDK run 46498687192](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46498687192), job 142130417904, HEAD 1d343b894b25ead9c94e8b166c92f16d5d25681a. `scan_go_api.go:56:86: n.Name.Name undefined (type string has no field or method Name)`. Confirmed exported value AST identifier is already a string at `n.Name`. Correct expression and add regression that executes actual Go helper with exported const/var/type/method/function, not only mocked fingerprints. Local equivalent corrected scanner smoke passed on Go 1.23.2; exact CI validation pending. No bypass or contract baseline change.

### Current CI fixture failure (30.11.2026)
30.11.2026 — CI-only repair on 1d2105d745d23ffde508094343f205b3d15b9b9f. SDK 46502083025 job 142142480090 and Component packages 46502072952 jobs 142142446234/142142446743/142142447096 failed TestRegistryPartialReuse at node_registry_test.go:24: "broken remote closure not quarantined recipe key mismatch". Cause in test: shallow copy of Recipe with slice Edges aliases original plan, so changing parent transform invalidates original key before the closure assertion. Copy edge slice before mutation and assert original key unchanged. No production compiler/cache/runtime change. CP04 job 142142446840 failed in select_ci_profile.sh with exit 1, underlying stdout suppressed by check_output; precise cause not established, expose child stdout/stderr and retain failure artifacts on failure, no gate relaxation. Expected hidden_dependency negative test output is not the top-level failed step. Godot 46502082908, Lighting 46502082930, integration 46502082744 PASS; previous all-green ordinary integration 46500309636 at 9a46f8393b5c4a385e36fece331784aacf2f97a9. New tests and clean repeat PENDING. Core 0.1.25, core.grac 0.1.7, core.sdk 0.1.13, exact changed test blob 9779b4fc49ce624bd2acb06b98bd9afb520d7c25.

### 01.12.2026 — SDK #107 World Lab import boundary
[SDK #107](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46512913509/job/142180723956), head 293ea035d52711eb88b929221bc1c2a66ff1b67c. Exact error: `undeclared component dependency render -> world_definition (world-definition/world-lab.json)` at tools/visual/capture_world_lab.gd:75. The diagnostic reads the fixture to record its SHA. Declare direct component and unit dependencies and update dependent versions; preserve validator. Verification pending fresh CI.

### 01.12.2026 — RQ01–03 producer #181
[Run 46526484756](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46526484756/job/142228906373), head 3c925acdcb7f3f8fea9a8ef3f2c95c8e45a12c05. Blender cache verification/extraction and pinned art input checks passed; same step then failed with `blender: command not found` (127). Provisioning appends to GITHUB_PATH, which is applied only to subsequent steps. Invoke the exact verified executable under RUNNER_TEMP after checking executable bit. No asset, lighting, renderer, or validation changes. No frames produced on failed run; next CI verification pending.

### 01.12.2026 — C09–C13/O1 closeout, fresh FULL repeat
PR13 base `97221fb3705e58b10371389895d663b484eec4da`: SDK 46526932085, Godot 46526931782, Lighting 46526931733 PASS; integration 46526931800 failed in existing RQ diagnostic (job 142232898955, step 41). Log shows missing PulseAudio/ALSA device and Godot ERR_CANT_OPEN, despite successful Vulkan Mobile initialization; existing strict error scan correctly fails. Select Dummy audio explicitly for this silent CI capture, not suppress errors; renderer, backend, hashes, frames and all validation remain unchanged. No art/runtime/source pin changes. Rebase prepared 8b0e812 closeout onto latest HEAD without reverting concurrent work. Exact trusted push marker runs existing fresh FULL twice, sequential independent runners, no prepared/task/generated reuse, no APK, no publisher. Each phase records actual checkout and SHA-256 inventories plus existing journals/artifacts. Historical C09–C13/O1 evidence remains valid for recorded SHAs; current FULL results pending. S01 REWORK, S02 blocked.

### 01.12.2026 — author performance #248 and SDK #131
[Godot #248](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46618656293) failed before any jobs were created; workflow annotations unavailable through connector. Likely invalid runner context in job-level env of author-draft; runner.temp belongs in step env. [SDK #131](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46618668423/job/142542320240) failed isolated materials workspace with exact error `Unexpected workspace file: tools/materials/__pycache__/author_bake_cache.cpython-312.pyc`. New subprocess test did not preserve parent's -B. Explicitly pass -B; do not relax isolation verifier. New CI verification pending. No measured Go speedup yet.

### AF05 workflow admission — 01.12.2026
[Run 46627736998](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46627736998) on ce74a632 completed failure before jobs (job list empty; exact GitHub parser diagnostic inaccessible via connector). Source review identified an unquoted YAML scalar with `CI: verify ...` in the new if expression as probable cause; use existing folded scalar convention. Also preserve exported OCIRegistry struct shape; strict restore uses a new PinnedOCIRegistry. No migration or validation bypass. Fix verification PENDING.

SDK [46627748290](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46627748290), job 142573845829, compatibility step explicitly failed `go:sdk/cmd/gotham/grac:type OCIRegistry`: `missing exact migration declaration`. Previous stable shape 21231a86... vs rejected 8d4303b2.... Exact reverse migration records the rollback of rejected intermediate head only, restoring legacy API; Core/GRAC/SDK versions raised to 0.2.0, downstream pins synchronized. Full compatibility checks retained. Verification PENDING.

AF05 [46628850726](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46628850726), job 142577724284: source checks, Go race/vet, family build and registry login succeeded; producer failed Python AssertionError after first registry-publish. Source inspection confirms native catalog is a leaf plus assembly (two nodes), not a single recipe as asserted. Consumer skipped. Fix producer report to include full published node keys, resolve all immutable pins, assert two built nodes and verify strict root reuse with complete closure. No registry success claim until independent restore. Verification PENDING.


### 2026-12-01 — Retired prepared package dependency

Run 46655406433 / job 142670573443 at 2938a6329da112e8b16ac913dd8a5fe803cdec22: `BLOCKED_ASSET old_01 prepared package key=ecc1c54fdf6fa338d391b13a49704a2a5dce1179b607fa06d3565bbfefc40fd5; explicit offline producer required`. Five other workflows passed. ADR-0055 replaces the dependency with a native producer and same-run independent Godot consumer; no regeneration of the retired building. Verification pending.

### 01.12.2026 — retired integration cleanup
[SDK run 46660818085](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46660818085): `pipeline_cli.go:21:21: undefined: os`. Removed obsolete CLI branch and retained explicit job/lighting/module commands with correct imports. Other compile-dependent workflows failed on the same candidate; verify fresh run. The old package route failure [46655406433](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46655406433) is addressed by deleting its producer/consumer contracts, not rebuilding rejected art. Verification pending.

### 02.12.2026 — v3.7 integration candidate, matching current asset recipes
At 1e76b2936032bb6cbed6f16296dec8b4f5f7e481: [prepared integration 46903606171](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46903606171) exact `district choice lacks pinned family passport: noir.storefront.entrance.authored@0.4.0`; family now entry 0.5.0/window 0.1.1, so align district choices to existing admitted candidates, keep existing passport and face-budget checks. [SDK 46903606216](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46903606216) integration-test discovery failed `ModuleNotFoundError: No module named 'numpy'`; install the same pinned Pillow 11.3.0/NumPy 2.2.6 as Godot art job in existing venv before test discovery. [Godot 46903606276](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46903606276) native entrance comparison REWORK: Python and Go raw same-input pixels matched exactly but native prepared albedo differed (clean mean delta 13.9658); workflow still used old appearance file while family used new. Align comparator, inspectors, review request and cache inputs to current family, retain exact decoded parity and actual frame gates. Lighting 46903606211 PASS. Local verified source archive 15616363131, exact SHA; component lock and preflight gate PASS, 22 affected Python tests PASS (local NumPy 2.3.5/Pillow 12.3.0, CI pins as above), six district variants, repeat all HIT and 18 identical output digests. Both current author-family roots built. Complete new CI and visual/device acceptance pending.

### 02.12.2026 — repair v3.7 unit inventory
[SDK 46905371847](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46905371847) on 9c3c916f9e1a93d504bc288b2b46ee5e7cde41f2: all 126 integration tests PASS, then exact error `incomplete unit file ownership`. Component lock had 15 files missing from submodule inventory (one contact test, 14 appearance definitions). Correct existing unit ownership, versions and dependency closure. Local actual static scan then identified undeclared NumPy (already pinned in CI) and the two-file portable cinematic snow dependency; explicitly pin the exact runtime effect and shader in runtime.project without admitting research/lab directories. No new module or production authorization. Verified local static imports: 67 Go, 17 Python, 39 Godot; zero errors; seven validator tests and component verifier PASS. Historical independence/compatibility gates still required in CI; source archive lacks Git history. Exact broken immediate unit baseline cannot pass moduleIdentities; one migration-only comparison uses last all-green valid inventory f2d1e429787d6a5478205eaff86b57e1f62f7b91 (SDK 46902161217), preserves ancestor and version validation, subsequent candidates use immediate parent. Prepared integration and Lighting already PASS on base; full new CI pending.

### 02.12.2026 — remove concrete package-builder defaults
[SDK 46910927028](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46910927028), exact `new concrete product dependencies; see definition_independence`: seven concrete content-path occurrences in street_runtime_bundle.py and synthetic test. Inject kit/layout/bindings/style/capture at composition boundary (CLI and existing CI); synthetic style path in test. No exclusions or baseline changes. Add deterministic bounded data-only ZIP for phone handoff in existing Godot job, after actual capture validations. Ten local tests passed. New complete SDK/CI pending.

### 02.12.2026 — transport packager invalidated visual preflight
All four CI routes at 0798024c failed before build with `stale preview: inputs changed` (SDK [46913857837](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46913857837), Godot 46913857742, Lighting 46913857586, prepared integration 46913857966). Downloaded source archive 15623022376; its recorded SHA-256 verified. Exact changed input is street_runtime_bundle.py only. Executed fresh existing Go/GRAC preview; 16/16 evidence hashes and composed mesh SHA identical to prior receipt; clay and slot sheets inspected. New receipt generated through review, verify and gate passed locally. Ten runtime-bundle tests PASS. No gate changed, no art acceptance or APK request. Fresh CI pending.

### 2026-12-02 — unit version closure after Noir presentation A/B
[SDK run 46951655545](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46951655545), job 143714349765, failed step Build current SDK and verify module contracts: `gotham: unit render.lighting changed without version bump`. Actual validator compares canonical source pins and direct dependency versions with the immediate parent, then requires affected parent bumps. Fix with the next illustrated-material increment: bump render.lighting and the changed materials.studio/world_definition.compiler plus their full downstream unit closure; update all direct dependencies and affected component versions, file ownership and verification inventory. Existing validator unchanged. Local Go module plan against reconstructed history containing the exact parent lock bytes reports compared and eight affected units; local component verification PASS. GitHub SDK revalidation pending.

### 2026-12-02 — stale surface pack pins
[Godot 46964811752](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46964811752), preview job 143762853872, step 20 `First fixed street — prepared Asset Factory and real Godot views`: `ValueError: stale surface pack recipe` at factory_world.py:320. Both layout pins still pointed to pre-painted recipe/producer. Recomputed SHA-256 from exact recovered source, updated both pins, regenerated exact fresh preflight (16/16 unchanged evidence), and bumped world_definition plus dependent units and owners without gate changes. Local actual factory build/verify, material and light field production, component/world definition and module plan checks PASS. New Godot CI and art inspection pending.

### 2026-12-03 — repeated quick material capture timeout
[Godot 46974276850, preview retry 143833990577](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46974276850/job/143833990577), step 21: exit 124 again. Actual retry artifact 15662985656 (SHA-256 ff3a67f116daa97a994932d5ee4a55b22d3cef5a3120a4e77c087c8411a9ebc1) contains all eight legacy quick PNGs and final metadata 22:31:34 UTC; timeout 22:34:39. Renderer/wrapper shutdown suspected, not established. Do not retry unchanged quick command or accept a timeout. Use the existing successful full-capture invocation for both sides, reusing current-run canonical illustrated output, legacy full baseline with isolated XDG directory, bounded timeout and trap restoring canonical outputs. Preserve all prior comparison checks and add full inventory/dimension checks. Local Bash syntax and synthetic comparison/restore tests PASS; Godot absent locally, new real CI must validate the changed route. No bypass or art acceptance.

## 07.12.2026 — atmospheric Mobile review composition boundary

- [SDK run 47811792785](https://github.com/HakHakopyan/gotham-living-city/actions/runs/47811792785), job 146603802055 step 8: static architecture import boundaries failed on four new concrete product path literals in the atmospheric review shell adapter, compared to original and previous snapshots.
- Root cause: selected Definition/style and staged data location were embedded in reusable shell source rather than passed by product composition. Actual Godot run 47811792839 step 25 succeeded independently.
- Repair: explicit required composition arguments from existing Godot workflow YAML; preserve strict renderer/ZIP/receipt checks, no ratchet change or exemption. Candidate shell syntax, 10 bad argument tests and positive relocated provenance replay + 11 rejection cases passed locally. [Evidence and scope](examples/atmospheric-weather-review/README.md#actual-mobilevulkan-diagnostic-and-composition-repair--07-december-2026). Fresh full SDK and Godot CI pending. No new art or APK.

### 26.12.2026 — Lighting Studio reference unavailable

[Run 51858806956](https://github.com/HakHakopyan/gotham-living-city/actions/runs/51858806956), jobs 160328816891/160328816937/160328816950: download of gotham-runtime-assets failed for all three profiles. The locked source run 46271297917 lists zero artifacts; retention or removal left no accessible inputs. Added a pre-matrix exact artifact identity and availability check, preserving downstream byte verification. [Recovery](LIGHTING_STUDIO.md#reference-recovery) requires real reference inputs; new workflow run and actual calibration remain pending.
