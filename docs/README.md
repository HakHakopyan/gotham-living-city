# Документация Gotham

Один документ — одна ответственность. Обзоры и журналы ссылаются на источники, не копируют их целиком.

| Документ | Назначение |
|---|---|
| [README.md](../README.md) | Проект и начало работы |
| [AGENTS.md](../AGENTS.md) | Обязательные правила разработки |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Архитектура, владельцы и поток данных |
| [COMMANDS.md](COMMANDS.md) | Реальные команды запуска и диагностики |
| [DEVELOPMENT_STAGES.md](DEVELOPMENT_STAGES.md) | Этапы S00–S07 и gates |
| [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) | Что, зачем, решение, результат, следующий шаг |
| [adr/README.md](adr/README.md) | Реестр крупных решений и альтернатив |
| [STAGE_VALIDATION.md](STAGE_VALIDATION.md) | Проверки, CI, SHA, артефакты и приемка |
| [BUILD_TROUBLESHOOTING.md](BUILD_TROUBLESHOOTING.md) | Ошибки, причины, исправления и проверка |
| [CI_OPTIMIZATION.md](CI_OPTIMIZATION.md) | Замеры, гипотезы ускорения, C01–C08 |

## Спецификации

- Границы и ICD: [COMPONENT_BOUNDARIES](COMPONENT_BOUNDARIES.md), [components.lock.json](../components.lock.json).
- Интеграция: [COMPONENT_INTEGRATION](COMPONENT_INTEGRATION.md), [toolchain.lock.json](../toolchain.lock.json).
- SDK и DAG: [GOTHAM_SDK](GOTHAM_SDK.md), [PIPELINE_CORE](PIPELINE_CORE.md).
- Художественное направление: [ART_DIRECTION](ART_DIRECTION.md) — Urban Gothic Noir, правила визуального языка и план N01–N07.
- Переиспользуемая архитектура: [ARCHITECTURE_KIT](ARCHITECTURE_KIT.md) и [ADR-0010](adr/0010-reusable-facade-grammar.md).
- Арт: [ART_PIPELINE](ART_PIPELINE.md), [MATERIAL_LIBRARY](MATERIAL_LIBRARY.md), [LIGHTING_STUDIO](LIGHTING_STUDIO.md), [LIGHTING_STUDIO_ICD](LIGHTING_STUDIO_ICD.md).

Исторические/справочные: [ROADMAP](../ROADMAP.md), [preview](preview.md), [CINEMATIC_DISTRICT](CINEMATIC_DISTRICT.md), [PBR_STREET](PBR_STREET.md), [GRAPHICS_BENCHMARK](GRAPHICS_BENCHMARK.md). Они не заменяют актуальные gates или измерения.

## Актуальность

Начинать с AGENTS, DEVELOPMENT_STAGES, DEVELOPMENT_LOG, STAGE_VALIDATION и нужного ICD. Обновлять журнал при существенном изменении; крупное решение — отдельный ADR. Статус приемки определяется последними подтверждёнными evidence и обязательными gates, а не зелёным CI. При конфликте критериев обратиться к владельцу. Историю не стирать. Различать run/attempt, HEAD и фактический checkout SHA.
