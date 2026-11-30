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

## Целевая архитектура большого постоянного мира
ADR-0013 и ART_DIRECTION §11 задают долгосрочную цель 100–500 тыс. зданий как определения, а не активные меши. World Definition (будущий независимый компонент, интеграция через PR #13) хранит две независимые иерархии: город/район/улица/экземпляр и категория/семейство/модель/вариант. Resolver выдаёт детерминированную спецификацию; существующий Core строит DAG, а специализированные builders формируют общие ресурсы и LOD offline. Никакого второго оркестратора. Постоянные ID и пространственная привязка отделены от состояния мира.

```mermaid
flowchart TD
 W[World Definition] --> S[Resolved specs]
 S --> C[Existing Core DAG]
 C --> B[Domain builders and shared assets]
 B --> R[Render: offline LOD and export]
 R --> Q[Quality: bounds, budgets, evidence]
 Q --> P[Versioned chunk manifests]
 P --> G[Runtime: bounded active set]
 E[Weather and simulation state] --> G
```
Целевая схема, не реализованный pipeline. Геометрия и материалы адресуются по содержимому и версии; placement и mutable state не входят в ключ геометрии, если не влияют на неё. Чанки с устойчивыми ID, общими ресурсами и ограничением памяти; видимый набор и экранный размер определяют LOD, переходы с гистерезисом. Погода через общие параметры и возможности объектов. Не создавать уникальный материал или узел на каждое окно. Метрики и LOD ориентиры — ART_DIRECTION §11; реальные пределы определяются профилированием на устройстве. Текущий S01, граф зависимостей, lock, бюджеты и gates не меняются. Стриминг/массовое размещение только на разрешённых последующих этапах.
