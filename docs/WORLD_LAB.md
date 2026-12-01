# World Lab — isolated cinematic probe

Owner authorized 30.11.2026: one building, road, sidewalk, one pedestrian, car, lamp, traffic signal and tree. This is diagnostic S01 context, not S02 or a new production city. Existing imported old_01 is used; current central geometry is not the latest PR #14 rectangular facade. Context meshes are deliberately coarse original prototypes, not finished art or GRAC production assets. Replace via shared prepared assets when available; no duplicate production builder.

After existing Engine Integration has imported verified assets, run from project root:

```sh
godot --path . res://city/world_lab.tscn
godot --path . --rendering-method mobile --script res://tools/visual/capture_world_lab.gd
```

W/A/S/D movement, Q/E vertical, right mouse look, 1 day, 2 dusk, 3 night, 4 wet night. Camera does not drive illumination. Pedestrian is a simple articulated walking proxy; traffic signal changes on a deterministic clock; lamp is an actual bounded world-space light. Wetness changes roughness and fog, not a full rain effect. No claim of reflections beyond ordinary material response, mobile performance, or artistic acceptance. Capture emits twelve actual PNGs and hash metadata under build/world-lab; it requires a graphical renderer and does not replace existing official S01 evidence. Existing preview tests exercise fixture, canonical placement, motion and camera-independent lighting. New diagnostics do not change the main scene or APK default.

Acceptance: inspect actual frames and free movement on verified prepared assets; evaluate materials, geometry, light and wet response separately. Continue existing S01 review and physical gate; no expansion.

## Urban Gothic Noir — обязательный художественный профиль

Цель: авторский микс монументальности Gotham и бытового нуара Max Payne 1/2. Издалека впечатляет, вблизи убеждает. Не копировать игровые ассеты, карты, персонажей, логотипы или музыку. Не делать замок, игрушку или cyberpunk.

- Gotham: тяжёлая городская архитектура, вертикальный ритм, глубокие проёмы, читаемый силуэт и драматический масштаб. Эталон old_01 — коммерческое здание 1920–1930-х, прямоугольные окна, плоская крыша с аттиком; текущий импорт старого здания — временное ограничение до переноса.
- Max Payne 1/2: человеческий масштаб, обжитой первый этаж, следы эксплуатации и ремонта, холодный влажный город, обычные автомобили и одежда, тёплые локальные островки света. Не криминальный сюжет, не игровой HUD.
- Палитра как художественная подсказка, не физические PBR значения: холодный фон #131C29, тени #303A43, кирпич #69534A, известняк #918B7B, тёплый источник #D9A15F, редкий холодный #8AA9BB, приглушённый сигнал #893C35. Никакой общей синей пелены, кислотного неона, чрезмерного teal-orange или пластмассового блеска.
- Свет принадлежит миру: небо/солнце/луна, фонарь, вход, окна, светофор. Большинство офисных окон поздней ночью тёмные; яркость ограничена фактическим источником. Читаемые контактные тени, правдоподобный масштаб фактур, износ локален. Не подгонять свет или геометрию под камеру.
- Погода пространственная, а не фильтр: влажность неоднородна, отражения связаны с окружением, туман зависит от расстояния/высоты. Дневной кадр должен быть убедительным и без эффектов. Никаких постоянных молний, сильного DOF, grain или тряски.

## Этапы CIN01–CIN06 (owner approved)

| ID | Реализация на текущей малой сцене | Проверяемый результат |
|---|---|---|
| CIN01 | Физически убедимое освещение, небо, контактные тени, непрямой свет; AO только там, где подтверждена польза | Реальные day/dusk/night кадры, читаемые материалы и контакт объектов с поверхностью; одинаковая камера для сравнений |
| CIN02 | Пространственные отражения стекла, кузова, металла и мокрого асфальта; ограниченные reflection probes / environment, если подтверждена поддержка и стоимость | Сравнить off/on при неизменных материалах и свете, проверить несколько ракурсов; не обещать SSR |
| CIN03 | Пространственная атмосфера, глубина воздуха, неоднородная влажность, затем ограниченный дождь при наличии готового эффекта | Dry/wet A/B, туман не скрывает геометрию, реакции поверхностей привязаны к миру; без экранного дождевого фильтра |
| CIN04 | Общий оптический профиль Urban Gothic Noir: filmic/AgX при поддержке, ограниченная экспозиция и цвет, умеренное свечение при подтверждённой стоимости | Те же кадры до/после, читаемые тени, контролируемый clipping, без подмены качества постобработкой |
| CIN05 | Независимость от ракурса и времени: свободная камера, уличный проход, обход в допустимом пространстве, смена суток и погоды | Реальные кадры и непрерывный проход, без скрытых источников/перенастройки под камеру, без мерцания и скачков |
| CIN06 | Мобильный бюджет и измерение стоимости эффектов | Сравнить GPU/CPU frame time, память, FPS, нагрев и расход на Nothing Phone (3) по существующим методикам; неизвестное NOT_MEASURED |

