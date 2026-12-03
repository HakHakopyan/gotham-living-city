# Noir 01 — художественный Definition (S01)

03.12.2026 · направление владельца: насыщенный, сочный кинематографичный рисованный 3D, не реализм. Отдельное семейство **noir_01** в PR13, не Git-ветка, не новый город и не renderer. [art-direction.json](art-direction.json) — кандидат на существующей форме Art Direction Profile, пока не подключенный к runtime/production; параметры — стартовые гипотезы, а не измеренные оптимумы. Единственный указатель задачи — [CURRENT_STATE](../../docs/CURRENT_STATE.md).

## Visual Direction Lock

[Обязательный протокол и неизменяемые референсы](visual-direction-lock.md): основной образец 3403, вспомогательный 2325, сравнение материалов 3405, отрицательный cartoon/fantasy atlas 3406. Не заменять их произвольными примерами. Предварительный анализ реальных кадров и итоговая художественная проверка обязательны; автоматический контроль идентичности не является художественной оценкой.

## Контракт мира

[Согласованный world contract](world-contract.md) · [Архитектурная карта мира](architecture-map.md) · [История художественных решений](art-bible-history.md). Общий порядок согласования — [World Authoring](../../docs/WORLD_AUTHORING.md).

## Семейства объектов

[Реестр утверждённых референсов категорий](category-references.md): здания, транспорт (гражданский и военный), растительность, городские объекты, персонажи (взрослые и дети, гражданские и взрослые военные), животные, покрытия. Общий GRAC/DAG/CAS; отдельные художественные рецепты. Не изменять главный эталон.

## Visual Target 01 — как надо

![Owner-selected cinematic concept, reduced preview](visual-target-01.webp)

Концепт 3403.webp из чата, созданный ChatGPT и выбранный владельцем, — художественный ориентир, не кадр Godot и не ресурс игры. В Git приложена уменьшенная копия 180×101; SHA-256 исходника (1536×864): `10fb375f3395f3a7a99c1d19f1490fab90d74799a6b4ac917c2d513f1dae10b1`. SHA-256 копии: `4b1752c627c6dad9476cdf4476156215049e101f4bd8f330417c9b429f5e9710`. Не копировать расположение домов, автомобилей, фонарей, вывесок или камеру из концепта. Ранний кадр 2325.png (SHA-256 `ce7c6cc4881d29cbb905099cbac153c5d12641ae0925b17404424aa3a8bb5bc5`, в чате) — дополнительный положительный ориентир чистоты архитектуры и сиреневых сумерек.

## Как не надо / как надо

![Comparison of micro-detail, painterly material, wet road and depth](material-comparison.svg)

Это иллюстративная схема, **не фактические кадры старого или нового движка**. Физические размеры кирпича и улицы одинаковы: меняется художественный масштаб вариаций, а не размеры деталей. Реальный отрицательный baseline — прежние Definition и материалы в [точном коммите 2db66af](https://github.com/HakHakopyan/gotham-living-city/tree/2db66af8c486de3d0f092590861a48ad13fbc71c/world-definition). Сравнение: [Godot run 47021952827](https://github.com/HakHakopyan/gotham-living-city/actions/runs/47021952827). Технический PASS не означает художественную приемку. Не утверждать, что каждый старый ассет плох: геометрия, IDs, ритм, слоты, подготовленные ресурсы и полезные общие модули переиспользуются; старое направление внешнего вида — контроль REWORK, не цель и не fallback для noir_01.

## Обязательные правила

- Stylization First / No Photorealism Drift: крупные, собранные цветовые массы вместо мелкого фотореалистичного шума, пор, частых царапин и детального normal/roughness. Выразительный объем, не плоская игрушка. Сохранять настоящие размеры, UV, читаемые швы, геометрию и функции объектов.
- Frame First: богатство кадра достигается отношениями цвета, света, силуэта, перспективы и содержанием, а не плотностью фактуры. Проверять материал в контексте всего квартала и на уровне глаз; деталь допустима только если улучшает чтение кадра. Не привязывать масштаб шума к экрану/камере.
- Кирпич/камень: группы соседних элементов с общим тоном, выборочные крупные мазки и мягкие швы; дерево: широкие полосы; металл: силуэт и выборочные блики; стекло: цвет и глубина; листва: крупные массы; асфальт: спокойные широкие пятна и отдельные мазки мокрого света.
- Тени глубокие синие/индиго, полутон цветной, янтарные акценты от существующих мотивированных источников, сиреневая даль. Не глобальный фильтр, не сплошной fog, не зеркальная дорога; учитывать baked additive light field отдельно от roughness.
- Existing Definition/GRAC/DAG/CAS/Material/Lighting/Weather Studio and Godot Mobile. Existing geometry, placements, city IDs, cameras and weather remain frozen for controlled A/B. No engine rewrite, new APK, new geography or game expansion.

## Art Quality Gate (binding review, not a new automated aesthetic scorer)

Before every visual increment declare the exact base SHA, changed material families, affected actual consumers including embedded GLB maps, and expected frame improvement. Preserve old revisions; use versioned overrides and existing dependency locks. Preflight and all existing technical gates remain required. Compare actual Godot Mobile/Vulkan images at identical geometry/placement/camera/weather, with the old profile and noir_01 separately selected; wet night + lilac dusk, street/reverse/alley/sidewalk and actual sampled passage. No editing captured PNGs. Record exact inputs, frame hashes, observed style/tones/reflections, continuity, and remaining faults in Git. For materials isolate light and tone; for shading isolate textures; change both only after separate effects are understood. A technical PASS, an image concept, a pixel difference, or lower normal RMS is not art acceptance.

Review dimensions: illustrated character, saturation/color hierarchy, cinematic lighting, depth, meaningful detail and overall consistency. Hard REWORK if photographic fine grain, gray flatness, muddy over-detail, uniform fog, mirror glare, plastic low-poly, camera-specific tricks, or lost painterly coherence. No weighted average can override any hard failure. Without comparable actual frames, NOT_RUN/BLOCKED; no art approval, Android performance, physical device, S02 or release claim. Owner acceptance remains unchanged.

## Next implementation

Use the same existing S01 street from café to North Passage. Implement the new profile through current producer/consumer contracts, not by forking the engine or overwriting baseline recipes. Verify shared material slots and embedded GLB textures separately, then run bounded matched Mobile A/B and inspect real frames in motion. Do not start another purely technical comparison loop without an artistic hypothesis. This file establishes the rule and authoring candidate, not an accepted render.
