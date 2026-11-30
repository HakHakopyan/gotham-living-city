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


### S01-17 / координация параллельной разработки
30.11.2026 / PR #14 / owner-approved / base e15f6e520eab06c4645bf1f98fb3dae2b5f8546f. Сверены PR #14 и #13 (27ea10b4), общий предок c5e5ba49: 36/28 изменённых файлов, 14 пересечений; два ADR-0008. Согласован [регламент](https://github.com/HakHakopyan/gotham-living-city/pull/14#issuecomment-7269823717), закреплён в COMPONENT_BOUNDARIES и ссылке AGENTS. Не создавать отдельную инфраструктуру координации; перед итерацией сверять ownership, diff, HEAD/CI и избегать дублирования. #100 и SDK/Godot/Lighting на base завершены success; это только технический статус, повторная/визуальная приемка не подтверждена данной записью. Изменения документационные, версии и pins исходников неизменны, интеграционная ветка не затронута. Проверка нового commit PENDING. Следующее: реальные dry/wet/restored PNG #100, метаданные, SHA, бюджеты и чистый повтор; затем разрешённая художественная правка N04a по фактическим дефектам. S01 REWORK.


### S01-18 / N04b — неодинаковый рисунок остекления
30.11.2026 / PR #14 / base 8bde77d7 / source 5116f81b. Actual #103 and #100 reviewed (see STAGE_VALIDATION). Stronger streetward practical and uniform wetness are technically isolated but visually small; the close view still shows flat, uniformly bright rectangular panes. Chosen low-cost source change over a new reflection system in shared capture code: eight deterministic occupied office openings use lowered blinds/opaque lower interior silhouettes with existing glass IDs, non-overlapping rectangular partitions; occupancy and night scale unchanged. Blender manifest revision S01-r8-N04b. Source tests extend all four facade directions, partition area/overlap, exact illuminated area, invalid fractions, deterministic occupancy and existing budget. No new shader, material, texture, mesh group, runtime rendering mechanism or contract. Architecture 0.1.4, Render 0.1.13; dependent Runtime 0.1.6, Quality 0.1.10, Core 0.1.12; 60/60 pins checked against source tree (three changed source blobs). Source tests/actual CI pending, no local bpy/Godot execution. PR #13 27ea10b4 compared read-only: source files exclusive to art; only shared lock/journals updated within art branch. Next inspect same three C views, especially close view2 and day neutrality, then controlled sky/reflection experiment only through existing interfaces and coordinated capture. No S02/N05 or CI optimization.

### S01-19 / Reference-to-Realtime / Performance by Design
30.11.2026 / PR #14 / base 2bb4e9d0ac9478241e283f4afae775aca4f57562. Владелец согласовал переход от точечных улучшений к воспроизводимому Cycles эталону и масштабируемому переносу в мобильный рендер. ADR-0012 (номер проверен с PR #15–17), ссылки в AGENTS/ARCHITECTURE/ART_DIRECTION/ART_PIPELINE/COMPONENT_BOUNDARIES. #105 r2 success подтверждён через API; новых PNG/APK в данной документационной итерации не проверяли. Не считать эталон, baking или Cinematic Studio реализованными. Новых исходников и pins нет, CI/приемка нового SHA pending. Следующая задача: фотографический reference old_01 на существующем Blender pipeline, matched neutral/night и карта конкретных дефектов; затем один экономичный перенос, не новый SDK. S01 REWORK.

### S01-20 / R2R01 — directional Cycles environment and dielectric reference glass (prepared)
30.11.2026 / PR #14 / base f5449a66e13818daa1924ffbee8f360af292773b. Existing reference uses uniform world color, metallic=.12 glazing, roughness=.28 and 24 samples; this limits realistic environment response. Introduce reusable offline profile with directional horizon/zenith radiance, dielectric IOR 1.5/metallic 0/roughness .12 and adaptive 48 samples, applied after mobile GLB export. Fixed cameras, geometry, material IDs, maps and emission remain; no mobile effect or cost claimed. Reference settings recorded in additive manifest field. Unit tests for profile and reusable adapters; execution pending. Render 0.1.14, Quality 0.1.11, Core 0.1.13; registry input and exact changed blobs pinned. No shared capture, runtime, workflow or other branch edits. #108 running; detached preparation only. Inspect six actual Cycles and matched Godot frames, obtain owner reference decision, then transfer one effect through coordinated material contract and build signed S01 APK. No S02/N05.

