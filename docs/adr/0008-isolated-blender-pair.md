# ADR-0008 — Ограниченный параллелизм Blender

Дата: 30.11.2026. Этап: S01/C04b. Статус: Accepted (эксперимент; эффект pending). Владелец: core; CI provisioning — central integration. Основание: ADR-0007.

**Контекст:** #79 в последовательном режиме: lab/hero 30.297/92.928 с, повтор 25.313/84.747 с. Обе задачи читают общие материалы, но независимы по выходным файлам.

**Варианты:** общий workspace (риск конфликтов), универсальный параллельный scheduler (избыточная область изменений), два проверяемых временных workspace и фиксированная пара.

**Решение:** разрешить overlap исключительно lab_blender и hero_blender после materials. Копировать только объявленные входы, сверять SHA-256 до/после, отвергать незаявленные выходы, симлинки, конфликты путей и отсутствующие файлы. При двух процессах запросить по два Blender threads, при одном — четыре; ни один downstream task не начнётся до завершения обеих. Журнал пишет только основной поток. Сохранить последовательный isolated режим для A/B.

**Последствия:** возможны накладные расходы копирования, CPU contention и различия рендера; реальный выигрыш не гарантирован. Это изоляция project files, не OS security sandbox. Не менять размеры, камеры, samples, графические настройки или APK gates. Не включать кеш готовых рендеров: tool/environment closure и воспроизводимость ещё не доказаны. C05b остаётся отдельно заблокированным до evidence.

**Проверка/откат:** race/negative fixtures, SDK Linux/macOS, реальные GLB/PNG/APK, clean repeat, сравнение времени, геометрии, кадров и ошибок. Workflow dispatch art_workers=1 — isolated serial; unset locally — legacy. При регрессии остановить эксперимент, не ослаблять проверку.

Ссылки: [ADR-0007](0007-bounded-incremental-pipeline.md), [ICD](../COMPONENT_BOUNDARIES.md), [CI journal](../CI_OPTIMIZATION.md), [PR #13](https://github.com/HakHakopyan/gotham-living-city/pull/13).

## Decision addendum — 30.11.2026, #81 verified

Two corrected parallel runs passed real isolation and full technical gates, identical GLB. Pair spans 141.465 and 231.626 s versus baseline 123.225 and 110.060 s; no measured benefit, Godot brightness varies despite unchanged domain inputs. Reject parallel as CI default. Keep isolated serial by default (4 requested threads); parallel 2 explicit diagnostic opt-in. Core 0.1.7 and domain pins unchanged; central workflow only plus documentation. Real serial run and clean repeat pending. C05b deferred, no new cache. After serial validation return to bounded S01 visual A/B with repeated captures; no S02 or device approval. [Evidence](../STAGE_VALIDATION.md), [measurements](../CI_OPTIMIZATION.md).
