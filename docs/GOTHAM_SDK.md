# Gotham SDK — архитектура Go-инструментария

Актуализация EC11–EC16 / CP02: [CURRENT_STATE](CURRENT_STATE.md), [GRAC ICD](RECURSIVE_ASSET_COMPILER.md), [CI profiles](COMPONENT_CI.md). Ниже — действующие команды и сохранённые этапы развития; исторические планы не означают, что возможности не реализованы.

## Цель и решение

SDK обслуживает текущий S01, не заменяет этапы разработки города. Один CLI на Go, небольшие адаптеры Python/bpy и GDScript. Не переписывать существующие Blender/Godot API. Начать с работающих контрактов и проверок; добавлять инструменты только при конкретном измеримом узком месте. Никаких внешних сервисов, новых платных API или секретов для v0.1.

## Анализ рисков и архитектурные решения

| Область | Решение | Как проверяем |
|---|---|---|
| Масштабирование | Один стабильный ID на объект, отдельно revision, размещение и состояние приемки; граф зависимостей между модулями и зданиями | Дубликаты, неизвестные зависимости и циклы запрещены |
| Моделирование | World Definition/GRAC, reusable nodes и prepared assets; cm в определениях, metres at GLB/runtime; origin/pivot, интерфейсы стыковки и UV; Blender — сложное offline производство | Собираем эталонное здание из модулей, проверяем стыки, глубину, нормали, UV, LOD и силуэт |
| Материалы | Общие PBR-карты, tile/trim sheets, отдельные карты AO/normal, контролируемая цветовая среда; лицензия, исходный URL и SHA-256 | Сначала закрепить утвержденные хеши, затем кешировать; не дублировать карты в памяти без измерений |
| Сборки | Отделить fast/art/engine/full, строить только затронутые зависимости; план с хешами исходников; отдельные журналы и артефакты | Негативные тесты графа и инвалидации; измерить холодный/теплый прогон и долю cache hits, не заявлять ускорение без замеров |
| Кеш | Будущий ключ: хеш команды, фактического toolchain/OS/архитектуры, профиля рендера, всех прямых/транзитивных входов и утвержденных байтов материалов; выходной manifest и хеш каждого файла | При cache miss/повреждении пересобрать. Не кешировать секреты, не доверять артефактам из чужого PR; повторная чистая приемочная сборка исключает кеш результатов |
| Хранение | В Git — спецификации, генераторы, lock-файлы, схемы, журнал; большие проверенные GLB/текстуры/эталоны — GHCR с immutable digest; .blend — источник отдельного offline producer. В Actions — временные результаты, PNG, отчеты | Проверяем SHA и ссылки; истекший артефакт не является утвержденным источником |
| Визуальный контроль | Общие камеры, фиксированный свет/настройки, реальный Mobile/Vulkan, 12 PNG, контактный лист, отдельный экспертный вердикт | Проверка размеров, декодирования, вариативности, хешей, камер/рендерера. Не применять один SSIM как критерий красоты; сравнивать одинаковый движок и сцену |
| Оптимизация | Использовать автоматические Mesh LOD Godot, shadow meshes, ручные HLOD и упрощенные материалы там, где это оправдано; не писать собственный decimator заранее | Силуэт на фиксированных расстояниях, количество поверхностей, треугольники, видеопамять и время GPU на устройстве |
| Безопасность | read-only Actions, без публичных ключей; команды без shell из непроверенного manifest; ограничить пути, время и ресурсы процессов | Проверки обхода путей/симлинков, лимиты, отказ при ошибках |
| Приемка | REWORK / BLOCKED / CANDIDATE отдельно от технического PASS. Повторный аудит и чистая сборка до передачи APK. Ни одно состояние в реестре само по себе не разрешает релиз | Документированные два прогона и визуальное заключение, затем тест на телефоне. S02 закрыт до приемки S01 |

