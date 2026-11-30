# Gotham Facade Kit — параметрические детали для разных зданий и проектов

Статус: первый реализованный контракт в S01, художественная приемка PENDING; [ADR-0010](adr/0010-reusable-facade-grammar.md). Это не библиотека готовых фотореалистичных фасадов и не генератор целого города.

## Структура

```text
tools/blender/architecture.py       — геометрический sink (координаты/вершины)
tools/blender/facade_kit.py         — независимые строительные модули
tools/blender/old_01_geometry.py    — рецепт конкретного здания (этажи, ритм, occupancy)
assets/materials/catalog.json       — реальные material IDs и PBR-карты
engine/materials/surface_state.gd   — общая влажность/оптическое состояние
tools/blender/build_old_01.py       — сборка в GLB + Blender review
```

**Компонент не является зданием.** `window_row`, `entrance_portal`, `cornice_bands`, `service_vent`, `vertical_rib`, `stepped_parapet` принимают размеры, материал-группы и положение. Рецепт решает, сколько этажей, где витрины, каким должен быть цоколь и почему одно здание коммерческое, а другое промышленное. Не копировать `old_01_geometry.py` для нового дома.

## Минимальный переносимый пример

```python
from architecture import Architecture
from facade_kit import WindowDetail, compose

groups = {}
model = Architecture(14.0, 17.0, groups)  # размеры другого здания, метры
compose(model, [
    {"type": "window_row", "params": {
        "side": 0, "low": 4.0, "high": 7.7, "wall": "IndustrialBrick",
        "detail": WindowDetail(frame_group="Steel", sill_group="Sandstone"),
        "openings": [(-2.2, 4.5, 1.5, 2.2, "DarkGlass"),
                     (2.2, 4.5, 1.5, 2.2, "WarmGlass")]}},
    {"type": "cornice_bands", "params": {
        "bands": [(15.0, 0.16, 0.28)], "material": "Sandstone"}},
])
# groups: batched vertices/faces for downstream GLB or another renderer
```

`type` из закрытого белого списка; `params` соответствует публичной сигнатуре. Никаких eval/произвольных импортеров. `WindowDetail` определяет геометрические размеры и именованные группы. Материалы и лицензию импортёр должен сопоставить с проектным каталогом. Совместимый sink реализует `w`, `d`, `box`, `poly`, `facade_box`, `face_point`; чистый Python можно переиспользовать вне Gotham, но versioned wheel/package и отдельный репозиторий пока не выпускаются.

## Художественная грамматика

- **Общее:** точные строительные размеры, UV-метры, соединения, материалы, допустимые профили, бюджет геометрии; деталь пригодна в нескольких объектах и эпохах.
- **Индивидуально:** назначение здания, габарит и этажность, набор модулей, их масштаб/расположение, стиль эпохи, тёплые окна, местная история ремонта. Универсальность не равна визуальной одинаковости.
- **Отдельно:** архитектурная геометрия, физические PBR/material IDs, погодные эффекты и Lighting Studio. Смена погодного состояния не изменяет mesh/географию.

## Тесты, статус, следующий релиз

`python3 -m unittest discover -s tools/blender -p 'test_*.py'` проверяет детерминированность, корректные грани, отказ неверным рецептам и **два здания других размеров**. Blender референс/GLB и реальные Godot кадры подтвердят, что old_01 не изменился вследствие чистого рефакторинга. Перед художественной реализацией концепта новые детали добавляются в `facade_kit` и затем комбинируются в `old_01`; никаких уникальных скопированных модулей. Полный каталог дизайнерских элементов, сложные карнизы, балконы, high-poly bake, внешнее распространение библиотеки и профилирование мобильной видеокарты — дальнейшие этапы, не DONE.

## Component sockets + profiles v1 (ADR-0011)

`facade_profiles.json` хранит именованные версионированные настройки геометрии (не PBR). `facade_assembly.py` выполняет декларативную сборку `id/profile/params/attach` без Blender-зависимости; Blender вызывает `old_01_geometry.build_geometry(..., component_metadata=...)`, затем сохраняет socket descriptors в `assets/generated/manifest.json` и размещает editor-only `SOCKET__...` empties **после** GLB экспорта. Элементы имеют одинаковую схему сокетов, но разные собственные функции геометрии. Точки крепления существуют и у портала, вентиляции, окон, карнизов, ребёр и парапета.

### Сборка с привязкой

```python
from architecture import Architecture
from facade_assembly import load_profiles, assemble

groups = {}
arch = Architecture(20, 25, groups)
metadata = assemble(arch, [
    {"id":"entry", "profile":"portal_urban_01", "params":{"side":0,"center":-2}},
    {"id":"service", "profile":"louver_service_01",
     "params":{"side":0,"u":0},
     "attach":{"to":"entry","socket":"lintel_top","offset_u":2,"offset_z":.3}}
], load_profiles())
# geometry is emitted to groups, socket metadata is structured for Blender.
```

Socket: `name`, `kind` (`facade`, `opening`, `fixture`), `side` (0–3), локальные `u,z,depth` в метрах, глобальный в системе Blender `position_m: [x,y,z]`, `normal: [x,y,z]`. Поддерживается только крепление нового фасадного элемента к существующему `facade` socket на той же стороне; `opening` и `fixture` пока являются контрактными точками для будущих деталей/светильников, не создают объектов автоматически. Перенос в другую систему координат выполняет адаптер экспортера, не изменяя исходный контракт.

Тесты `python3 -m unittest discover -s tools/blender -p 'test_*.py'` проверяют 6 типов, два разных envelope, deterministic output, связи, отклонение неверных профилей/сокетов и JSON handoff. Снимки B/Godot и сравнение GLB обязательны; зелёный CI не означает художественную приемку. Не делать из профиля здания — здания остаются индивидуальными recipe.
