# Gotham — журнал оптимизации CI

Дата первого замера: 2026-11-29. Ветка: `feature/component-integration`, PR #13. Владелец журнала и provisioning: central integration. Текущий допустимый этап S01, художественный статус REWORK. Этот журнал не заменяет STAGE_VALIDATION.md и BUILD_TROUBLESHOOTING.md.

## C00 — измеренный baseline, до оптимизации

- HEAD `178ba3095778302cf5cae4f3936050f5f0247e4e`, фактический PR checkout `51a34163d5232ec59b12855e4c30c0a5603b2072`. [Full integration #73, attempt 1](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46297589662); [Lighting #8](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46297589721); SDK #12 и Godot #122 success.
- Замеры: started_at/completed_at из GitHub Actions Jobs API, логи jobs 141454968645/141456067185 и реальные journals из APK archive 15325460004. Время в секундах, без ожидания runner/между jobs. Сумма последовательных job durations — 453 с (7 мин 33 с), не полное wall-clock PR. Одна попытка, не медиана.
- Артефакты и контрольные суммы проверены отдельно; подробности в STAGE_VALIDATION.md. Кэш результатов рендера в baseline не используется. Девять исходных CC0-карт восстанавливаются по точным хешам; производные материалы, GLB и кадры строятся заново.

| Job / шаг | Фактическое время, с | Наблюдение |
|---|---:|---|
| artwork, весь job | 228 | Предшествует apk |
| Установка Blender 4.2.9 + проверка официального checksum | 77 | 33,8% artwork |
| Pipeline Core artwork | 126 | 55,3% artwork |
| └ hero_blender | 91,45 | Реальные ракурсы здания |
| └ lab_blender | 30,20 | Реальные кадры лаборатории |
| └ materials | 0,72 | Проверенный seed уже эффективен |
| apk, весь job | 225 | После artwork |
| Установка Godot + экспортных шаблонов | 30 | Шаблоны ~1292 MiB |
| Android setup + sdkmanager | 14 | 13 + 1 |
| Установка и проверка Vulkan | 17 | Сохранить проверку фактического backend |
| Pipeline Core engine | 52 | Импорт и фактические кадры |
| └ engine_import | 7,14 | После исправления .gdignore |
| └ engine_tests | 4,67 | Регрессионные проверки |
| └ hero_godot | 27,30 | Реальные кадры |
| └ lab_godot | 10,12 | Реальные кадры лаборатории |
| Экспорт, подпись, проверки APK | 64 | Не сокращать проверки |
| Lighting Studio warm / neutral / night | 86 / 83 / 92 | Три jobs выполняются параллельно |
| └ Core lighting warm / neutral / night | 32 / 36 / 45 | 24 sweep frames + независимый actual на профиль |
| └ Vulkan setup warm / neutral / night | 27 / 17 / 14 | Возможная дальнейшая оптимизация provisioning |

Blender setup по timestamp лога: около 30 с apt update/install; около 32 с получение архива (338 MiB), затем примерно 14 с распаковка/прочее. Основной URL дал HTTP 403, Clarkson mirror успешно отдал архив, проверка SHA-256 прошла. В арт-рендеринге hero_blender и lab_blender суммарно занимают 121,65 с; нельзя считать возможным их ускорение простым одновременным запуском на одном CPU без замеров.

В критическом пути уже около 138 с занимают Blender setup, Android setup, Godot/templates и Vulkan (77 + 14 + 30 + 17), то есть ~30,5%. Загрузка/распаковка готовых инструментов — лучший первый объект оптимизации, поскольку она не меняет ни графику, ни контракт продукта.

## C01 — параллельный provisioning Blender (первый ограниченный эксперимент)

Статус: IMPLEMENTED, локальные тесты PASS; замер реального CI и повторная чистая валидация ожидаются.

- Вынести прежний install step в `tools/integration/provision_blender.sh`. Установка тех же OS-пакетов и скачивание + checksum + распаковка того же Blender выполняются в двух независимых subprocess. Оба кода возврата обязательно проверяются; PATH публикуется только после успеха обоих.
- Не менять версии, URL fallback, таймауты curl, checksum, зависимые CI jobs, Pipeline Core, рендер, материалы, подпись и манифест. Без нового кэша, без сокращения числа кадров, без изменений runtime.
- В stdout отдельные времена libraries / verified archive / total, статусы обоих subprocess. Проверка: `bash -n tools/integration/provision_blender.sh`; `python3 -m unittest discover -s tools/integration -p 'test_provision_blender.py'`. Локально реально выполнены 4 теста: одновременный запуск с fallback, отказ apt, неверный hash, невалидный tar с верным hash. Все PASS; используются заглушки сети и sudo, настоящие tar и SHA-256. Это не замер производительности CI.
- Теоретическая экономия не более ~30 с (перекрываемая часть setup), приблизительно 6,6% baseline; возможны сетевое contention, вариативность runner и стоимость новых тестов. Это гипотеза, не подтвержденный результат. Не заявлять ускорение до замера.
- Central integration владеет новым shell adapter, тестом, workflow и журналом. Никаких изменений файлов шести компонентных владельцев, их версий, контрактов или blob pins; `components.lock.json` остается неизменным. Не создавать новых репозиториев и не менять prod.

## Очередь дальнейших оптимизаций (порядок по пользе и риску)

| ID | Приоритет | Изменение | Владелец / критерий |
|---|---|---|---|
| C02 | высокий | Toolchain archive cache | Central integration. Точные версии + платформы + заранее проверенные digest; только архивы Blender/Godot/templates, не готовые project outputs. Проверять хеш перед распаковкой при любом cache hit/miss; при несовпадении fail либо безопасный verified refetch. Измерить restore/save vs download. |
| C03 | высокий | Профиль сборки Android и Gradle | Central integration. Разделить время Gradle, Godot export, signing, manifest, ABI; проверить возможность reuse только зависимостей с lock/checksum, не APK, не signing key, не .godot/import output. |
| C04 | высокий | Раздельные workspaces и DAG | Core, по существующему ICD. Сначала изоляция lab/hero, явные входы/выходы, проверка конфликтов и ownership. Проверить CPU/RAM и реальный net gain, потом разрешить bounded parallelism. |
| C05 | высокий | Affected-task diagnostics | Core и central integration. Рассчитывать closure по компонентам, входам и задачам; fast/lighting для диагностик, full clean для приемки. Не подменять полную сборку частичной. |
| C06 | средний | Проверенный shared artifact cache | Core + владельцы артефактов. Immutable manifest, точные хеши всех входов, toolchain/driver/environment, версии схем и исходники. При отсутствии полного ключа — пересобрать. Только после проверки isolation, poisoning, invalidation, rollback. |
| C07 | средний | Профилирование и агрегация timings | Central integration. Вытягивать jobs/steps и Core journal, формировать историю median/p95, wall-clock, cache-hit/miss, runner-minutes, объем артефактов и время очереди. Без нового сервиса или БД. |
| C08 | средний | Долговечное хранилище | Central integration + владельцы. Проверенные CC0 seed и approved reference bundles с immutable checksums; не полагаться на 14-дневное хранение Actions artifacts. |

Отдельно: не сокращать 24 реальных кадра Lighting Studio и independent actual, не менять render samples/resolution или освещение ради CI speed. Оптимизация графических алгоритмов — только отдельный S01 A/B эксперимент с visual gate.

## Протокол проверки каждой оптимизации

1. Один ограниченный change на HEAD, предварительно убедиться, что текущий CI завершен. Зафиксировать точный scope, owner, исходный и проверяемый SHA; при изменении компонентного файла bump версии, точные blob pins, зависимые версии и ICD.
2. Выполнить локальные unit/negative tests, затем полный CI и все затронутые профили. Новую сборку подтвердить фактическим скачиванием APK, SHA256SUMS, integration manifest, journals, checkout SHA, signature/ABI/manifest, всеми evidence hashes и реальными PNG. При failure прочитать конкретный job log, вести BUILD_TROUBLESHOOTING.md.
3. Повторить на чистом checkout того же исходного кода, без reuse generated outputs. Для сравнения времени желательно >=3 сопоставимых прогона до/после; если меньше, записать наблюдение как предварительное, без вывода о median/p95. Для C02/C06 отдельно измерять cold и warm; не смешивать их.
4. Сравнить timing каждого затронутого шага, полный critical path, очередь и runner-minutes. Зафиксировать net gain с учетом тестов и cache overhead; не принимать оптимизацию, если эффект отсутствует или качество/надежность ухудшились. При ухудшении — revert, не ослаблять проверку.
5. Сравнить geometry/GLB hashes, resolved components, контрольные кадры, PNG evidence, профили и метрики. Побайтовый APK не обязан совпадать из-за временной подписи; фактический SHA и содержимое каждого архивного результата проверяются отдельно. Межсборочная нестабильность neutral lighting уже наблюдалась; не выдавать изменение окружения за улучшение.
6. Результат и решение записать сюда и в STAGE_VALIDATION.md. Обязательные художественная/физическая приемка S01, запрет S02 и запрет установки при REWORK неизменны.

## Шаблон следующей записи

- ID, дата, HEAD / checkout SHA, CI run + attempt, владелец, гипотеза.
- Baseline и после: wall-clock, очередь, job durations, task durations, runner-minutes, hit/miss; условия и число попыток.
- Первичная и повторная чистая проверка: ссылки, артефакты, SHA-256 и сравнение evidence.
- Фактическое ускорение / ограничения / регрессии, решение KEEP / REVERT / PENDING.
