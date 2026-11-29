# Журнал проверки этапов Gotham

Правила и критерии: [DEVELOPMENT_STAGES.md](DEVELOPMENT_STAGES.md). Краткая хронология и причины решений: [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md); крупные решения: [ADR](adr/README.md). Записывать результаты после реализации и повторной проверки. Не отмечать DONE по одному успешному CI.

## S00 — исходная техническая база

- Дата: 29.11.2026.
- Статус: PARTIAL (конвейер и прототип подтверждены, именование APK открыто).
- Ветка: feature/blender-pipeline; [PR #5](https://github.com/HakHakopyan/gotham-living-city/pull/5).
- Проверенный SHA: 2fd29e64eb25ea9f3a08e89dbfbbc4e17b7f20e8.
- Первая проверка: [CI #56](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46258978816) success; Blender artwork, GLB, Godot tests, APK export.
- [APK](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46258978816/artifacts/15308808708); [Blender review](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46258978816/artifacts/15309142795).
- Устройство: пользователь прислал реальные скриншоты v0.5. В режиме PBR и orbit краткий тест 15 с показал 46,6 FPS / 21,5 мс среднего интервала; статическая память движка 49 МиБ. При лимите на скриншотах 30 FPS. Температура, батарея, p95/p99, GPU time не измерены.
- Повторная независимая чистая сборка по новому регламенту: не проведена. Художественная приемка: не пройдена. WallpaperService отсутствует.
- Открытый технический долг: реализовать уникальные имена APK в CI и подтвердить содержимое архива; правило записано, предыдущее изменение workflow было заблокировано.
- Следующий разрешенный этап: подготовка S01, с обязательным закрытием именования перед публикацией новой версии.

## S01 — эталонное здание

- Статус: IN_PROGRESS.
- Ветка feature/s01-hero-building; исходный SHA 0883e209bc018637a6ef6b8a05d88c86e8775a2b. Ревизия S01-r2: настоящие углубленные окна, стрельчатые арки, контрфорсы, крыша с центральной башней; исправлены направления нормалей и положение карнизов (271f8a4). P06/P07: захват шести кадров Godot Mobile/Vulkan с параметрами камер из GLB manifest, проверка 12 PNG и контактный лист (e332747). Первый CI нового здания ещё не подтвержден; техническая и художественная приемка открыты. Именование APK, запеченные детали и LOD остаются открытыми.
- 29.11.2026: реально скачан и визуально проверен архив Blender review из [успешной сборки v0.5 №56](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46258978816/artifacts/15309142795), файлы day.png/night.png. Это исходная модель, НЕ новый S01. Ночной рендер показывает читаемые рамки и тени, теплое/холодное освещение; дневной подтверждает чрезмерно регулярную сетку фасада, повторяющуюся грубую каменную фактуру, однообразные оконные вставки, непропорционально массивные подоконники, гладкую кровлю и слабую проработку входа. Итог: baseline art rejected; визуальный ориентир для исправлений. Рендеры текущей новой геометрии, LOD, повторная проверка и приемка владельцем еще не подтверждены.
- Обязательная проверка визуального качества: получать реальные PNG из артефактов каждой кандидатной сборки, сравнивать три одинаковых ракурса день/ночь с предыдущей версией и кадрами Godot; фиксировать дефекты силуэта, окон, материалов, UV, освещения и композиции. Автоматические численные проверки изображения отдельно от художественного заключения. Не заменять просмотр PNG логами или сгенерированным концептом. Если визуальный артефакт недоступен, статус AWAITING_REVIEW; не переходить к S02.

## Регламент визуального конвейера — 29.11.2026

Краткое описание P01–P10 и статусы: [ART_PIPELINE.md](ART_PIPELINE.md#краткий-регламент-визуального-ci-29112026). Последовательность: ресурсы → Blender → геометрия → PNG Blender → импорт Godot → PNG Godot → метрики → визуальный анализ → повторная проверка → APK и физическая приемка. Перед выдачей владельцу обязательный вердикт CANDIDATE. REWORK — доработать без запроса установки; BLOCKED — зафиксировать причину.

Проверено непосредственно: архив v0.5 №56 скачан, day.png и night.png распакованы и открыты агентом; визуальное заключение выше подтверждено просмотром. В новой S01 шесть ракурсов/состояний предусмотрены в генераторе, но CI ещё не выполнен. Автоматический съём Godot и метрики пока в плане. Визуальный анализ не заменяет финальную проверку на Nothing Phone (3).

## SDK01 — инструментарий поддержки S01

- Статус: IN_PROGRESS, отдельная ветка feature/s01-sdk от f7f1b2e3bce2b0a79f750a8af758bf7cca3129bc. Не изменяет порядок S01–S07.
- S01-r2 [run 61](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46264294372): реальные 12 кадров опубликованы; [визуальный отчет](https://github.com/HakHakopyan/gotham-living-city/pull/6#issuecomment-7256169679) REWORK. Не выдавать APK пользователю. Следующий арт-результат — S01-r3, после технической проверки SDK.
- Реализован Go CLI: реестр, DAG, source fingerprints, режимы планирования и локальные адаптеры, проверка геометрических бюджетов, PNG/хешей и камер, генератор имен APK. Добавлена интеграция в арт CI и отдельные тесты SDK. Результат CI и повторная проверка пока не получены.
- Кеш результатов, общая библиотека модулей, LOD/baking, полная автоматизация художественного анализа и устойчивое хранилище утвержденных ресурсов остаются открытыми задачами.
- Критерии SDK01: Go тесты и vet на Linux/macOS, реальные проверки артефактов в арт CI, проверенное имя APK; отдельный повторный прогон без смягчения критериев. Документ: [GOTHAM_SDK.md](GOTHAM_SDK.md).

## SDK02 / S01-r3 — модульная геометрия и стабилизация кадров

- Статус: IN_PROGRESS. Ветка feature/s01-sdk-r3 от cb4719355dc602fa52d607e0917c429d85402475. S01-r2 — REWORK.
- SDK01: [тесты Linux/macOS](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46265881748) и [Godot checks](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46265881764) прошли. Полный run 62 на момент начала работ ещё экспортировал APK; фактическое имя архива не подтверждено.
- Базовые r2: 48 736 треугольников, 88 512 вершин, 7 примитивов, 7 647 204 байта GLB. В run 61/62 GLB одинакового SHA, но кадры Godot отличаются. Причина не подтверждена: [аудит](https://github.com/HakHakopyan/gotham-living-city/pull/7#issuecomment-7256402459).
- Изменения: Architecture и отдельный рецепт old_01 без bpy; предзапусковая проверка размеров проёмов, нормалей открытого остекления, индексов и предварительного бюджета. Удалены невидимые задние и боковые грани стекла, изменены пропорции окон и акценты первого этажа. Канонический габарит и ID сохранены. Реестр включает новые зависимости. Godot capture задаёт параметры AA, экспозиции, света явно, ждёт 24 кадра и сравнивает два снимка через 4 кадра по уменьшенному RGB; предел MAE 0,5 из 255 — начальный технический порог, не художественный критерий. Записывает сведения о GPU и освещении. Межсборочная воспроизводимость ещё не подтверждена.
- Проверка: первичный CI и повторная проверка ожидаются. Сравнить экспортированные треугольники с 48 736; лимиты не повышать. Проверить реальные кадры, особенно открытое стекло и силуэт. Повторно проверить на чистом checkout того же SHA. Не выдавать APK и не переходить к S02 до визуального заключения, повторной проверки и физической приемки.
- Открытые задачи: общие материалы/запекание AO и normal, LOD, полноценный кеш с хешами внешних ресурсов, межсборочный компаратор, автономный художественный анализ.

## SDK / Material Studio — S01-r4

- Статус: IN_PROGRESS / REWORK. Ветка feature/s01-material-studio от 97bf3a4d54f5c06d21d41c3f556c2c8a84786e00.
- Run 63: [CI](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46268822460), [12 кадров](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46268822460/artifacts/15313561167). 43 616 треугольников (-10,5% против 48 736), 79 392 вершины, 7 примитивов, GLB 7 324 596 байт. Проверка стабильности внутри запуска прошла; между чистыми сборками ещё не доказана. APK экспорт на момент проверки не завершен. Художественный результат REWORK.
- Проверены реальные исходные карты в runtime archive 15313500990: девять SHA-256 и размеры (кирпич/камень 1024×512, асфальт 1024×1024). Исходный камень имеет средние RGB 138,85 / 123,49 / 80,24, кирпич 60,60 / 59,95 / 46,55 (sRGB 0–255). Это не физическая отражательная способность. Причина части цветового перекоса — исходная карта, а не только свет.
- Реализован Material Library: восемь определений с ID/revision/state, единые параметры Blender и Godot, сохранение исходников, калибровка albedo, проверка каталога и хешей, лист карт. У всех материалов REWORK; плитка и дополнительные варианты, 3D material test scene, общий кеш/текстуры, AO и LOD ещё не реализованы. [Регламент](MATERIAL_LIBRARY.md).
- Критерии: тесты каталога и обработки, CI и фактические новые PNG, повторная валидация на чистом checkout; отсутствие цветовых/геометрических регрессий, прежние бюджеты. Не переходить к S02 и не выдавать APK для установки без приемки.

## Material Lab — проверка материалов вне здания

- Статус: IN_PROGRESS / REWORK. Ветка feature/s01-material-lab от 33eb4edb3a2e7fc8c758a624e93c1217d0fb1daf. S01 остаётся текущим этапом.
- Run 64: быстрые проверки Godot и SDK Linux/macOS пройдены, Blender и 12 кадров Godot/Blender опубликованы. [Контактный лист](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46270281275/artifacts/15314191420) и реальные swatches просмотрены. Камень и кирпич стали нейтральнее, цветовой перекос заметно уменьшился; в Godot сохраняется плоский свет, повторяемость фасада, зернистая фактура и простые оконные панели. Художественный вердикт REWORK. APK в момент проверки ещё экспортировался.
- Реализован Material Lab: общий Blender material adapter, один spec для камер/масштаба/трёх световых режимов, 16 sample meshes, общий sample GLB, три кадра каждого движка, проверка фактических привязок материалов и SHA, метрики цвета на плоских образцах и парные PNG. Лабораторные ресурсы исключены из Android export. CI и визуальная проверка новой реализации ещё не подтверждены.
- Критерии: 8 ID / 16 мешей, корректные хеши, 6 непустых PNG, идентичный spec, Mobile/Vulkan, отсутствие sample GLB в APK, прежние проверки здания и повторная валидация. Сравнить реальные образцы до изменения каталога. Не объявлять физическую цветометрию, художественную приемку или готовность обоев по одному CI.

## Lighting Studio — нейтральная калибровка S01

- Статус: IN_PROGRESS / REWORK. Ветка feature/s01-lighting-studio от 80070d83d52a362214ac245e45a9acba39c8a1bd. [Материальная лаборатория #65](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46271297917/artifacts/15314412227) прошла рендеры и сравнение, SDK Linux/macOS и Godot checks success; APK job cancelled, причина не установлена. [Визуальный аудит](https://github.com/HakHakopyan/gotham-living-city/pull/10#issuecomment-7257953308): Godot значительно светлее Blender на непрозрачных образцах, ночное свечение передаётся ближе. Нейтральные средние RGB: кирпич 83,56→137,89; известняк 107,71→171,93; сланец 69,27→109,69; асфальт 60,76→94,09.
- Реализован отдельный быстрый Lighting Studio: повторное использование точно проверенных ресурсов #65, 24 реальных тестовых кадра с независимым изменением ambient/key/fill и совместным светом, подбор факторов в linear RGB, контроль на двух материалах вне обучающего набора, повторный рендер фактического кандидата отдельным процессом, отчёт и сравнение. Это диагностический запуск без сборки Android, не замена полной чистой приемке.
- Критерии экспериментальной проверки: фактическая ошибка четырех fit-материалов уменьшается более чем на 15%, средняя ошибка двух holdout-материалов не ухудшается более чем на 2 уровня RGB. Проверить реальные PNG и отдельно теплое/ночное освещение. Численный вердикт не является художественным одобрением. До подтверждения не переносить факторы в рендер здания.
- CI, повторная валидация и фактические показатели нового инструмента ожидаются. См. [LIGHTING_STUDIO.md](LIGHTING_STUDIO.md). S02 не начинать.

## Pipeline Core v1 — единое управление инструментами S01

- Статус: IN_PROGRESS. Ветка feature/s01-pipeline-core от c96a76db62022932e93638ae206fc0dc924f6b49. S01 остаётся REWORK; не переходить к S02.
- Аудит: ранее локальный CLI не запускал Material Lab и Lighting Studio, а CI содержал дублирующие цепочки команд. Идентификаторы и бюджеты были в реестре, но отсутствовали контракты задач и журнал исполнения.
- Реализован Go DAG: fast/art/engine/review/lighting, проверка зависимостей и единственного владельца выходных файлов, реальное исполнение существующих адаптеров, атомарный журнал со статусами/хешами/ошибками, блокировка рабочего каталога, консервативное возобновление, диагностика устаревших входов/выходов. Legacy run делегирует ядру. Art, engine и lighting CI вызывают общий CLI; прежние проверки GLB, материалов, кадров и Android подписи/манифеста остаются обязательными.
- Ограничения: только old_01 и единый workspace; нет внешней БД/брокера, общей системы кеша, параллельной сборки объектов, автоматического художественного одобрения. APK export остаётся во внешнем CI. Технический PASS не означает принятия S01.
- Проверка: тесты графа, сбоя, возобновления и безопасности путей; реальные fast и plan на Linux/macOS, затем интегрированные art/engine/lighting. Повторный запуск чистого SHA и анализ фактических артефактов обязательны. Результаты CI новой версии пока не получены. [Регламент](PIPELINE_CORE.md).

## Central integration v0.6.0 — все компоненты

- Статус: IN_PROGRESS, feature/component-integration, база 7ab33d0ac8388031d0e0ed624d17b0e15fed837f. S01 остаётся REWORK.
- Физическое выделение репозиториев заблокировано: текущий интерфейс GitHub не предоставляет создание репозиториев. Реализована переходная схема local_snapshot без ложных внешних релизов. Компоненты: architecture, materials, render/lighting, quality, core, runtime; версии, зависимости, Git blob IDs, SHA-256 resolved manifest; проверка всех владельцев исходных файлов, циклов, версий и изменённых байтов.
- CI art/engine сравнивает точный набор компонентов; SDK и lighting проверяют тот же lock. Итоговый APK 0.6.0-integration, versionCode 6, прежний package ID. Manifest связывает центральный SHA, два полных журнала, GLB, рендеры/метрики, SHA-256 APK. Ранее существующие проверки подписи, ABI, манифеста сохранены.
- Критерии: unit/contract tests на Linux/macOS, полный успешный CI, проверка фактического APK архива и имени, повторная чистая валидация. Художественная и физическая приемка отдельно. Новая сборка и результат lighting пока не подтверждены. [Регламент](COMPONENT_INTEGRATION.md).

## Правила границ и восстановление центральной сборки

- Владелец утвердил сохранение одного репозитория с жёстким разделением ответственности. Обязательный ICD: [COMPONENT_BOUNDARIES.md](COMPONENT_BOUNDARIES.md); ссылка добавлена в AGENTS.md. Физическое выделение отложено, новые компоненты не размывают существующие границы.
- Run 68: SDK Linux/macOS и Godot checks success; artwork failure из-за curl exit 28 при получении ambientCG; APK skipped. Подробности и исправление в BUILD_TROUBLESHOOTING.md.
- Следующая интеграционная проверка: использовать только ранее проверенные исходные карты с точными lock SHA-256, заново построить все производные ресурсы и пройти неизменённые проверки. Новая ревизия материалов и core фиксируется в components.lock.json. Не путать перенос исходников с кешированием результатов сборки.
- S01 остаётся REWORK. После успешной интеграции и проверки фактического APK продолжить Lighting Studio, AO/normal baking, отражения и LOD на эталонном здании. Не переходить к S02 до обязательной приемки.

## Lighting Studio — устранение сбоя типизации

- Run 70: восстановление девяти исходных CC0-карт прошло; artwork success, 43 616 треугольников, 79 392 вершины, GLB 7 429 780 байт. SDK Linux/macOS, Godot checks success. APK job cancelled на engine_import, экспорт не выполнялся.
- Lighting Studio run 5 cancelled: подтверждён SCRIPT ERROR Array → Array[String] в capture_lighting_sweep.gd:99. Исправлены оба присваивания массивов, в том числе ветка actual candidate. Состояние REWORK, никаких новых параметров освещения до реального рендера. См. BUILD_TROUBLESHOOTING.md.

## Central integration — run 70, частичная техническая база

- [Art #70](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46282660720) success; [Blender review](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46282660720/artifacts/15318318547), [art journal](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46282660720/artifacts/15318189347). Фактический checkout SHA 8697d53c4ea4a3fd7e8025c38c34f2ddf913af0e; HEAD 7d004ca5ffc6f70e1cf86e48c10e2722c6301756. Реальные Blender PNG просмотрены: повторяемый фасад, плоские окна и простая крыша; REWORK.
- [Engine journal](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46282660720/artifacts/15320012946) подтверждает handoff PASS, engine_import RUNNING до отмены job. Сканирование Godot включило офлайн .blend, дублирующий GLB и PNG из build/. Причина зависания пока гипотеза; исключено сканирование build/ через .gdignore перед импортом, runtime GLB/PBR и все проверки сохранены. Core 0.1.2; Render 0.1.1 исправляет типизацию Lighting Studio. Проверка нового HEAD ожидается. APK и повторная чистая валидация не подтверждены. S01 REWORK, S02 запрещён.

## Central integration — baseline #71 and atmospheric lighting

- [Full integration #71](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46286405927) success (two attempts); SDK Linux/macOS, Godot and Lighting Studio #6 success. Repeat attempt 2 APK [artifact 15323041468](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46286405927/artifacts/15323041468) downloaded: gotham-v0.6.0-integration-build71-r2.apk, 93 471 596 bytes, SHA-256 8e078cadf43921537bbef609558a0db7fcacdd23204f489332fbeb3a84e15fec matches checksum and manifest. PR merge source 65875f70435d0263ea6cdbde288ca6b20a4c3837; head 21224ff132b3bbc0479b77edb5a37e38d378f5a3. GLB 43 616 tris / 79 392 verts / 7 429 780 bytes; SHA e9cdfb947ef7f27464c128e0b4d79e55d8a2b7b7ad56b8b6eb6927a78358b8be. Technical baseline only.
- [Actual repeat neutral-light result](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46286405920/artifacts/15322846296): fit error 48.3967→1.6700 (-96.55%); holdout 35.8498→14.0528; factors ambient 1.0, key 0.2, fill 0.7. Prior attempt report 39.48→7.42 differs, so cross-run quantitative reproducibility remains open. Actual before/after and hero comparison [15323116045](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46286405927/artifacts/15323116045) inspected: improved material match; bronze still bright, hero night too flat/dark, windows luminous panels, monotonous facades. S01 REWORK.
- Next experiment: independent neutral/warm/night matrix, each exact same lab GLB, locked Blender reference for its profile, shared spec colors/intensities, 24 actual frames plus fitted rerender. Preserve catalog emission at profile scale; add per-emissive-material error guard (+2 RGB) and clipping growth guard (+2 percentage points per channel) to existing fit/holdout gate. No runtime changes. Contract schema 2 identifies profile and actual settings; old diagnostics remain historical. SDK, actual new CI and repeat comparison pending.

## Atmospheric profiles #72 — balanced selection follow-up

- [Full integration #72](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46296189474) success, SDK Linux/macOS, Godot and three Lighting Studio jobs success. APK artifact 15323459341 downloaded and CRC/SHA-256 checked: gotham-v0.6.0-integration-build72-r1.apk, 93 471 652 bytes, fd57f388b0179cf62aae0d10fd38a9f5d75d749735140638d919798b57b075f1; manifest source checkout 63c338b6cb200c7ebcb62b61d33dbdee91a32327. No device approval.
- Actual matrix [#7](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46296189457) PNGs inspected and baseline/candidate SHA verified: neutral 39.48→7.42 REWORK (glass amber/cool regression, slate 4.77→23.44), warm 29.88→7.33 CANDIDATE under old gate (slate 2.81→19.86, dark glass 13.79→20.60), night 32.15→1.27 CANDIDATE under old gate (existing amber red channel fully clipped). Artifacts 15323544451, 15324590902, 15324451598. Hero sheet 15323558696 inspected: night facade lacks fill and depth, panels of glowing glass, repetitive detail; REWORK.
- Next change: explicit versioned selection policy, every material <=2 RGB regression, preserve existing mean/clip guards, rank feasible predictions and report violations otherwise. Candidate bytes and policy SHA bound into actual verification; all sweep PNG hashes rechecked. Formal ICD. No product changes, new tests/CI/actual repeat evidence pending. No S02.

## Central integration #73 — технический baseline и аудит скорости

- [Full integration #73 attempt 1](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46297589662), SDK #12 Linux/macOS, Godot #122 и Lighting Studio #8 success. HEAD `178ba3095778302cf5cae4f3936050f5f0247e4e`; checkout `51a34163d5232ec59b12855e4c30c0a5603b2072` подтвержден source-commit.txt и checkout log. Скачан фактический [APK artifact 15325460004](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46297589662/artifacts/15325460004), ZIP SHA-256 fd3b7c3d0eed1b4e6a4031cf2ac682cfb826ecf4c0c15c23479f25cce4f39df8, CRC OK. APK gotham-v0.6.0-integration-build73-r1.apk, 93 472 149 bytes, SHA-256 1875f6bd0f52ad7e08597062fe9c01c9a3d7aa086570dbe74ea309bec777514d совпал с SHA256SUMS и integration manifest; APK CRC OK, AndroidManifest.xml присутствует, реально только arm64-v8a, CI apksigner v2 true, badging package org.livingcity.artpipeline v0.6.0-integration/code6. Повтор этого SHA пока не подтвержден.
- Фактически скачаны runtime 15325130366, Blender 15324479398, visual 15324368478 и lab 15324413344; все 13 evidence SHA-256 из integration manifest совпали; art 6/6 PASS, engine 7/7 PASS, GLB 43 616 tris / 79 392 verts / 7 429 780 bytes, SHA e9cdfb947ef7f27464c128e0b4d79e55d8a2b7b7ad56b8b6eb6927a78358b8be. Реальный контактный лист 6 пар Blender/Godot просмотрен: Godot night по-прежнему темный/плоский, светящиеся панели окон, повторяемый фасад и простая крыша; дневные фактуры требуют глубины. S01 REWORK.
- [Lighting Studio #8](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46297589721): скачаны neutral 15324652684, warm 15324865363, night 15324479023, CRC и SHA архивов, profile identity, baseline, candidate JSON, actual PNG и все 24 sweep hashes на профиль сверены; before/after листы реально просмотрены. Policy s01-balanced-materials-v1. Neutral 48.3967→1.6700, holdout 35.8498→14.0528, CANDIDATE; warm 29.8791→22.8908, holdout 17.7101→17.3980, REWORK (slate 2.8054→7.0760, нарушение +2 RGB); night 32.1487→1.2711, holdout 30.5058→10.1460, CANDIDATE, но preexisting amber red clipping 100%. Neutral соответствует #6 repeat, но отличается от #7 39.48→7.42; нестабильность окружения/кадров остается открытой. Это только лабораторные вердикты, не переносить факторы в filmic runtime.
- По новой задаче владельца: начать оптимизацию времени CI. [CI_OPTIMIZATION.md](CI_OPTIMIZATION.md) — измеренный baseline #73 (artwork 228 с + apk 225 с, без очереди), подробные времена, приоритеты, протокол повторной проверки. C01 распараллеливает только independent OS provisioning и verified Blender archive setup, не изменяя checks, версии или component files. Четыре локальных regression tests PASS; реальный CI нового workflow и повторная чистая валидация ожидаются. S01 остается REWORK; не переходить к S02, не просить установки, отдельно продолжить разрешенный диагностический A/B после проверки.


## CI optimization C01/C02 — provisioning and verified vendor cache

- #74 artwork success, provisioning 15 s (prior 77 s), artwork 220 s (prior 228 s); different mirror/network and render timing make causal gain unproven. SDK #13 macOS failure exact checksum CLI error documented in BUILD_TROUBLESHOOTING.md, Ubuntu cancellation not interpreted as Linux test failure. Full APK #74 still running at preparation; do not interrupt or infer its result.
- C02 central vendor archive lock/cache and portable SHA-256 verification prepared with 13 offline Linux regression tests PASS (exact blobs); see CI_OPTIMIZATION.md. Real CI, cold/warm net benefit, clean repeat and device/art approval unconfirmed. No project outputs cached, no domain component edits, no runtime/lab parameters changed. S01 REWORK; S02 remains forbidden.


## Run #74 — completed technical evidence (prior to C02)

- [Integration #74 attempt 1](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46299578863) success, Godot #123 and Lighting #9 success, SDK #13 macOS failure as above (so not full green CI). HEAD `ad484172dfce296628a9a67ab238fffe8442e8f5`, checkout `25a9b8d345d7f6831837bb2cfdf6050f75f2950f` confirmed in actual source-commit and checkout log. APK [artifact 15325487214](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46299578863/artifacts/15325487214) downloaded; archive SHA-256 f020208ed75147ec76f015d2fd37c9e51a451df1e7d696c4de23f6cbbad6e1e3 and CRC match. gotham-v0.6.0-integration-build74-r1.apk 93 472 145 bytes, SHA-256 5b37f5732b2dd0b38caab4364e2c4beb5733b61ac0c9ee1a4a2453e9fc8aa9b4 matches actual bytes, SHA256SUMS and integration manifest; APK CRC OK, AndroidManifest.xml present, only arm64-v8a, CI apksigner v2 true, package org.livingcity.artpipeline v0.6.0-integration/code6. No physical device approval or repeated clean build of this SHA.
- Runtime 15324909338, Blender 15325836546, visual 15325896480, lab 15324974644 downloaded and CRC checked, all 13 evidence hashes match manifest; art 6/6 PASS, engine 7/7 PASS. GLB remains 43 616 tris / 79 392 verts / 7 429 780 bytes; SHA e9cdfb947ef7f27464c128e0b4d79e55d8a2b7b7ad56b8b6eb6927a78358b8be. Actual 6-pair contact sheet reviewed: darker flat night facade with glowing window panels, repetitive windows/roof, shallow daytime detail, S01 REWORK.
- [Lighting #9](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46299578871) downloaded neutral 15324864347, warm 15325088387, night 15325511401. ZIP digests/CRC, candidate/baseline/actual hashes, profile metadata and all 24 sweep hashes per profile match. Actual before/after sheets viewed. Neutral 39.4831→30.1176 fit, 25.5452→24.6925 holdout, REWORK (slate/amber/cool regression); warm 36.7750→2.3915 fit, 25.7530→10.0766 holdout CANDIDATE; night 32.1487→1.2711 fit, 30.5058→10.1460 holdout CANDIDATE, preexisting red clipping amber 100%. Neutral and warm differ from #8 despite unchanged component sources; numerical reproducibility remains open. Do not copy lab factors to runtime. No S02, no installation request.
- C01 baseline #74 full job duration sum 396 s (220 artwork + 176 apk) vs #73 453 s; 57 s observed gain across different environments, not causal proof. APK export incl validation 56 s, engine Core 50 s, Godot/templates 17 s. C02 first real CI and repeat still pending.

## C02 — повторная чистая проверка #75, attempt 2

- [CI #75 attempt 1 и 2](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46300673884) success; SDK #14 (Linux/macOS), Godot #124 и Lighting #10 success. HEAD `da9879ececaeb09b86a8f6fa3aaf4d55cb699479`, фактический checkout обеих jobs attempt 2 `be53a72370a0154ee57edcd08a17853806f7f134`, совпадает с source-commit.txt и integration manifest.
- Фактически скачан [APK archive 15326462806](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46300673884/artifacts/15326462806), ZIP SHA-256 8d4046ea7bc2ea75d4ee6978c812ec2851e148b1e2aa7ca60c6c3519724871a5; APK gotham-v0.6.0-integration-build75-r2.apk, 93 472 881 bytes, SHA-256 a62fcb13c318c7736e462711bb1e047648376a3f2c9a937503ba41b3ef40f30b совпал с SHA256SUMS и manifest. CRC archive/APK OK, AndroidManifest.xml присутствует, arm64-v8a only, CI apksigner v2 true, badging package org.livingcity.artpipeline v0.6.0-integration/code6.
- Runtime 15326437287, Blender 15326327811, visual 15326635984, lab 15326680871 реально скачаны; все пять ZIP digests/CRC и 13 manifest evidence hashes совпали; resolved-components byte-identical; art 6/6 PASS, engine 7/7 PASS. GLB 43 616 tris / 79 392 verts / 7 429 780 bytes, SHA e9cdfb947ef7f27464c128e0b4d79e55d8a2b7b7ad56b8b6eb6927a78358b8be. Все три toolchain archive hits проверены SHA-256 по lock; generated outputs заново собраны.
- Реальные 6 пар hero и 3 lab comparison PNG просмотрены: Godot night остаётся темнее/площе Blender, окна светятся панелями, кровля и фасад повторяемы; материалы Godot светлее, бронза ярче. S01 REWORK, физическая приемка NOT_RUN. Это повтор полной интеграции, не повтор отдельной Lighting Studio #10; численная воспроизводимость lighting остаётся открытой.
- Замеры C02: provisioning/cache overhead 70 → 47 с, сумма двух jobs 439 → 524 с; см. [CI_OPTIMIZATION.md](CI_OPTIMIZATION.md). Технический повтор подтверждён; сквозное ускорение не доказано. Не просить установки, не начинать S02.

## #76 — проверка документационного коммита, baseline C03

- [Full integration #76 attempt 1](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46303062820), SDK #15 Linux/macOS, Godot #125 и [Lighting #11](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46303062802) success. HEAD `3a3a2b484362c509510f3894e460f0d57961abde`, checkout `69baca2d42618ac0783a67ad986d59173c649671` совпадает с source-commit.txt, manifest и checkout logs. В #76 менялась только документация; это не clean repeat нового SHA.
- [APK archive 15327416084](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46303062820/artifacts/15327416084) скачан, SHA-256 5001979306e87fe784401596b744a095a2f0858bd68af9bbc4cabc0a179bfe2c. gotham-v0.6.0-integration-build76-r1.apk, 93 472 881 bytes, SHA-256 f20a26c792a662119fce37ea779429bfe6b8212a88bd440034cd9f6c1b692297 совпал с SHA256SUMS и manifest; ZIP/APK CRC OK, AndroidManifest.xml присутствует, arm64-v8a only, CI apksigner v2 true, badging org.livingcity.artpipeline v0.6.0-integration/code6.
- Runtime 15326673206, art 15327236026, Godot 15326996493, visual 15326971525 и lab 15326966606 скачаны; SHA всех архивов совпали с Actions metadata, CRC OK, все 13 manifest evidence hashes совпали, resolved manifests byte-identical; art 6/6 PASS, engine 7/7 PASS. GLB 43 616 tris / 79 392 verts / 7 429 780 bytes SHA e9cdfb947ef7f27464c128e0b4d79e55d8a2b7b7ad56b8b6eb6927a78358b8be. Реальный hero contact sheet просмотрен: Godot night темнее, недостаточная глубина и выраженные светящиеся панели; фасад/крыша повторяемы. S01 REWORK.
- Lighting #11: реально скачаны neutral 15326423923, warm 15326289773, night 15326756583, CRC/ZIP SHA, profile identity, candidate JSON, actual/baseline PNG и 24 sweep hashes на профиль сверены, before/after листы просмотрены. Neutral 39.4831→30.1176 fit / 25.5452→24.6925 holdout REWORK; warm 36.7750→2.3915 / 25.7530→10.0766 CANDIDATE; night 26.4680→21.9401 / 24.3034→23.9519 CANDIDATE, amber red clipping 100% preexisting. Night отличается от #9 32.1487→1.2711 при неизменных доменных исходниках; cross-run instability remains open. Никакого переноса lab factors.
- #76 cache hit и SHA-256 на все три архива подтверждены логами. Toolchain overhead 59 с, art 199 с + apk 258 с = 457 с, без очереди; [CI_OPTIMIZATION](CI_OPTIMIZATION.md). C03a профилирование подготовлено, 5 локальных fixture tests PASS; реальный C03 CI и repeat pending. Не начинать S02, не просить установки.

## S01-r5 — visual-first experiment

- Причина: владелец показал фактический APK #75 на Nothing Phone (3): 30 FPS с лимитом, 51 MiB static memory; старые процедурные здания, плоские окна, монотонный силуэт, мало объёма. Не считать технические метрики визуальной приемкой.
- Ветка feature/s01-cinematic-facade, база c5e5ba494ec49e642e9034673bccc7f1669d643f; CI оптимизации развивается независимо. Изменения непосредственно в ассете old_01: более толстые глубокие переплёты, меньше холодных/горящих окон, доминирующий центральный пролет, вертикальные пилоны, входной навес, пояса, два балкона и фронтон. Сохраняются канонические ID, координаты, размеры основного объёма, семь групп материалов и исходные бюджеты.
- Scene-specific night_window_scale=0.48 в manifest: Blender reference и runtime bind используют один параметр, каталог и Material Lab не изменены. Hero capture использует более контрастную собственную filmic световую постановку; это НЕ перенос коэффициентов Lighting Studio и НЕ изменение глобального света города. Камера приложения стартует у old_01 при доступном GLB, существующие orbit/street сохранены; тесты безопасного наружного маршрута.
- Сравнение: прежние три контрольных ракурса и day/night. Новая геометрия и свет меняются совместно, поэтому эффект отдельных факторов пока не изолирован. Проверки CI, реальные кадры, повторная чистая валидация и device/art approval PENDING. S01 REWORK. Не выдавать за готовый кинематографичный результат без просмотра.

## S01-r5 — решение по художественному направлению / N01

- CI #78 [46306002575](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46306002575), SDK, Godot, Lighting Studio завершились success на HEAD 05191e70316bfc0772eccd3d651c7356a478656d. Не утверждать повторную валидацию и проверку APK без соответствующего evidence.
- Владелец отклонил замковый характер здания; предыдущий просмотр реальных Blender кадров #78 выявил стрельчатые повторяемые проёмы, пирамидальную крышу и дворцовую симметрию. S01 REWORK по стилю, независимо от технического CI.
- Владелец просит самостоятельное художественное направление, объединяющее Gotham и Max Payne. [ART_DIRECTION](ART_DIRECTION.md) v1.0 задаёт стиль Urban Gothic Noir и план N01–N07. Это художественная спецификация, не готовая модель и не изменение технических/физических gates. N01: перестройка формы old_01; затем N02–N04. Новые рендеры/повторная проверка/приемка PENDING. Не переходить к S02.

## S01-12 — Layer Evidence A–E
- Владелец одобрил послойное сравнение. [ADR-0008](adr/0008-layered-visual-evidence.md), ART_DIRECTION §9, архитектура и ICD. Реализованы диагностические A/B/C с существующими тремя камерами и Godot Mobile/Vulkan. D/E NOT_IMPLEMENTED. Существующие Blender/Godot кадры и тесты не удалены.
- Добавлены fixture-тесты проверки хешей, неполных кадров, несопоставимого света, неверного ассета и ложного статуса D; Go test декларации DAG. CI публикует лист и метрики, central manifest фиксирует новые evidence hashes. База 1dc80ed7760afb45e763f784316eca51610517a7, PR #14. Реальный CI/кадры, clean repeat и оценка стоимости PENDING. Геометрия/материалы/runtime не изменены; N01 остаётся REWORK и следующим художественным шагом.

## Шаблон записи следующего этапа

- ID / дата / статус:
- Ветка / PR / базовый SHA / проверенный SHA:
- Заявленные критерии и фактические результаты:
- Первая проверка: команды, CI, результат, ссылки:
- Повторная проверка: чистый checkout, команды, CI, результат, ссылки:
- Ревью: независимое или самопроверка; найденные ошибки и исправления:
- Артефакты, точные имена, SHA-256, место хранения:
- Физическое устройство, версия ОС, настройки и методика:
- Художественное сравнение и подтверждение владельца:
- Неизмеренные параметры, ограничения, открытые дефекты:
- Решение о переходе и следующий разрешенный этап:


### 30.11.2026 — S01-r5 / #78: проверенный baseline, N01 snapshot подготовлен (REWORK)

- PR #14: HEAD f7713ce0f37da10a1da52836b0dcc83b1ea49c4d, base c5e5ba494ec49e642e9034673bccc7f1669d643f; [#78 attempt 1](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46306002575), PR head 05191e70316bfc0772eccd3d651c7356a478656d, фактический checkout ca4497e6311894bbbc6d740baee6e04e612317b7. Это не CI текущего HEAD. SDK/Godot/Lighting на прежнем SHA success.
- Скачаны исходные ZIP #78 (Blender 15328306075, Godot 15328441279, visual 15328446260, APK 15328571151) и #75 visual 15326635984. SHA256 всех пяти ZIP совпадают с Actions digests. Все 12 PNG #78 совпадают с visual-metrics; GLB и manifest согласованы между Blender, Godot и APK; журналы art/engine TECHNICAL_PASS, все tasks PASS, хеши совпадают с central manifest. GLB: 45 088 triangles, 82 344 vertices, 7 primitives, 6 embedded images, 7 533 104 bytes. SHA256 e1b039fdb20c3b98f80917fa7e27d2ffc71034cbabb8f5847543b8e4c7ff3091.
- APK: 93 504 497 bytes, SHA256 8c5529895f439f83562d540ebff2b1eb6a7684d6b542b9de7185e8f2f0350100; локально ZIP CRC PASS и только arm64-v8a, package org.livingcity.artpipeline по badging, signature v2 true по фактическому логу job 141482412420 (не независимый локальный apksigner). Не кандидат и не выдаётся.
- Реально открыты contact sheets #75/#78 и полный Godot night_2 #78. #78 снижает яркость и количество горящих окон, добавляет центральные вертикали и балконы; всё ещё замковый силуэт, много одинаковых стрельчатых проёмов и пирамидальная крыша, первый этаж похож на дворцовый, окна даже в Godot выглядят однородными световыми плоскостями. Day показывает ту же проблему без зависимости от света. S01-r5 REWORK; не исправлять это одним светом. Это software Vulkan hero scene, не Android GPU/уличная сцена.
- Actions branch listing и commit runs: на f7713ce0f37da10a1da52836b0dcc83b1ea49c4d и bee1c4574a16b6a224334d90f38bbb14ee6315cf нет зарегистрированного запуска; layer-contact-sheet/metrics A/B/C не получены. Не считать #78 подтверждением ADR-0008. HEAD не перемещён, никакие workflows не отменены.
- N01 draft code 016bc3c787f404f188b3733ae26bdf61ce93dd77: локально 6/6 тестов exact source blobs, 23 890 source triangles, 7 named groups; все glazing quads, outward normals, flat roof cap 31 м. Source estimate не равна GLB validation. Сохраняются canonical old_01 23×25×29 м, материал IDs, прежние камеры, существующие бюджеты. Фактический Blender/Godot day/night и A/B/C, сравнение #78, GLB, APK, clean repeat и phone approval PENDING. S01 REWORK/BLOCKED для нового visual evidence, N02 и S02 закрыты.

### 30.11.2026 — N01: независимый CI trigger (PENDING)
- [PR #14](https://github.com/HakHakopyan/gotham-living-city/pull/14), HEAD до публикации f7713ce0f37da10a1da52836b0dcc83b1ea49c4d. REST PR mergeable=false, mergeable_state=dirty, merge_commit_sha=null; branch runs: только #78 и соответствующие прежние SDK/Godot/Lighting, active=0, queued=0. Это конфликт PR, не лог упавшего job. Вероятная причина отсутствия pull_request runs — невозможность merge checkout; причинность будет проверена запуском push.
- N01 snapshot 3ed7b11b04aa4f143ce4d5fe7e3f007ba41c95af: добавлены только scoped push triggers в существующие четыре workflow, без изменений шагов, gates, кешей, prod/других веток; старые triggers сохранены. Проверить checkout == head для push, все реальные артефакты и повтор. PR конфликт остается, объединение веток не производится. Ни A/B/C, ни N01 визуально не приняты. S01 REWORK.
