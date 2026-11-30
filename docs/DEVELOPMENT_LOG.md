# Журнал разработки Gotham

Краткий индекс этапов и существенных изменений. Не заменяет [регламент](DEVELOPMENT_STAGES.md), [доказательства](STAGE_VALIDATION.md), [CI-журнал](CI_OPTIMIZATION.md). Исторические записи восстановлены из имеющихся документов 29.11.2026; ID присвоены для навигации.

## Этапы

| ID | Цель | Состояние при подготовке журнала |
|---|---|---|
| S00 | Техническая база | Конвейер подтверждён, именование реализовано позднее; не объявлять полную приемку |
| S01 | Эталонное здание old_01 | REWORK, текущий этап |
| S02 | Эталонная улица | Заблокирован S01 |
| S03 | Город и рабочие живые обои | Не разрешён |
| S04 | Комплексная приемка на устройстве | Не разрешён |
| S05 | Масштабирование | Не разрешён |
| S06 | Симуляция | Не разрешён |
| S07 | Персонализация и релиз | Не разрешён |

## Хронология

| ID | Что и зачем | Решение / результат | Источник |
|---|---|---|---|
| S00-01 | Техническая база | Blender → GLB → Godot → APK; #56 success, art REWORK | [Валидация](STAGE_VALIDATION.md), [ADR-0001](adr/0001-stage-gates.md) |
| S01-01 | Улучшить фасад и геометрию | Модули и реальные проёмы, стабильные ID/габариты; приемка открыта | [Art](ART_PIPELINE.md), [валидация](STAGE_VALIDATION.md) |
| S01-02 | Устранить расхождения материалов и света | Единый каталог, карты, Material Lab и Lighting Studio | [Материалы](MATERIAL_LIBRARY.md), [ADR-0004](adr/0004-material-lighting.md) |
| S01-03 | Убрать дублирование исполнения | Go Core, DAG, файловые контракты, journals | [Core](PIPELINE_CORE.md), [ADR-0003](adr/0003-pipeline-core.md) |
| S01-04 | Версионировать ответственность | local_snapshot, шесть pin-групп и ICD; PR #13 | [ADR-0002](adr/0002-component-boundaries.md), [интеграция](COMPONENT_INTEGRATION.md) |
| S01-05 | Восстановить сборку | #68–70: сеть/импорт/типизация; #71 две технически успешные попытки, #72–74 APK проверены по журналу | [Ошибки](BUILD_TROUBLESHOOTING.md), [валидация](STAGE_VALIDATION.md) |
| S01-06 | Не ухудшать отдельные материалы ради среднего fit | Три профиля, индивидуальный guard, actual rerender; межсборочная нестабильность открыта | [Lighting ICD](LIGHTING_STUDIO_ICD.md), [ADR-0004](adr/0004-material-lighting.md) |
| S01-07 | Уменьшить CI time без изменения графики | C01: #73 453 с, #74 396 с (наблюдение). C02: архивный кеш; #75 attempts 1/2 success, repeat APK и evidence проверены; toolchain 70→47 с, весь pipeline 439→524 с, сквозной выигрыш не доказан | [CI #75](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46300673884), [замеры](CI_OPTIMIZATION.md), [ADR-0005](adr/0005-toolchain-cache.md) |
| S01-08 | Сделать историю и решения обозримыми | Карта, журнал, ADR, обязательное ведение в AGENTS; новый SHA ещё не проверен CI | [Карта](README.md), [ADR-0006](adr/0006-documentation.md) |
| S01-08a | Проверить документационный коммит | #76 all CI success; APK и evidence проверены, S01 REWORK | [Валидация](STAGE_VALIDATION.md) |
| S01-09 | Измерить Android export без ослабления проверок | C03a: профилировщик Gradle перенесён на базу 3a3a2b48; пять локальных fixture tests PASS, фактический CI pending | [CI журнал](CI_OPTIMIZATION.md), [ADR-0007](adr/0007-bounded-incremental-pipeline.md) |

| S01-10 | Видимое качество вместо дальнейшей оптимизации CI | Отдельная ветка feature/s01-cinematic-facade от c5e5ba49: новый фасад, глубокие переплёты, фронтон/балконы, scene window radiance, направленный свет, hero camera; CI PENDING | [Валидация](STAGE_VALIDATION.md) |

| S01-11 / N01 | Устранить замковый характер r5, сформировать собственный стиль | Urban Gothic Noir: авторский микс монументальности Gotham и бытового нуара Max Payne 1/2; нормативный ART_DIRECTION, без изменения этапов/бюджетов; PR #14, база 05191e70. Документация, не готовая модель | [Арт-регламент](ART_DIRECTION.md) |