### S01-21 / R2R02 — layered reference glazing
30.11.2026 / PR #14 / base 2457a024879546ea7502dab8b0c51dbb2ab77195. #109 real A/B/C and six Cycles frames reviewed: glass still looks like flat tinted panels, lit sections are uniform; #109 technical pass not artistic acceptance. Chosen offline thin dielectric in front of a recessed opaque interior diffuser, rather than a new mobile reflection shader or another brightness adjustment. 6 mm glass, 0.18 m inset within 0.34 m clearance, nonuniform emissive backing; existing occupancy, camera, environment, material IDs, GLB and runtime contract stay unchanged. Generic adapter operates on explicit batches and clearance, records pane counts and settings in additive reference metadata; pure four-direction and invalid-input geometry tests, actual bpy checks on mesh. No mobile cost or visual success claimed. Render 0.1.15, Quality 0.1.12, Core 0.1.14; exact pins updated. PR #13 and #15–17 read-only; no shared capture or CI edits. Next: actual six Cycles frames and matched Godot evidence, independent clean validation on candidate exact SHA; compare close-up and silhouettes, inspect reflection and pane leakage. S01 REWORK; no S02/N05.

### S01-22 / R2R03 — curated reference element finishes
30.11.2026 / PR #14 / base 9ebe21a761c56e1fcd983e8de3c2fea5f17aa78c. #110 actual review in STAGE_VALIDATION: layered glass improves close night view but still lacks credible surroundings; repeated neutral brick/stone and uniform long surfaces dominate the day view. Chosen a small library of three curated finishes (base/aged/soiled) per brick and limestone, selected once per connected source element using deterministic quantized center + seed; long continuous elements remain base. Preserve PBR maps, normals, original material catalog, GLB and mobile pipeline. Offline reference only; material copies share source images. No claim that these are accepted physical profiles or mobile variants. Compare #110/#111 actual matched close views first, then coordinate transfer with PR #15–17 rather than duplicating their surface-state/kit/socket mechanisms. PR #13 and #15–17 file diffs inspected read-only: build_old_01.py also changed by #17 (pre-export geometry/editor sockets, manifest); this change adds offline-only application after export and additive reference metadata; preserve both in eventual integration. Render 0.1.16, Quality 0.1.13, Core 0.1.15. New pure tests for bounded profiles, whole-element consistency, order independence, long spans and invalid data; actual Blender validation and CI pending. No new dependencies, workflows, runtime, geometry or S02/N05 changes.


### S01-22 follow-up / #110 repeat and publication decision
30.11.2026 / PR #14. #110 r2 completed: same-source actual Cycles nearly identical by RGB MAE; Godot repeat remains materially divergent with unchanged scene metadata. External Maven 429 at final export prevents APK repeat acceptance; exact failed log documented in BUILD_TROUBLESHOOTING, evidence in STAGE_VALIDATION. No dependency or CI changes. R2R03 detached candidate `62064bb14e30bb6343fe885604884684c781192c` descends from current art head; all 62 pins match its tree. Parallel PR heads #13/15/16/17 unchanged, #17 still shares build_old_01.py; preserve its pre-export geometry work. Publish offline finish experiment together with this evidence, require fresh full CI and clean repeat on resulting SHA; no S02/N05 or mobile transfer.

