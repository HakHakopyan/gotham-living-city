# Noir_01 — текущее состояние World Factory

Проверено 26.12.2026 по рабочей ветке `feature/component-integration`. Предыдущие записи: [архив состояния](archive/CURRENT_STATE_2026-12-26.md); результаты и решения: [журнал](DEVELOPMENT_LOG.md), [приёмка](STAGE_VALIDATION.md). [Этапы](DEVELOPMENT_STAGES.md) остаются обязательными.

## Активная задача

**S01 / AD01 — REWORK.** Художественная цель — утверждённый Noir_01, постоянная география, независимость вида и согласованные погодные состояния. Мотоциклетный пилот завершён для текущего этапа по решению владельца. Продолжаем крупными межсемейными инкрементами. S02 и расширение города после приёмки.

<!-- active-direction:start -->
art_direction: stylized_noir
camera_contract: view_independent
legacy_asset: retired
active_task: AD01
world_contract: world-definition/noir_01/world-contract.md
world_contract_git_blob: 5de13c31260ef1cfc063a857b73b0c7f9386e0e2
<!-- active-direction:end -->

### Active world inputs (composition boundary)

| Role | Current file |
|---|---|
| Preflight policy (`WORLD_PREFLIGHT_POLICY`) | [first-street-preflight-policy.json](examples/first-street-preflight-policy.json) |
| Preflight review receipt (`WORLD_PREFLIGHT_RECEIPT`) | [first-street-preflight.json](examples/first-street-preflight.json) |
| Layout (`SELECTED_LAYOUT`) | [first-street.json](../world-definition/first-street.json) |
| Asset kit (`SELECTED_KIT`) | [stylized-noir.assets.json](../world-definition/stylized-noir.assets.json) |
| Existing runtime appearance (`SELECTED_STYLE`) | [stylized-noir.style.json](../world-definition/stylized-noir.style.json) |
| Prepared bindings (`SELECTED_BINDINGS`) | [street-factory-bindings.json](examples/street-factory-bindings.json) |
| Capture (`SELECTED_CAPTURE`) | [capture_first_street.gd](../tools/visual/capture_first_street.gd) |

These are the existing runtime inputs, not an assertion that the new authoring profile is wired. Resolve all pins through the existing locks and preflight; use a fresh output directory. Review status and stage gates are unchanged.

## Подтверждённое и ограничения

| Область | Состояние / доказательства |
|---|---|
| Авторинг | [Правила](WORLD_AUTHORING.md), [пайплайн](ART_PIPELINE.md), [каталог инструментов](ART_TOOL_CATALOG.md). Локальные пилоты Mac опубликованы в рабочей ветке. [Фасад, курьер, взаимодействие](examples/noir-authoring-review/README.md): материалы и примерка остаются кандидатами; риг новой сетки не проверен. Meshy V7.5 — кандидат. |
| Источники и сборка | [GRAC](RECURSIVE_ASSET_COMPILER.md), [пилот источников](examples/source-intake-batch/README.md). Подготовленные входы, хеши и CAS. Нет универсальной свежей генерации сложных органических форм или автоматической приёмки. |
| Погода | [Переходы](examples/live-weather-review/README.md) и [атмосферный пилот](examples/atmospheric-weather-review/README.md) — локальные Compatibility-диагностики. Проверка всех утверждённых погодных состояний и реального Mobile остаётся обязательной. |
| CI на `795093913c9471b1dd13407d17deceaa6a9ffe4e` | [SDK](https://github.com/HakHakopyan/gotham-living-city/actions/runs/51858806966), [Godot](https://github.com/HakHakopyan/gotham-living-city/actions/runs/51858806980), [prepared integration](https://github.com/HakHakopyan/gotham-living-city/actions/runs/51858806903) PASS. [Lighting](https://github.com/HakHakopyan/gotham-living-city/actions/runs/51858806956) FAIL — недоступны закреплённые эталоны. После этого SHA новые проверки должны быть выполнены отдельно. |
| Android | Технические диагностические сборки есть. Физические Mobile, IPC актуальной пары, WallpaperService, Glyph, тепловой режим и батарея требуют отдельной проверки. См. [репозитории и версии](REPOSITORY_MAINTENANCE.md). |

## Ближайшая работа

1. Восстановить проверенный источник эталонов Lighting Studio; отсутствующие доказательства остаются BLOCKED.
2. Продолжить авторинг на имеющихся исходниках, расширять референсы при недостатке ракурсов. Сверить внешний вид, риг, одежду и контакты персонажей в Character Studio.
3. Подготовить ресурсы, собрать стабильную улицу существующим GRAC/CAS и повторить реальные кадры/движение по полной матрице погодных условий. Новая художественная или физическая приёмка пока не получена.