| S01-12 | Определять вклад каждого графического слоя | A–E, ADR-0008. Render/Quality/Core: A/B/C capture и validation в existing engine/review, публикация CI. D/E planned. База 1dc80ed7, PR #14. Реальные тесты и кадры PENDING; N01 остаётся следующим арт-шагом | [ADR-0008](adr/0008-layered-visual-evidence.md) |

## Следующее разрешённое действие

Приоритет владельца — видимый художественный результат. S01-r5 отклонён владельцем по стилю (замковый характер), CI #78 завершён success, техническая повторная/артефактная проверка не заменяет художественную. В feature/s01-cinematic-facade выполнить N01 по ART_DIRECTION: городской коммерческий дом вместо замка, затем N02–N04 и реальное сравнение. C03b/C04/C05 — отдельный поток; S02 и prod закрыты до приемки.

## Формат записи (обычно 5–8 строк)

```md
### S01-09 — краткое название
Дата / владелец / статус:
Причина / цель:
Решение / альтернативы (ADR-ID, если существенное):
Изменения (файлы, версии, базовый SHA, PR/commit):
Результат / проверки (STAGE_VALIDATION, CI run + attempt):
Ограничения / следующий разрешённый шаг:
```

Статус изменения: PLANNED, IMPLEMENTED, VERIFIED, REWORK, BLOCKED, REVERTED; неизвестный результат — PENDING. Приемка этапа отдельно по регламенту. Не дублировать длинные логи, метрики и хеши — ссылаться на evidence. Историю не переписывать; уточнение — новой записью. При активном CI подготовить запись для следующего разрешённого коммита.


### S01-13 / N01 — коммерческая архитектура вместо замковой

Дата: 30.11.2026; PR #14, база f7713ce0f37da10a1da52836b0dcc83b1ea49c4d, код 016bc3c787f404f188b3733ae26bdf61ce93dd77; статус IMPLEMENTED (подготовленный snapshot, не принятый этап).
- Причина: реально открытые contact sheets #75/#78 и Godot #78 night_2 показывают, что изменения r5 сохранили стрельчатые окна, дворцовую симметрию, пирамидальную кровлю. У #78 меньше ярких окон и заметнее рельеф, но стиль отклонён.
- Решение: новая recipe old_01 — прямоугольные проёмы с глубиной 0.56 м и металлическими рамами, каменный коммерческий первый этаж и отдельный вход, кирпичный средний объём, ступенчатый аттик, плоская крыша с асимметричной технической надстройкой; боковые фасады различаются функцией. Без шпилей, фронтонов, балконов и скатной кровли. Сохранены группы материала, размеры/ID, камеры и существующие gates; каталог, runtime и глобальный свет не менялись.
- Architecture 0.1.2, Render 0.1.6 (только метка manifest S01-r6-N01); обновлены точные зависимые pins, другие версии исходников без изменений. ICD/schema прежние.
- Локально 6/6 source tests PASS на точных Git blob исходников; 23 890 source triangles, семь групп. Это не GLB-метрика и не результат рендера. CI, layer A/B/C на r5 и N01, чистый повтор, APK и устройство PENDING; [валидация](STAGE_VALIDATION.md).
- Snapshot подготовлен без перемещения HEAD, поскольку Actions не показывает CI для f7713ce0/bee1c4574. Сначала получить/проверить A/B/C исходного r5, затем публиковать N01 и проверять actual PNG. N02–N04 и S02 не начинать.


### S01-13a — независимый запуск валидации N01
30.11.2026 / PR #14 / PENDING. GitHub REST сообщает mergeable=false, mergeable_state=dirty, merge_commit_sha=null для f7713ce0; после #78 на ветке отсутствуют новые runs. Прямой запуск существующих четырёх workflows по push только feature/s01-cinematic-facade обеспечивает чистый checkout собственного SHA, без merge с чужой веткой. Не изменены jobs, validators, cache, permissions или concurrency; прежние PR и prod triggers сохранены. Альтернативы: объединять текущую интеграцию (нарушает независимость), ручной dispatch (недоступен через текущий API). Подготовленный N01 snapshot 3ed7b11b — родитель этой записи. Триггер диагностический, не означает merge readiness и не заменяет будущую интеграционную приемку. Следующее: проверить фактический push run и реальные A/B/C, повтор того же SHA, N02 только после оценки N01.