### S01-23 / World Definition design
30.11.2026 / PR #14 / base ba4edf93b2382f5b0ba9de53fc945e4334cd30e8. Owner approved separate data module and contextual fixture (city/district/street/old_01 + car/lamp/pedestrian/tree). ADR-0013 and draft JSON example; existing layout remains authoritative, no registered component or runtime changes. #111 GitHub technical status success; visual/repeat acceptance not established here. Next: coordinated ICD and schema/resolver integration, migration parity; no S02/N05 or actual street expansion before gate.

### S01-24 / R2R04 — pane-local interior radiance
30.11.2026 / PR #14 / base c2d583b85856c9411dcb7d5ed0cef9e9cab59649. #111/#113 evidence in STAGE_VALIDATION: 16/16 Godot PNG identical, Cycles near identical; #113 APK blocked Maven 429. Night close windows still read as panels; existing geometry already encodes blinds, so avoid duplicate geometry or new shader in mobile. Reference diffuser UV from actual vertical pane bounds, bounded ceiling-to-sill gradient multiplied by existing noise, no extra lights/material slots/GLB changes. Explicit profile metadata; test all facade orientations, arbitrary pane size/position, winding and invalid inputs. Render 0.1.17, Quality 0.1.14, Core 0.1.16; exact pins updated, no workflow or other branch edits. PR #13/15/16/17 heads/file lists checked; #17 also touches build_old_01.py, only additive offline import/metadata here, preserve both. Pure tests and real Blender/Godot CI pending. Compare close #113 vs next reference and avoid mobile transfer until reference accepted.

### R2R05 — public ground-floor commercial joinery
30.11.2026 / PR #14 / base e22ee77dbdaa3dcc83a12edc3313ef1389e39974. After #116 actual visual review, prioritize human-scale geometry over another lighting experiment. Add reusable commercial_joinery for existing public bays, retain material groups and shell. Architecture 0.1.5 and downstream dependency pins updated; test bounds and group membership. Candidate CI, actual A/B/C comparison and repeat pending. S01 REWORK.

### S01-25 — Architectural Realism and city-scale design
30.11.2026 / PR #14 / base 51031f26470a8c672ed70530af44d81570d9c144. Owner explicitly rejects toy-like decorative overload and approves long-term city scale of hundreds of thousands of buildings. Extend ART_DIRECTION §11, AGENTS and ADR-0012; prefer restrained architecture, shared resources, offline LOD and bounded active zones. No changes to geometry, component pins, CI, existing budgets or gates. #118 artwork/engine evidence available; APK blocked by Maven HTTP 429 (see BUILD_TROUBLESHOOTING). Next S01 art iteration: compare matched day/night facade, simplify repetitive decorative accents where warranted; no S02 or streaming implementation. New doc SHA CI pending.

### S01-26 — propagate city-scale design to architecture and ownership
30.11.2026 / PR #14 / base e323796cec83e63fc7443beaff7dd74fb9060a71. Owner requests architecture rules in addition to art direction. Add target flow and component boundaries to ARCHITECTURE/COMPONENT_BOUNDARIES; distinguish target from active ICD, preserve lock, geometry, runtime, gates and other branches. #120 active; prepare detached only until CI completes. Next: restrained facade candidate with matched A/B/C and measured geometry delta. No implementation or tests claimed.

### S01-27 / R2R06 — restrained public piers
30.11.2026 / PR #14 / base 7fcabdded7b2408b455e6c0307b41816777c36c5. Owner prioritizes architectural realism over ornament. Candidate removes repeated applied stone capitals and secondary-elevation piers, reduces public pier relief from 0.24 m to 0.13 m outward, preserves public ground-floor joinery, glazing, dimensions, material groups and roof silhouette. Reusable helper and regression test. Source triangle delta expected -384 (32 boxes removed ×12); actual GLB and matched A/B/C pending. Architecture 0.1.6, Runtime 0.1.8, Render 0.1.19, Quality 0.1.16, Core 0.1.18; dependency versions and changed blob pins updated. No new materials, runtime effects, workflow changes or stage advance. #120 active: detached preparation only; publish after CI and review, no S02.
