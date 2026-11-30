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

## Universal Material State (ADR-0009)
```mermaid
flowchart TD
    C[Materials catalog IDs] --> P[Material-specific wetness profiles]
    P --> B[Runtime SurfaceState: explicit mesh-name binding]
    B --> F[old_01 facade]
    B --> V[Future vehicle or kiosk: registered materials]
    B --> R[Godot renderer: existing PBR]
    R --> Q[Quality: same-view dry/wet evidence]
```
Material IDs, source maps, profiles and licenses принадлежат materials; instance binding и влажность — runtime; сравнимые кадры — render/quality. Одна реализация для всех типов объектов; сейчас только S01 hero использует её в продукте. [ADR-0009](adr/0009-object-agnostic-material-state.md). Без новой географии и переноса на prod.

## Переиспользуемые фасадные модули — ADR-0010

```mermaid
flowchart LR
    G[Facade Kit: pure Python component library] --> R[Building recipe: old_01]
    G --> N[Future building-specific recipe]
    R --> M[Material groups and UV]
    N --> M
    M --> GLB[Blender GLB]
    GLB --> Godot[Godot Mobile renderer]
```

Геометрические компоненты размещаются в `tools/blender/facade_kit.py`, каждый рецепт задаёт собственный силуэт/план/фасады/ритм. Материалы и визуальные состояния независимы от модуля; kit не знает о Godot, времени суток и погоде. [Полный контракт и примеры](ARCHITECTURE_KIT.md), [ADR-0010](adr/0010-reusable-facade-grammar.md). До приемки S01 новые здания — только fixtures, не в городе.

## Facade socket assembly (ADR-0011)

```mermaid
flowchart TD
    P[Architecture: versioned profiles] --> C[Portable facade assembly: IDs + sockets]
    C --> G[Deterministic mesh groups and anchor metadata]
    G --> B[Blender scene and GLB export]
    B --> M[Manifest with sockets, edit-only .blend markers]
    B --> R[Godot: imported GLB, unchanged runtime geometry]
```

Типы сокетов `facade`, `opening`, `fixture`; соединение пока реализовано только для `facade` на одной стороне. Исходная геометрия и материалы не содержат действий подключения или источников света. См. [ARCHITECTURE_KIT](ARCHITECTURE_KIT.md) и [ADR-0011](adr/0011-facade-sockets-and-profiles.md).