### S01-13b — N01 / layer evidence actual #82
30.11.2026 / PR #14 / VERIFIED first technical run, REWORK artistic. Exact SHA 355eb7977549279dd83557ad4c3720c29a9512c6; 16 manifest digests, 12 Godot PNG and actual APK checked, shape substantially less castle-like; remaining flat luminous panes, overly regular facade, blue wash. See [STAGE_VALIDATION](STAGE_VALIDATION.md). Same SHA clean repeat requested, pending; not a device candidate.

### S01-14 / N02 — office glazing, partial occupancy
30.11.2026 / PR #14 / IMPLEMENTED candidate snapshot, CI PENDING; base 355eb7977549279dd83557ad4c3720c29a9512c6. Reason: actual #82 night_2 shows uniformly lit rectangles even after changing building form. Alternative global emission reduction rejected for this experiment: cannot fix within-window variation. Explicit office clusters by floor, dark upper bands and partial glazing; unchanged opaque geometry, catalog, seven groups, canonical dimensions, lighting, cameras. Architecture 0.1.3, Render 0.1.7 (revision label), Core 0.1.7 (registry revision metadata only, no tooling), dependent pins synchronized. 8/8 local tests on exact source, 24 042 source triangles; actual visual/technical comparison pending. Do not publish while #82 repeat runs. After verification, compare unchanged cameras and day/night against #82; address material repetition and light in subsequent permitted S01 work. S02 closed.

### S01-13c — N01 repeat and N02 execution
30.11.2026 / PR #14 / VERIFIED technical repeat, REWORK artistic. #82 attempt 2 same exact SHA, all 16 evidence hashes, 12/12 byte-identical Godot frames, same GLB, actual APK and visual sheets rechecked. See [STAGE_VALIDATION](STAGE_VALIDATION.md). Proceed with previously prepared N02 glazing experiment only; exact prepared tree 2b842582, 59/59 pins and dependency versions rechecked. No integration/CI changes. N02 real CI and repeat pending.

### S01-14a — N02 partial visual evidence, restore readable neutral clay
30.11.2026 / PR #14 / BLOCKED on #84, fix IMPLEMENTED pending CI. Base d12f981a7cec43a8584018b71f1547a1da1d02a3. Actual Blender panes less uniformly luminous; #84 Godot clay close-up flat gate correctly blocked export, failed PNGs unavailable. #82 shows prior weak relief in clay shadow sides. Test hypothesis using paired shadowed neutral keys and lower ambient, A/B identical; preserve N02 asset, C, cameras and validators. Render 0.1.8, Quality 0.1.4 (negative fixture only); 7/7 exact fixture tests PASS. Failure-only raw visual evidence upload; no CI optimization. [STAGE_VALIDATION](STAGE_VALIDATION.md), [BUILD_TROUBLESHOOTING](BUILD_TROUBLESHOOTING.md). No claim fix validated; next actual A/B/C and clean repeat before further artistic changes.

### S01-14b — N02 actual Godot windows; correct neutral diagnostic failure
30.11.2026 / PR #14 / N02 visual REWORK, technical BLOCKED #85. Actual C shows fewer, partly lit office panes compared with #82; entire building darker, no convincing glass reflections. Actual clay close-up stddev 1.450 versus #82 22.333. [STAGE_VALIDATION](STAGE_VALIDATION.md), [BUILD_TROUBLESHOOTING](BUILD_TROUBLESHOOTING.md). Next bounded change Render 0.1.9: capture C before A/B, single shadowed directional key with local neutral positional fill, no gate changes. Base `dfba67a41b9239e30ce57d10c13950bb1b214273`; next CI PENDING; subsequent N02 material contrast/N03 only after verifying fresh actual PNGs and repeat. No runtime, architecture, infrastructure or other branch edits.

### S01-14c — #87 diagnostic correction verified, N03a practical entrance light prepared
30.11.2026 / PR #14 / #87 r1 VERIFIED technical, S01 REWORK. Exact push SHA ac6d1fef4f8b580261d4bc7e4489b0ebc822c36b. Actual A/B/C sheet: neutral clay relief restored, 12 frame hashes and 16 evidence hashes, signed APK evidence verified. Same SHA clean repeat requested, pending at preparation. C night_1/2/3 are brighter than failed #85, still blue and repetitive; entrance is dark despite adjacent lit storefronts. See STAGE_VALIDATION. N03a chooses a single warm downlight at the existing canopy, shared runtime/capture, range 7 m, no shadows, fade with daylight; compare with #87 on fixed cameras and identical GLB. Alternative changing overall key or catalog rejected for this isolated experiment. Preserve C base lighting, A/B and day off, no new reflections/weather or D/E claims. Runtime 0.1.3, Render 0.1.10, Quality 0.1.5, Core 0.1.8 (registry input only); no workflow or cache changes. Added headless tests; Godot not available in local execution environment, actual tests/render pending. Publish only after #87 repeat is verified and HEAD remains unchanged. No S02/N05.

