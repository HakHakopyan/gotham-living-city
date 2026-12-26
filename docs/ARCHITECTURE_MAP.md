# Gotham — Architecture Map

**Живая карта системы · 26.12.2026 · S01 / PR #13**

Обозначения: **[CI]** — реализовано / имеются технические свидетельства CI; **[PART]** — частичная реализация или диагностический режим; **[NEXT]** — целевой контракт, ещё не принят. `[CI]` не означает художественную или физическую приёмку.

## 1. Карта всей системы

```mermaid
flowchart TB
    subgraph Author["GOTHAM LIVING CITY — основная репа"]
        direction TB
        D["World Definition<br/>география, наследование, семейства"]
        V["Visual Direction Lock<br/>неизменяемый эталон"]
        V --> N["Approved world contract<br/>versioned Definition"]
        D --> C["Go SDK / Pipeline Core"]
        C --> G["GRAC<br/>DAG, Mesh IR, сборка"]
        G <--> K[("CAS<br/>повторное использование")]
        M["Material Studio"] --> G
        H["Character Studio / wardrobe<br/>[PART] локальный авторинг и проверка контактов"] --> Q
        H -.-> B
        N -.-> H
        G --> B["Prepared assets + layout"]
        L["Lighting Studio<br/>[PART] эталон требует восстановления"] --> B
        B --> Z["city.zip<br/>data-only"]
        B --> R["Godot Mobile / Vulkan CI"]
        W["Weather Studio<br/>[PART] общий WeatherState"] --> R
        N -.-> M
        N -.-> L
        N -.-> W
        R --> Q["Quality<br/>кадры, SHA, проверки"]
        V --> Q
    end
    Z --> S["Android Storage Manager<br/>[CI] приватный CAS"]
    S --> A["Android Asset Factory<br/>[CI] Go / JNI"]
    A --> S
    S --> E["Android Render Agent<br/>[CI] Godot + IPC bridge"]
    E --> S
    S -.-> X["[PART] приватные релизы и review queue<br/>физический обмен требует проверки"]
    Q --> VER["REWORK / CANDIDATE<br/>не изменяет эталон"]
    classDef partial fill:#765221,color:#fff,stroke:#bf9755
    classDef target fill:#51446f,color:#fff,stroke:#9b89c7,stroke-dasharray:5 3
    class N,X target
    class W partial
```

Контентный центр — Gotham PR13. Остальные три репозитория — независимые Android-приложения. Стрелки показывают передачу данных/управление; пунктир — целевое подключение или обратная проверка, не новая зависимость исходников.

## 2. Definition → готовые ресурсы

```mermaid
flowchart TB
    subgraph Def["Декларативные данные"]
        CITY["City / District / Street"] --> PL["Placement<br/>ID, размеры, координаты"]
        F["Asset families<br/>architecture / vehicles / vegetation<br/>street furniture / characters / animals / surfaces"] --> P["Версионированный рецепт"]
        APP["Appearance<br/>material slots, style"] --> P
        PL --> RES["Resolve<br/>наследование отдельно от композиции"]
        P --> RES
    end
    RES --> DAG["GRAC / DAG<br/>ключ рецепта + зависимости"]
    DAG --> HIT{"CAS hit?"}
    HIT -->|Да| REUSE["Взять готовые байты"]
    HIT -->|Нет| BUILD["Go compile / assemble"]
    BUILD --> SAVE["Записать immutable ресурс"]
    SAVE --> CACHE[("CAS")]
    CACHE --> REUSE
    REUSE --> GLB["Prepared GLB<br/>normal, UV, slots"]
    GLB --> PACK["Layout + manifest + assets"]
    CITY --> GEO["Explicit surface polygons + fixed cameras"]
    GEO --> PACK
    OFF["Offline authoring<br/>Blender / texture tools<br/>только явно"] --> CACHE
    PACK --> ENGINE["Godot / Asset Factory consumer"]
```

Один DAG; кешируются и подкомпоненты, и целые сборки. Недостающий обязательный prepared ресурс → BLOCKED_ASSET. Definition/GRAC — сантиметры; GLB/runtime — метры.

