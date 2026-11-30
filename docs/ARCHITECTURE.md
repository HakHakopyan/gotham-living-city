# Архитектура Gotham

Модульный монолит, один репозиторий local_snapshot. Нормативные контракты: [COMPONENT_BOUNDARIES](COMPONENT_BOUNDARIES.md); точное владение и версии: [components.lock.json](../components.lock.json).

| Владелец | Исходники (ориентир) | Ответственность |
|---|---|---|
| architecture | tools/blender/architecture.py, old_01_geometry.py | Геометрия, фасады, UV |
| materials | assets/materials/, tools/materials/, material_adapter.py | Каталог, лицензии, PBR |
| render | Blender build scripts, tools/visual/, fit_lighting.py | GLB, камеры, кадры, Lighting Studio |
| quality | валидаторы, tests/ | Независимые проверки и метрики |
| core | sdk/ | Go CLI, DAG, выполнение, journals |
| runtime | city/, engine/, shaders/, project.godot, export_presets.cfg | Godot, поведение, Android |
| central integration | tools/integration/, CI, lock-файлы, глобальная документация | Provisioning, совместимость и доставка APK |

Каталоги могут содержать файлы нескольких владельцев. Точное владение задаёт lock/ICD, не таблица.

## Поток сборки

```mermaid
flowchart TD
    I[Central integration: lock + toolchain] --> C[Core: DAG]
    C --> A[Architecture]
    C --> M[Materials]
    A --> R[Render: Blender / GLB]
    M --> R
    R --> V[Runtime: Godot import and frames]
    R --> Q[Quality: evidence checks]
    V --> Q
    Q --> P[Central integration: signed APK + manifest]
```

Это поток данных/исполнения, не граф разрешённых импортов. Art: проверенные карты → свежие GLB и Blender PNG → handoff. Engine: те же ресурсы → Godot import/тесты/кадры → APK, manifest, SHA-256. Lighting: neutral/warm/night, locked reference, 24 sweep frames и независимый actual на профиль; не меняет runtime автоматически. Toolchain: переиспользуются проверенные архивы, не результаты проекта.

Подробности: [PIPELINE_CORE](PIPELINE_CORE.md), [COMPONENT_INTEGRATION](COMPONENT_INTEGRATION.md), [LIGHTING_STUDIO_ICD](LIGHTING_STUDIO_ICD.md).

Scope — old_01, S01. Нет утверждённого внешнего resolver, автономных репозиториев, полной изоляции workspaces или общего кеша результатов. Не заявлять приемку обоев, графики или батареи. Следующие этапы — по [DEVELOPMENT_STAGES](DEVELOPMENT_STAGES.md), решения — [ADR](adr/README.md).

## Послойный визуальный контроль A–E
```mermaid
flowchart LR
    GLB[Validated GLB] --> A[A: clay geometry]
    A --> B[B: PBR same neutral lighting]
    B --> C[C: day/night lighting]
    C -. planned .-> D[D: reflections and atmosphere]
    D -. planned .-> E[E: camera and grading]
    A --> Q[Quality evidence]
    B --> Q
    C --> Q
    Q --> CI[Existing CI artifacts and manifest]
```
Render управляет параметрами в одной импортированной сцене; Core декларирует файлы и порядок; Quality проверяет идентичность GLB/камер/нейтрального света, PNG, хеши, стабильность и формирует лист; Central CI публикует доказательства. A–C — первая реализация; D/E ещё не реализованы. Отдельные сервисы, режимы CLI и компоненты не нужны. Существующий runtime и продуктовые gates не меняются. [ADR-0008](adr/0008-layered-visual-evidence.md).

## Reference-to-Realtime (целевое функциональное разделение)
Content Authoring (architecture/materials) → Reference Studio (render/Cycles) → Bake & Transfer (render/materials) → Godot Mobile (runtime) → Cinematic Studio (логическая постановка runtime/render) → Quality evidence. Это распределение обязанностей, не новый граф импортов и не заявление о реализованном bake pipeline. Общие механизмы не зависят от ID здания; индивидуальность задаётся рецептами. Cinematic Studio не реализует материалы, погоду или физику света. Центральный Core остаётся оркестратором. [ADR-0012](adr/0012-reference-to-realtime.md).