CIN01–CIN04 допустимы одним содержательным инкрементом с переключателями для независимого A/B, затем CIN05/06. Это рабочие задачи внутри диагностического S01, не новые продуктовые gates и не разрешение на S02. Сохранить официальные hero captures и их метаданные; World Lab evidence отдельно. Для A–E: A геометрия, B PBR при том же нейтральном свете без эмиссии, C свет day/night, D реально реализованные атмосферные эффекты/отражения, E реально реализованная оптика; сравнивать одинаковый кадр, новые ракурсы отдельно. Нереализованное обозначать NOT_IMPLEMENTED. Три существующие камеры — регрессионные измерения, а не художественная постановка. Все экспериментальные параметры записывать вместе с SHA модели/definition, версиями рендера, режимом и хешами PNG. Реальные изображения просматривать; не выдавать ориентир, концепт, Blender или CI за результат телефона.

## Границы и экономия

Одна сцена: old_01, дорога, тротуар, один прохожий, машина, светофор, фонарь, дерево. Никаких кварталов, дополнительных конвейеров, отдельного сервиса Cinematic Studio или массового города на этом этапе. Использовать текущие компоненты GRAC, Material Studio, lighting/runtime, Weather Studio только через согласованный контракт, Godot Mobile. Offline производить геометрию, текстуры, AO и LOD при доказанной пользе; runtime — камера, динамический свет, движение, состояние поверхностей и атмосфера. Не предполагать доступность desktop-only SSR/SSAO/SDFGI/volumetric fog/auto exposure в Mobile; проверять конкретный renderer, выбирать дешёвые альтернативы. Тестировать бюджет на реальном устройстве, не заявлять экономию по числу эффектов. Не переносить lab factors автоматически. Adaptive Granularity ADR-0032 остаётся обязательной. Main scene, APK default, canonical layout и S01 acceptance не меняются.

## CIN01–CIN04 prototype implementation (not accepted)
World Lab uses a procedural sky and motivated shadowed world lights, one static UPDATE_ONCE reflection probe refreshed only when conditions change, road PBR wetness/darkening and bounded height fog, filmic tone and restrained color adjustment. Dynamic pedestrian excluded from the probe capture via layer mask. No full rain, SSR, volumetric fog, baked AO, or confirmed optical improvement; no measured mobile costs. Wet response is texture-varied roughness, not simulated puddles. Four switches isolate effects, capture produces 12 base views plus six wet-night ablation frames (including restored all-on). This capture is explicit diagnostic command, not wired to default CI output or official hero checks. Godot syntax/frames pending. Existing imported old_01 remains older than R2R09; contextual props remain proxies. Do not treat this as completed CIN01–04 acceptance.

### Capturing actual frames
Existing Android integration workflow supports explicit `world_lab` manual input after successful engine checks (no APK required). The exact one-time PR head subject `art: capture World Lab evidence` triggers this same diagnostic. The separate `gotham-world-lab-review` artifact contains 18 PNGs, metadata and checkout receipt; all image hashes, resolution, source model and definition hashes are checked before upload. This does not replace hero evidence or grant art/device acceptance.

## W-INT02 — shared airborne snowfall (owner-approved diagnostic)
The existing explicit World Lab capture additionally stages byte-identical Weather Studio GPU effect/shader temporarily, runs its diagnostic host against the existing World Lab scene and removes staged sources before APK. No new geometry, duplicate implementation or production activation; ADR-0014 isolation retained outside this diagnostic. Separate `gotham-world-lab-snow-review` contains three clear/snow pairs at identical viewpoints and 24 moving-camera PNGs (15 Hz explicit clock), metadata/receipt with source and GLB hashes and submitted instance counts. Existing 18-frame capture and validation remain unchanged. Axis-aligned camera-local bounds, real world lamp, no accumulation or roof exposure yet. CI, visual review and physical phone profiling pending.

## Стандарт v2 и приоритет качества (01.12.2026)
[World Lab Art Standard v2](WORLD_LAB_ART_STANDARD.md) / ADR-0036 уточняет требования после отклонения APK build178. Старый фасад и примитивы — исторический технический baseline; новая архитектура сама по себе не доказательство графического качества. RQ01–05: контролируемый offline/Mobile A/B, непрямой свет, материалы/отражения, оптика/погода, проверка визуального выигрыша и device cost. Существующие CIN01–06 и S01 gates сохраняются. Не создавать новый pipeline.

## Current direction (01.12.2026)
[Stylized Noir Art Bible v1.0](STYLIZED_NOIR_ART_BIBLE.md) / ADR-0037 supersedes the photorealistic artistic objective for the next candidate. Preserve the same eight object types, geography, view independence and acceptance gates. SN01 tool/style kit, SN02 scene/color script, SN03 mobile evaluation. Existing RQ evidence is historical. No claim of implementation or approval of actual art.

### Active direction — ADR-0049
The old imported model is retained as a technical fixture, not a visual task. New prepared candidate families may use the existing placement for diagnostic evidence without production replacement. [Product Direction](PRODUCT_DIRECTION.md) and CURRENT_STATE govern active work; fixed captures are regressions, free external camera movement and all-sided visual review are mandatory for new candidates.