В локальном runtime layout `geography` задаёт поверхности и открывает фиксированные камеры из `views`. Прямоугольная подложка и маршрут прежнего формата остаются за адаптером совместимости. GRAC собирает ресурсы, а Godot читает их размещение и географию из пакета. [Контракт локального предпросмотра](COMMANDS.md#data-driven-geography-local-review)

## 3. Художественный слой и погода

```mermaid
flowchart TB
    REF["Approved reference registry<br/>positive / negative / category roles"]
    REF --> N["Selected world Definition<br/>versioned appearance policy"]
    N --> BC["Локальная карточка детали<br/>разметка, замеры, материалы"]
    BC --> BW["Общий силуэт<br/>компоновка крупных узлов"]
    BW --> BA["Blender API и панель<br/>привязки, назначение материала"]
    BC --> WM["World Factory Blender MCP<br/>локальные команды для агента"]
    WM --> WL["Стенд Blender<br/>профиль, исходник, кандидат"]
    WL --> BR
    WM --> BW
    WM --> BQ
    WM --> BR
    BA --> BQ["Проверки деталей<br/>габариты и зазоры"]
    BQ --> BR["Локальное сравнение<br/>референс, исходник, кандидат"]
    BC --> BM["Контуры деталей на референсе"]
    SG["Один локальный SAM 2.1 на пользователя<br/>очередь масок Core ML"] -.-> BM
    BR --> BV["Проверка детали<br/>контур, ракурс и палитра"]
    BM --> BV
    BM --> MS["Залутать материалы<br/>вырезки и замеры цвета"]
    MS --> MP["Blender UV Project / Bake<br/>текстура на геометрии"]
    MP --> MA["Agisoft De-Lighter<br/>локальная обработка при необходимости"]
    MP --> MV["Blender<br/>сравнение текстур на том же UV"]
    MA --> MV
    MV --> BV
    BA --> CP["Blender<br/>кадры и видимые маски"]
    BM --> CR["Ruby<br/>сравнение цвета между деталями"]
    CP --> CR
    CR --> BV
    N -.-> M["Material Studio<br/>appearance recipes"]
    N -.-> L["Lighting Studio<br/>light profiles"]
    N --> WP["Профиль мира<br/>дождевые штрихи и рябь"]
    HG["Хост сцены<br/>физические зоны и объёмы укрытий"] --> W["Weather Studio Lab<br/>общая модель погоды"]
    M --> P["Подготовленные карты / параметры"]
    L --> P
    P --> G["Godot Mobile<br/>fixed world geometry"]
    W --> S["Единый WeatherState<br/>время, ветер, осадки,<br/>вода / снег на поверхности"]
    S --> RT["Адаптеры эффектов<br/>материалы, свет, осадки"]
    HG --> RT
    WP --> RT
    RT -.-> G
    G --> R["Фактические кадры<br/>A/B + движение"]
    R --> A["Art Quality Gate<br/>каждое погодное состояние"]
    REF --> A
    A -->|REWORK| N
    A -->|CANDIDATE| O["Отдельная приёмка владельца"]
    classDef target fill:#51446f,color:#fff,stroke:#9b89c7,stroke-dasharray:5 3
    class N target
```

The [local Blender tools](examples/reference-review/README.md) check the edited geometry and produce diagnostic frames for authoring. The [World Factory Blender MCP](examples/reference-review/README.md#use-the-world-factory-blender-mcp) exposes Definition inspection, geometry checks and fixed-camera reports for saved scenes. Every world declares its own complete canonical condition matrix and transition cases. Review every case before acceptance. The shared runtime consumes explicit state; implementation coverage and limitations are tracked in CURRENT_STATE. [World Authoring](WORLD_AUTHORING.md).

## 4. Сборка и проверки

```mermaid
flowchart TB
    SHA["Exact commit + component locks"] --> ROUTE["Go profile router"]
    ROUTE --> AS["Asset Build<br/>Go / CAS"]
    ROUTE --> ART["Art Production<br/>Go + offline Blender"]
    ROUTE --> ENG["Engine Integration<br/>Go + Godot"]
    ROUTE --> FULL["FULL<br/>неизвестный / смешанный impact"]
    AS --> PK["Verified prepared assets"]
    ART --> PK
    PK --> ENG
    FULL --> ART
    ENG --> CI["Import, tests, real Mobile frames"]
    CI --> Q["Technical evidence<br/>hashes / receipts / manifest"]
    PK -.-> GP["Локальная проверка GLB<br/>формат и паспорт"]
    GP --> PT["[PART] локальный плейтест Godot<br/>ввод, коллизии, маршрут"]
    PT --> QA["Отчёт ревью<br/>хеши, контрольные точки, кадры"]
    Q --> ZIP["Data-only city.zip"]
    Q --> VIS["Art review<br/>все условия"]
    VIS --> DEVICE["Отдельная device / owner acceptance"]
    DEVICE --> APK["APK Release<br/>только по явному запросу и gates"]
    CACHE[("Actions Cache<br/>tools / deps")] --> AS
    CACHE --> ART
    CACHE --> ENG
    IMM[("GHCR<br/>immutable prepared packages")] <--> PK
```

Точные профили — [AGENTS](../AGENTS.md). CI Linux; APK и данные города — разные поставки. Нет отдельного workflow для каждого нового документа, кадра или погодного эффекта. [Локальный плейтест](../tools/visual/gameplay_playtest/README.md) использует подготовленные сцену и персонажа через внешний профиль. Перед прогоном выполняет проверку GLB, а кадры привязывает к контрольным точкам.

## 5. Android: приватный обмен

```mermaid
flowchart TB
    subgraph Phone["Телефон — независимые APK"]
        S["Storage Manager<br/>единый владелец app-private CAS"]
        F["Asset Factory<br/>Go + JNI<br/>prepared-first"]
        R["Render Agent<br/>Godot runtime + bridge"]
        S -->|"verified job / refs"| F
        F -->|"verified city.zip"| S
        S -->|"read-only package FD"| R
        R -->|"verified report / captures"| S
        S -->|"explicit SAF export"| U["Пользователь"]
        CERT["Общий постоянный signer<br/>[NEXT] подтверждение на устройстве"] -.-> S
        CERT -.-> F
        CERT -.-> R
    end
    GH["GitHub<br/>[NEXT] приватные jobs / reports"] -.-> S
    S -.-> GH
    RELAY["Optional existing HTTPS Relay<br/>[PART] доверенный endpoint отдельно"] -.-> R
    R -.-> RELAY
    classDef target fill:#51446f,color:#fff,stroke:#9b89c7,stroke-dasharray:5 3
    class CERT,GH target
```

Никаких автоматических операций с Downloads. Политика retention — три последних автоматически управляемых активированных ревизии; сохранять ручные импорты, активные данные и отчёты. Обмен, обновление без потери данных, rollback и matching signer требуют физической приёмки. APK CI подтверждает сборку, не совместную работу на телефоне.

## Источники и поддержание карты

| Источник истины | Что определяет |
|---|---|
| [CURRENT_STATE](CURRENT_STATE.md) | Единственный актуальный указатель задачи / доказательств |
| [ARCHITECTURE](ARCHITECTURE.md) · [Component ICD](COMPONENT_BOUNDARIES.md) | Ответственность и допустимые зависимости |
| [Component lock](../components.lock.json) · [Unit lock](examples/submodules.lock.json) | Точные владельцы, версии, pins |
| [GRAC](RECURSIVE_ASSET_COMPILER.md) · [Pipeline Core](PIPELINE_CORE.md) | Компиляция и исполнение |
| [Storage](https://github.com/HakHakopyan/android-storage-manager/tree/d0215de699c617c8dca353e25128f2f59db84ef5858d3709ec3cfce3e16ec5e0) · [Render](https://github.com/HakHakopyan/android-render-agent/tree/06fa6c9e725396149a06a302ce45b4ddaec2507d9ee68c13431911886077bac8) · [Factory](https://github.com/HakHakopyan/android-asset-factory/tree/49229c2439abef94865999be3bb41d5b7ec4e9025453387f4b50dbfadfcaaa71) | Контракты приложений, сверенные HEAD |
| [Signing setup](ANDROID_SIGNING_MACBOOK.md) | Общий сертификат, без секретов |

Основа карты: Gotham `253a71f19648dbca31a89c003e73c0e46d0609f2`; content-specific world maps are selected through CURRENT_STATE. Схемы обновлять в том же инкременте при изменении границ, контрактов, потоков данных или подтверждённого статуса. Не вести здесь параллельный журнал, не копировать transient CI status, не заменять CURRENT_STATE и ADR. Минимум текста, преимущественно Mermaid.