Источники практик: [Godot import configuration](https://docs.godotengine.org/en/4.5/tutorials/assets_pipeline/importing_3d_scenes/import_configuration.html), [Godot HLOD](https://docs.godotengine.org/en/4.5/tutorials/3d/visibility_ranges.html), [GitHub artifacts](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflow-artifacts), [GitHub caching](https://docs.github.com/en/actions/concepts/workflows-and-actions/dependency-caching).

## Реализовано в ядре

- sdk/registry.json: версия контракта, текущий этап, версии toolchain, asset ID, revision, review state, входы, зависимости, GLB, габариты и бюджеты.
- sdk/cmd/gotham: Go 1.23, стандартная библиотека, без сторонних Go-зависимостей; проверка реестра, план, граф и source_key. Source_key учитывает перечисленные входы, конфигурацию и транзитивные зависимости, но не является безопасным ключом кеша готового билда (нет фактических хешей загруженных материалов и среды).
- Проверка отчета геометрии по бюджету реестра и соответствия байтов GLB. Не заменяет Python GLB validator, который считает геометрию.
- Проверка 12 PNG, их хешей, вариативности и общей камеры/GLB; сопоставление рендерера и драйвера. Не заменяет художественный анализ и не проверяет совпадение световых моделей.
- Генератор имени APK из version/name и номера запуска/попытки. Команда подключена к Android workflow после прежних проверок подписи/манифеста; фактическое имя подтверждалось в предыдущих clean runs (STAGE_VALIDATION); APK теперь только по явному запросу.
- Локальные адаптеры запуска текущих скриптов для old_01; engine требует ранее созданные материалы/GLB/рендеры, Godot с реальным дисплеем, Python с Pillow. Full — пока план, а не команда автоматического релиза.
- Отдельный SDK CI с race/vet и unit/contract tests на Ubuntu 24.04; macOS — исторические проверки. GRAC cold/warm/import, подготовленный статический GLB и профильный asset proof проверяются отдельно. Арт и engine используют те же валидаторы.

## Команды

Из корня репозитория:
```sh
cd sdk
go test -count=1 -race ./...
go vet ./...
go build -o gotham ./cmd/gotham
./gotham check
./gotham stage
./gotham plan old_01 fast
./gotham plan old_01 art
./gotham plan old_01 engine
./gotham plan old_01 full
./gotham run old_01 art
./gotham run old_01 engine
./gotham verify-budget old_01
./gotham apk-name 61 2
./gotham review-verify ../build/artwork ../build/godot-review ../build/visual-review/visual-metrics.json
```

Переменные GOTHAM_BLENDER, GOTHAM_GODOT, GOTHAM_PYTHON позволяют указать локальные исполняемые файлы. На Mac — путь к соответствующему бинарнику .app. GOTHAM_ROOT — явный корень репозитория. Текущий интеграционный producer обслуживает только old_01; GRAC поддерживает рекурсивный CAS и DAG с проверенными пакетами, но не универсальную производственную сборку всех типов города. Не запускать одновременно art/engine, использующие одни и те же выходные каталоги.

## Историческая очередь SDK01+ (поддержка S01, не новый этап города)

1. SDK01: ядро, тесты, интеграция с текущими артефактами. Приемка — Linux/macOS CI, отрицательные тесты, повторный запуск; реальный review bundle run 61.
2. SDK02: реестр модулей, схема параметров архитектуры (модуль, размер, sockets, материал, seed), перенос функций окон/арок/карнизов в общую библиотеку, изолированные выходные каталоги. Никакого S02 до приемки S01.
3. SDK03: разделить jobs на art/engine/full; добавить безопасный content-addressed кеш с закрепленными хешами ресурсов, source-key и manifest результатов; замеры времени до/после. Включить генератор имен APK и фактическую проверку архива.
4. SDK04: визуальный набор регрессий, сопоставление кадров с approved baseline, журнал дефектов и привязка вердикта к конкретному SHA и хешам PNG; автоматическое выполнение агентом только при доступной оркестрации. Не выдавать APK при REWORK.
5. SDK05: Material Studio и Mesh Optimizer — AO/normal bake, общие текстуры, LOD и анализ draw calls. Использовать нативные инструменты прежде собственного кода.
6. SDK06: Performance Lab — структурированные измерения на Android, сравнение A/B; затем City Composer только после S04.

Не реализовывать сервер, БД, визуальный редактор или AI API, пока CLI и плоский реестр достаточны. В следующей итерации S01-r3 применить общие архитектурные модули для доработки здания по фактическому review run 61.

## Material Studio / shared catalog
See [MATERIAL_LIBRARY.md](MATERIAL_LIBRARY.md). S01-r4 introduces pinned source maps, deterministic albedo variants, eight versioned material definitions and shared Blender/Godot parameters for the hero asset. Cache, standardized material 3D previews and cross-building deduplication remain planned. All initial entries REWORK; verify real frames before acceptance.

## Pipeline Core v1
See [PIPELINE_CORE.md](PIPELINE_CORE.md). Executable task profiles now centralize art, engine, review and lighting diagnostics; `run` compatibility commands delegate to the core. Local checkpoint resume validates bytes and does not replace clean acceptance. Full Android signing/export and human approval remain outside the core. CI integration is pending validation.

### Content-independent job (ADR-0052)
The generic `pipeline job plan|run|resume MANIFEST` command uses existing Core and explicit versioned task declarations without any city registry. The `ci verify-asset` command now takes an explicit proof manifest or catalog and baseline; the current product selection remains separate. Unit tests use independent synthetic data. See [commands](COMMANDS.md) and [ADR-0052](adr/0052-content-independent-pipeline-contract.md).