### S01-14d — N02 clean repeat verified, N03a ready for actual experiment
30.11.2026 / PR #14 / #87 r2 VERIFIED technical, S01 REWORK. Same exact SHA, all 16 evidence hashes, 12/12 byte-identical Godot frames, APK/signature and actual contact sheets verified; see [STAGE_VALIDATION](STAGE_VALIDATION.md). Publish previously prepared `63a5f1259d2386e9e8e3382c5b68112faadb6a5c` with evidence appended; checked exact 60/60 component pins and dependency versions, no changes to other branches or CI. N03a still PENDING actual Godot validation; judge local entrance pool, preserved dark contrast and no spill through walls on matched views. No new D/E or reflection claim. If the experiment succeeds, continue material/glazing reflection and motivated lighting within S01; no device candidate before gates.

### S01-15a — N03a actual practical, N03b bounded aim experiment prepared
30.11.2026 / PR #14 / #89 r1 VERIFIED technical, S01 REWORK. Exact push SHA 5b60243313355e037b540173b55d41b859a0a55b; 16/16 evidence, 12/12 frame hashes, actual APK and visual sheets verified. See STAGE_VALIDATION. The canopy practical produces real but very small illumination, mainly a circular hotspot on entrance glazing rather than a readable pool on the approach. Pixel comparison of actual #87/#89 contact sheets: only night view 1/2 differ (784/2251 changed pixels in 291x389/388 panels), no visible difference on rear view or A/B/day. Repeat #89 requested and running; no branch move allowed before verified repeat. N03b isolated hypothesis: rotate same emitter from -65 to -110 degrees so its central ray strikes streetward ground rather than inward wall. Preserve position, energy, range, cone, budget, cameras, material catalog and C rig. Runtime 0.1.4, Quality 0.1.6, updated dependency bindings; new headless aim/footprint test, actual Godot CI pending. No new D/E or reflection claim. Prepared only, not published. Compare actual #89 vs N03b entrance and pavement, reject if spill/flat glare or no improvement; then tackle glazing reflection and restrained material variation, no S02/N05.

### S01-15b — N03b controlled actual comparison
30.11.2026 / PR #14 / #89 r2 technical VERIFIED, visual REWORK. 16/16 evidence, 12/12 frame hashes, APK checked; all 12 frames differ between identical source runs (actual sheets inspected, see STAGE_VALIDATION). Retain bounded streetward aim N03b, compare old/new/restored in same process and camera to isolate contribution rather than comparing inconsistent runners. Render 0.1.11, Quality 0.1.7, Core 0.1.9; Runtime 0.1.4 from prepared N03b. New two PNGs, report and restoration guard integrated into current tasks; no new runtime effects beyond N03b, no new CI workflow. Actual CI and visual effect PENDING; next glazing/reflection and material contrast, not further infrastructure.

### S01-16 / N04a — проверка отклика камня и металла на дождь
30.11.2026 / PR #14 / IMPLEMENTED, CI and actual art review PENDING. Base ceb6fc80ae1f9cb622496fbc308e42e08d43062c. Reason: old_01 limestone and bronze are visually flat under night key/practical; previous cross-run comparison was not trustworthy. Added isolated reversible wetness in Godot preserving existing glTF albedo/roughness/normal texture maps, UV, metallic values, catalog hashes and building geometry; separate roughness/darkening response for Stone/Metal. At fixed night camera/light capture dry and restored rain-state PNGs in the same process, record SHA, stability and independent restoration checks; A/B diagnostics stay dry and same-light. Rain state is a uniform diagnostic, not wetness masks, puddles, SSR, image-space reflection, material approval or real rain simulation. Added fixture/headless checks and pinned component snapshot versions runtime 0.1.5, render 0.1.12, quality 0.1.8, core 0.1.10. Godot/Blender not available locally; actual CI screenshot, double-run verification, visual judgment and Nothing Phone device PENDING. Next: examine side-by-side real Mobile/Vulkan surface-ab.png, reject excessive gloss or invisible change; then pursue spatial wet masks and glass reflectance separately. No S02, CI optimization or prod changes.

