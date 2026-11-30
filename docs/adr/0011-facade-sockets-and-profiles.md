# ADR-0011 — Sockets и параметрические профили компонентов фасада

30.11.2026 · S01 · Accepted as architecture direction (реальная CI/визуальная приемка отдельно) · architecture/render · base `01fe5b0f9cdbe490e9c03da88e23bd708eecda81`.

## Контекст
После ADR-0010 все фасадные элементы имеют единый вызов генерации, но не имеют общего контракта крепления, именованных точек и версионированных наборов размеров. Для повторного использования нужны независимые assembly data, а не ручная подгонка каждого компонента в Blender.

## Решение
- **architecture** выпускает `facade_assembly.py` (чистый Python, без bpy/Godot, относительный к geometry sink) и `facade_profiles.json` schema 1. Профиль: `{type, version, params}`; `type` из белого списка ADR-0010. Запись элемента: `{id, profile, params[, attach]}`. Все ID стабильные, уникальные внутри сборки.
- Все компоненты возвращают одинаковый descriptor: `id,profile,profile_version,type,params,sockets`. Каждый socket имеет `name,kind,side,u,z,depth,position_m,normal`. `kind=facade|opening|fixture`, стороны 0–3, метры, Blender Z-up. `position_m` и outward normal вычисляются geometry sink, а не вручную рисуются.
- `attach={to,socket[,offset_u,offset_z]}` относится к уже построенному элементу, только к `kind=facade` на той же стороне. Сначала проверяются ID, профили, типы и совместимость, затем вычисляются конечные параметры геометрии и единым `compose` выполняются меши. Для полноширинных элементов горизонтальная перестановка недопустима. `fixture` даёт будущую точку для фонаря, но не пытается автоматически создать фонарь.
- `old_01` использует общие профили для входного портала и сервисных вентиляционных решёток; остальная геометрия сохраняет исходные операции и может мигрировать по этапам. Blender собирает только существующие mesh groups, а **после экспорта GLB** создаёт `SOCKET__...` empties в редактируемом `.blend`; socket metadata записывается в `manifest.json`. Empties не входят в мобильный GLB, камеры/география не меняются.
- Профили определяют только геометрические параметры и именованные группы. PBR/material-ID, weather, lighting, LOD остаются у других владельцев. Ни одного нового здания в runtime.

## Альтернативы и последствия
- Ручная подгонка в Blender — слишком трудоёмко, нет формальной проверки совместимости.
- Произвольные Python callbacks/eval — небезопасны для рецептов и невозможны для версионированного источника.
- Включение тысяч runtime sockets в GLB — дополнительные узлы и draw/lifecycle риски; вместо этого используем source/manifest и .blend editor-only markers.
- v1 намеренно ограничена фасадными плоскостями и привязкой через `mount`. Боковые/угловые связи, multi-surface и универсальные сокеты транспорта потребуют следующей версии; не утверждать, что всё это реализовано.
- Сохранить исходные размеры old_01 и GLB budgets. Проверить source tests (2 разных зданий, все 6 типов), negative cases, Blender asset/manifest, реальные Godot кадры, полный CI/clean repeat и телефон. `prod` не менять.

## Ссылки
[ADR-0010](0010-reusable-facade-grammar.md), [ARCHITECTURE_KIT](../ARCHITECTURE_KIT.md), [COMPONENT_BOUNDARIES](../COMPONENT_BOUNDARIES.md), [STAGE_VALIDATION](../STAGE_VALIDATION.md). GitHub PR branch `feature/s01-facade-sockets`.
