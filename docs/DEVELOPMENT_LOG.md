# Журнал разработки Gotham

Краткий индекс этапов и существенных изменений. Не заменяет [регламент](DEVELOPMENT_STAGES.md), [доказательства](STAGE_VALIDATION.md), [CI-журнал](CI_OPTIMIZATION.md). Исторические записи восстановлены из имеющихся документов 29.11.2026; ID присвоены для навигации.

## Этапы

| ID | Цель | Состояние при подготовке журнала |
|---|---|---|
| S00 | Техническая база | Конвейер подтверждён, именование реализовано позднее; не объявлять полную приемку |
| S01 | Эталонное здание old_01 | REWORK, текущий этап |
| S02 | Эталонная улица | Заблокирован S01 |
| S03 | Город и рабочие живые обои | Не разрешён |
| S04 | Комплексная приемка на устройстве | Не разрешён |
| S05 | Масштабирование | Не разрешён |
| S06 | Симуляция | Не разрешён |
| S07 | Персонализация и релиз | Не разрешён |

## Хронология

| ID | Что и зачем | Решение / результат | Источник |
|---|---|---|---|
| S00-01 | Техническая база | Blender → GLB → Godot → APK; #56 success, art REWORK | [Валидация](STAGE_VALIDATION.md), [ADR-0001](adr/0001-stage-gates.md) |
| S01-01 | Улучшить фасад и геометрию | Модули и реальные проёмы, стабильные ID/габариты; приемка открыта | [Art](ART_PIPELINE.md), [валидация](STAGE_VALIDATION.md) |
| S01-02 | Устранить расхождения материалов и света | Единый каталог, карты, Material Lab и Lighting Studio | [Материалы](MATERIAL_LIBRARY.md), [ADR-0004](adr/0004-material-lighting.md) |
| S01-03 | Убрать дублирование исполнения | Go Core, DAG, файловые контракты, journals | [Core](PIPELINE_CORE.md), [ADR-0003](adr/0003-pipeline-core.md) |
| S01-04 | Версионировать ответственность | local_snapshot, шесть pin-групп и ICD; PR #13 | [ADR-0002](adr/0002-component-boundaries.md), [интеграция](COMPONENT_INTEGRATION.md) |
| S01-05 | Восстановить сборку | #68–70: сеть/импорт/типизация; #71 две технически успешные попытки, #72–74 APK проверены по журналу | [Ошибки](BUILD_TROUBLESHOOTING.md), [валидация](STAGE_VALIDATION.md) |
| S01-06 | Не ухудшать отдельные материалы ради среднего fit | Три профиля, индивидуальный guard, actual rerender; межсборочная нестабильность открыта | [Lighting ICD](LIGHTING_STUDIO_ICD.md), [ADR-0004](adr/0004-material-lighting.md) |
| S01-07 | Уменьшить CI time без изменения графики | C01: #73 453 с, #74 396 с (наблюдение). C02: архивный кеш; #75 attempts 1/2 success, repeat APK и evidence проверены; toolchain 70→47 с, весь pipeline 439→524 с, сквозной выигрыш не доказан | [CI #75](https://github.com/HakHakopyan/gotham-living-city/actions/runs/46300673884), [замеры](CI_OPTIMIZATION.md), [ADR-0005](adr/0005-toolchain-cache.md) |
| S01-08 | Сделать историю и решения обозримыми | Карта, журнал, ADR, обязательное ведение в AGENTS; новый SHA ещё не проверен CI | [Карта](README.md), [ADR-0006](adr/0006-documentation.md) |
| S01-08a | Проверить документационный коммит | #76 all CI success; APK и evidence проверены, S01 REWORK | [Валидация](STAGE_VALIDATION.md) |
| S01-09 | Измерить Android export без ослабления проверок | C03a: профилировщик Gradle перенесён на базу 3a3a2b48; пять локальных fixture tests PASS, фактический CI pending | [CI журнал](CI_OPTIMIZATION.md), [ADR-0007](adr/0007-bounded-incremental-pipeline.md) |
| S01-09a | Подтвердить профилирование | #77 attempts 1/2 success; repeat APK и 13 evidence hashes проверены, Gradle 65→56 с, проверки 2 с; сквозной эффект не доказан | [Валидация](STAGE_VALIDATION.md), [CI журнал](CI_OPTIMIZATION.md) |
| S01-10 | Проверить границы исходников до инкрементальной сборки | C04a: isolated source probe Architecture/Materials, 9 локальных fixture tests PASS; реальный SDK CI pending | [CI журнал](CI_OPTIMIZATION.md), [ADR-0007](adr/0007-bounded-incremental-pipeline.md) |
| S01-11 | Определять затронутые задачи до исполнения | C05a: read-only affected plan по точному Git diff и существующему DAG; Core 0.1.5, 7 fixture tests PASS; реальный SDK CI pending, частичное исполнение не разрешено | [CI журнал](CI_OPTIMIZATION.md), [ADR-0007](adr/0007-bounded-incremental-pipeline.md) |
| S01-11a | Подтвердить C04a/C05a | #79 attempts 1/2 success, SDK isolation/affected JSON на двух OS, repeat APK и evidence проверены | [Валидация](STAGE_VALIDATION.md) |
| S01-12 | Проверить параллелизм реальных Blender задач | C04b: изолированные workspaces, Core 0.1.6; 7 race-tested fixture functions PASS, реальный CI pending | [ADR-0008](adr/0008-isolated-blender-pair.md), [CI журнал](CI_OPTIMIZATION.md) |

| S01-12a | Устранить выход Blender за staged workspace в #80 | BLOCKED: оба процесса записали результаты в checkout; Core 0.1.7 — абсолютный staged script + PWD, subprocess fixture 1/2; база 830c615a, PR #13; CI PENDING | [Ошибки](BUILD_TROUBLESHOOTING.md), [замеры](CI_OPTIMIZATION.md) |

| S01-12b | Завершить эксперимент параллелизма и сохранить изоляцию | #81 attempts 1/2 verified, pair 141/232 s vs #79 123/110 s; no demonstrated gain. Central CI serial default 1, parallel opt-in, Core 0.1.7 pins unchanged. New serial CI/repeat PENDING; C05b deferred | [Валидация](STAGE_VALIDATION.md), [ADR-0008](adr/0008-isolated-blender-pair.md), [замеры](CI_OPTIMIZATION.md) |

## Следующее разрешённое действие

C02, C03a и C04a/C05a технически подтверждены; C03b deferred. C04b parallel validated but no benefit: check serial default full CI and clean repeat, retain isolated workspaces. C05b deferred (environment closure and reproducibility incomplete); затем один S01 A/B на здании по освещению/отражениям либо AO/normal/LOD с повторными baseline/candidate captures. Не переносить непроверенные lab factors, не переходить к S02, не просить установки при REWORK.

## Формат записи (обычно 5–8 строк)

```md
### S01-09 — краткое название
Дата / владелец / статус:
Причина / цель:
Решение / альтернативы (ADR-ID, если существенное):
Изменения (файлы, версии, базовый SHA, PR/commit):
Результат / проверки (STAGE_VALIDATION, CI run + attempt):
Ограничения / следующий разрешённый шаг:
```

Статус изменения: PLANNED, IMPLEMENTED, VERIFIED, REWORK, BLOCKED, REVERTED; неизвестный результат — PENDING. Приемка этапа отдельно по регламенту. Не дублировать длинные логи, метрики и хеши — ссылаться на evidence. Историю не переписывать; уточнение — новой записью. При активном CI подготовить запись для следующего разрешённого коммита.