### S01-16b — исправление N04a CI после #148/#99
30.11.2026 / PR #14 / base e29dd3ffde5a6786f604300db262afa0e456807c. Both real failed workflow logs identify one test assertion `rain does not invent metallic stone` after Godot import; actual metallic float not printed. Fix approximate floating-point equality only in Godot test for metallic conservation and full wetness roughness; no runtime art changes. Quality 0.1.9 and dependent core 0.1.11; updated lock pins and chronology. New clean CI and same-SHA repeat before rendering approval. Keep prod/S02 untouched.

### S01-17 / ADR-0009 — generic material state
30.11.2026 / owner approved architecture change / base `e15f6e520eab06c4645bf1f98fb3dae2b5f8546f` / independent branch `feature/s01-universal-material-system`; PR pending. Extract hero-only wet logic into catalog-ID optical profiles owned by materials and object-agnostic per-instance Godot SurfaceState owned by runtime. Same old_01 group IDs, lighting, GLB, camera, dry/wet coefficients; no new city object or shader. Distinct test fixtures vehicle/kiosk names only, per-instance isolation; Python profile schema rejection. Alternatives: duplicated object logic and global heavy shader rejected. Version/pins: materials 0.1.2, runtime 0.1.6, render 0.1.13, quality 0.1.10, core 0.1.12. Parallel branch avoids cancelling active #100. CODE IMPLEMENTED; real CI, image comparison, clean repeat and phone PENDING. S01 REWORK.

### S01-17a — PR #15 central verifier discovery correction
30.11.2026 / base `d42c95a4913cbb2c4cea6bb923a0b8a63c35d990` / CI #40/#101/#36 blocked by the same pinned-profile inventory omission; Godot #150 PASS. Central integration scans `assets/materials/*.json` and still rejects unowned/symlink files. Source surface profiles unchanged. Next clean CI, actual A/B/C and dry/wet comparison, separate repeat; no merge to prod.

### S01-18 / ADR-0010 — reusable facade kit and independent building recipes
30.11.2026 / authorization: owner requires reusable architectural elements across whole city and other projects / base `4a525179ade0125abf4e35a65a7c5d79c44be9dc`, branch `feature/s01-reusable-facade-kit`; PR pending. Prior old_01 had hardcoded rectangular openings, frames/sills, cornices, portal and service grilles. Extracted portable `facade_kit.py` (pure Python, no Blender/Godot), old_01 now consumes library and a bounded declarative accent recipe. Geometry defaults intended identical, no new building IDs/roads/material catalog/lighting changes. Source fixture tests on two other envelope/material setups and malformed recipes. Architecture 0.1.4; dependent runtime 0.1.7, render 0.1.14, quality 0.1.11, core 0.1.13 + exact lock/source registry pins. UI concept image is not generated geometry. Real Blender GLB/mobile frames, CI, clean repeat and device acceptance PENDING; S01 REWORK. No `prod` or stage scope change.

### S01-19 / ADR-0011 — sockets and versioned facade parameter profiles
30.11.2026 / owner approved sockets/profiles through Blender workflow / base `01fe5b0f9cdbe490e9c03da88e23bd708eecda81` / `feature/s01-facade-sockets`. Architecture creates pure Python `facade_assembly.py` and `facade_profiles.json`; all six kit modules emit uniform typed sockets/metadata, attachment to prior facade mount via bounded local offsets. old_01 only migrates entrance/service vents to profile-based assembly, retaining output material group geometry. Render creates editor-only Blender empties after GLB export and binds JSON metadata to asset manifest; Quality validates manifest; tests include different building envelopes, attach success and invalid fixtures. No global shader/weather, no new city geometry. Versions architecture 0.1.5/runtime 0.1.8/render 0.1.15/quality 0.1.12/core 0.1.14 with lock pins. Source changes prepared; exact CI, GLB bytes, real PNG review, clean repeat and device PENDING. S01 REWORK.

### S01-19a — profile socket fidelity and locked lighting compatibility
30.11.2026 / source `8a767c64e89b66ef204d939aaa130094e02b3e18` / PR #17. Source regression tests validated module API in SDK #45; narrowed subsequent patch corrects window_row mount position to actual bay centers after snap, rejects malformed attachment IDs, and makes validator backward compatible ONLY with byte-pinned S01-r4 run-65 Lighting Studio source. The new Blender socket contract remains mandatory for current assets; editor socket empties explicitly forbidden in mobile GLB. Updated exact component pins/versions, no scope expansion. Clean CI and visual acceptance pending; S01 REWORK.
