# Архитектура Gotham

Модульный монолит local_snapshot, Go Core — единственный оркестратор; Godot — runtime; Blender — отдельный offline producer. Нормативные контракты: [COMPONENT_BOUNDARIES](COMPONENT_BOUNDARIES.md), [GRAC ICD](RECURSIVE_ASSET_COMPILER.md), [ADR-0028](adr/0028-blender-free-assembly.md), [ADR-0029](adr/0029-ci-profiles.md). Проверенная реализация и ограничения: [CURRENT_STATE](CURRENT_STATE.md).

| Владелец | Исходники (ориентир) | Ответственность |
|---|---|---|
| architecture | tools/blender/old_01.baseline.json, test_architecture.py | Канонический регрессионный эталон геометрии, доменные инварианты |
| world_definition | world-definition/, sdk/worlddefinition/ | Типы, пресеты, наследование, декларативная география и рецепты |
| core / core.grac | sdk/cmd/gotham/, grac/ | Go DAG, отдельный пакет компилятора, рекурсивный CAS, сборка мешей и prepared GLB, профили |
| materials | assets/materials/, tools/materials/, material_adapter.py | Каталог, лицензии, исходные и обработанные карты, PBR |
| render | tools/blender/grac_bridge.py, build_old_01.py, build_material_lab.py; tools/visual/ | Offline material/UV/export, reference evidence, лаборатория и capture adapters |
| quality | валидаторы, tests/ | Независимые проверки, бюджеты, метрики |
| runtime | city/, engine/, shaders/, project.godot | Godot: импорт, визуализация, поведение, Android |
| central integration | tools/integration/, CI, lock-файлы | Точные версии, проверяемый GHCR transport, provisioning, доставка |

Точные владельцы, зависимости и версии определяют [components.lock.json](../components.lock.json) и [submodules.lock.json](examples/submodules.lock.json); каталоги не означают единое владение. Алгоритмы геометрии изолированы в core.grac, не в оркестраторе. Weather Studio — отдельный research, не production dependency.

## Целевой поток и границы

```mermaid
flowchart TD
    D[World Definition] --> C[Go GRAC: plan / resolve / assemble]
    A[Explicit Art Production: Blender and materials] --> G[GHCR: verified immutable prepared resources]
    G --> C
    C --> M[Prepared GLB and placement]
    G --> M
    M --> E[Godot: import / runtime / frames]
    G --> Q[Reference evidence]
    E --> Q
    Q --> P[Explicit APK Release]
```

Go выбирает профиль до установки инструментов. Asset Build не требует Blender/Godot. Engine Integration восстанавливает проверенные подготовленные ресурсы и запускает свежие проверки Godot. Missing/incompatible offline resource → BLOCKED_ASSET, а не неявный запуск Blender. Материалы, модели и эталонные кадры имеют отдельные ключи; проверять связь эталона с точными GLB и material hashes. Единицы Definition/Mesh IR — сантиметры, экспорт и runtime — метры.

## Реальный переходный режим
EC11 заменил Python-рецепт геометрии на GRAC; старый код удалён. EC16 подтвердил независимый подготовленный S01 consumer без Blender. Статический Go GLB exporter есть, но raw → prepared binding S01 и универсальное размещение сложных моделей не завершены. FULL и APK Release пока сохраняют свежий offline producer. CP02 автоматически сужает только проверенный cache-only scope с неизменной геометрией; неизвестные/смешанные изменения → FULL. Подробности и фактический статус в [CURRENT_STATE](CURRENT_STATE.md).

Сохранять канонические размеры/ID, S01 REWORK и этапные критерии. Техническая проверка не заменяет визуальную и физическую приемку.

## Adaptive Granularity
[ADR-0032](adr/0032-adaptive-asset-granularity.md): DAG nodes are reusable resources of any useful scale, not mandatory physical decomposition. Prefer complete parameterized assemblies; split only for practical independent reuse, variation, cost or behavior. Verified whole-node reuse avoids unnecessary child payload work. Definition, runtime meshes and transport packages have distinct boundaries. Follow the [GRAC ICD](RECURSIVE_ASSET_COMPILER.md); no stage or compiler changes implied.

## Cinematic World Lab (S01 diagnostic)
[ADR-0035](adr/0035-world-lab-cinematic.md) and [World Lab](WORLD_LAB.md) define view-independent Urban Gothic Noir and CIN01–CIN06. Existing component responsibilities and production pipeline remain unchanged. Prototype implementation and evidence pending.

## Current artistic authoring direction
[ADR-0037](adr/0037-stylized-noir-preview-first.md) / [Stylized Noir Art Bible](STYLIZED_NOIR_ART_BIBLE.md): existing GRAC mesh preview precedes artistic asset iteration; interactive selection and comparison are planned extensions of the same tool. No new compiler, renderer, pipeline or production scope.

## Product direction (ADR-0049)
[Product Direction](PRODUCT_DIRECTION.md) distinguishes generic multi-city engine, city-specific art direction, district policies and immutable reusable resources. Frozen legacy geometry/IDs remain regression evidence; no default old_01 art task. Camera observes world-space art, not drives it. No new dependency edge, renderer or release gate relaxation.

## Definition Independence (ADR-0053)
[DI-01–DI-10](DEFINITION_INDEPENDENCE.md): concrete city and asset Definitions are inputs at the composition boundary, not engine dependencies. Static source ratchet plus actual isolated SDK and Weather contract tests enforce a growing independent scope. Existing legacy dependencies remain reported migration debt, not a new permitted architecture.
