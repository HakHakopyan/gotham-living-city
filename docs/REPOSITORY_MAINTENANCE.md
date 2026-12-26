# World Factory — repository maintenance (T01–T06)

26.12.2026. Состояние до изменений приведено для отслеживания; текущие версии берём из исходников, актуальные результаты — из Actions на точном HEAD.

| Репозиторий | Рабочая ветка | Назначение |
|---|---|---|
| [gotham-living-city](https://github.com/HakHakopyan/gotham-living-city/tree/feature/component-integration) | `feature/component-integration` | Универсальный движок, Definition, авторинг, GRAC/CAS |
| [android-storage-manager](https://github.com/HakHakopyan/android-storage-manager/tree/feature/storage-ipc-v1) | `feature/storage-ipc-v1` | Private CAS, Storage API v1, review queue |
| [android-render-agent](https://github.com/HakHakopyan/android-render-agent/tree/feature/sha256-ci) | `feature/sha256-ci` | Godot, захват и передача отчётов |
| [android-asset-factory](https://github.com/HakHakopyan/android-asset-factory/tree/feature/native-factory) | `feature/native-factory` | Нативная сборка GRAC, подготовленные ресурсы |
  
## Документация

В каждом репозитории есть README, AGENTS, docs/README, CURRENT_STATE, журнал и архив. Основные контракты сохраняют текущие адреса. История сохранена с перенесёнными относительными ссылками, исходные bytes доступны по ссылке на прежний коммит. Датированные записи — в журнал/архив; CURRENT_STATE — короткий вход. Не создавать общие копии правил и не переименовывать GitHub-репозитории.

## Ревизия Git

На исходном срезе в основном репозитории 24 ветки, 17 открытых PR. `feature/component-integration` опережает prod на один коммит; PR #13 был направлен на старую feature/s01-pipeline-core. 17 исторических веток являются предками prod, 5 разошлись с prod и требуют отдельного содержательного сравнения перед удалением. Все сохранены; не закрывать исторические PR или удалять ветки без проверки содержащихся изменений.

| Ветка | SHA (prefix) | Отношение к prod |
|---|---|---|
| `diagnostic/world-lab-apk-20261201` | `a6097144` | разошлась (prod +108, ветка +1) |
| `feature/author-perf-ci-fix` | `8c40751a` | предок prod |
| `feature/blender-pipeline` | `0883e209` | предок prod |
| `feature/cinematic-district` | `1ad661cc` | предок prod |
| `feature/city-preview` | `3ba22722` | предок prod |
| `feature/component-integration` | `79509391` | потомок prod |
| `feature/facade-quality-lab` | `6fcd5c62` | предок prod |
| `feature/graphics-benchmark` | `6261754f` | предок prod |
| `feature/pbr-street` | `39a943ad` | предок prod |
| `feature/s01-cinematic-facade` | `57e45e59` | разошлась (prod +196, ветка +73) |
| `feature/s01-facade-sockets` | `f1059906` | разошлась (prod +196, ветка +32) |
| `feature/s01-hero-building` | `f7f1b2e3` | предок prod |
| `feature/s01-lighting-studio` | `c96a76db` | предок prod |
| `feature/s01-material-lab` | `80070d83` | предок prod |
| `feature/s01-material-studio` | `33eb4edb` | предок prod |
| `feature/s01-pipeline-core` | `7ab33d0a` | предок prod |
| `feature/s01-reusable-facade-kit` | `01fe5b0f` | разошлась (prod +196, ветка +30) |
| `feature/s01-sdk` | `cb471935` | предок prod |
| `feature/s01-sdk-r3` | `97bf3a4d` | предок prod |
| `feature/s01-universal-material-system` | `4a525179` | разошлась (prod +196, ветка +29) |
| `feature/sn01b-stylized-noir` | `172bbda9` | предок prod |
| `feature/weather-optimization-validation` | `8aedceb9` | предок prod |
| `feature/weather-studio` | `a7638ea0` | предок prod |
| `prod` | `34391076` | совпадает |

Три Android-репозитория: рабочая ветка совпадала с prod до данного инкремента; старые PR #1 уже merged. Проверять новый diff отдельным PR, с сохранением прежних подписей, данных и API. Приватный world-factory-data недоступен этому подключению.

## Код и CI

- Character Studio: явный валидатор и ошибки сохранения кадров. Тесты должны работать с `python3 -O` и обычным Python.
- Storage: выделение отмены передачи и commit-фазы в самостоятельный проверяемый модуль. Дальнейшие границы: Definition, синхронизация, экраны и отчёты.
- Render: выделение проверок манифеста/хеша. Пара собирается с точным подтверждённым Storage 0.16.14 до рефакторинга. Дальнейшие границы: capture orchestration, scene lifecycle, transport.
- Asset Factory: существующая декомпозиция Go сохранена; менять код без выявленной причины не требуется.
- Lighting Studio: run 46271297917 больше не предоставляет закреплённые artifacts. [Порядок восстановления](LIGHTING_STUDIO.md#reference-recovery). Гейт должен падать при отсутствии эталонов; не переписывать хеши или считать пропуск успехом.
- Проверки актуальности документации и тесты валидаторов включены в рабочий CI; фактическое состояние новых запусков проверять отдельно.
