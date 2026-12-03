# Документация Gotham

Один документ — одна ответственность. Обзоры и журналы ссылаются на источники, не копируют их целиком.

| Документ | Назначение |
|---|---|
| [CURRENT_STATE.md](CURRENT_STATE.md) | Текущие проверенные возможности, ограничения и следующий шаг |
| [README.md](../README.md) | Проект и начало работы |
| [AGENTS.md](../AGENTS.md) | Обязательные правила разработки |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Архитектура, владельцы и поток данных |
| [COMMANDS.md](COMMANDS.md) | Реальные команды запуска и диагностики |
| [DEVELOPMENT_STAGES.md](DEVELOPMENT_STAGES.md) | Этапы S00–S07 и gates |
| [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) | Что, зачем, решение, результат, следующий шаг |
| [adr/README.md](adr/README.md) | Реестр крупных решений и альтернатив |
| [STAGE_VALIDATION.md](STAGE_VALIDATION.md) | Проверки, CI, SHA, артефакты и приемка |
| [BUILD_TROUBLESHOOTING.md](BUILD_TROUBLESHOOTING.md) | Ошибки, причины, исправления и проверка |
| [CI_OPTIMIZATION.md](CI_OPTIMIZATION.md) | Хронология измерений CI и оптимизаций |

## Спецификации

- Границы и ICD: [COMPONENT_BOUNDARIES](COMPONENT_BOUNDARIES.md), [components.lock.json](../components.lock.json).
- Интеграция: [COMPONENT_INTEGRATION](COMPONENT_INTEGRATION.md), [toolchain.lock.json](../toolchain.lock.json).
- SDK, DAG и профили: [GOTHAM_SDK](GOTHAM_SDK.md), [PIPELINE_CORE](PIPELINE_CORE.md), [COMPONENT_CI](COMPONENT_CI.md), [GRAC ICD](RECURSIVE_ASSET_COMPILER.md).
- Арт: [ART_PIPELINE](ART_PIPELINE.md), [MATERIAL_LIBRARY](MATERIAL_LIBRARY.md), [LIGHTING_STUDIO](LIGHTING_STUDIO.md), [LIGHTING_STUDIO_ICD](LIGHTING_STUDIO_ICD.md).

Исторические/справочные: [ROADMAP](../ROADMAP.md), [preview](preview.md), [CINEMATIC_DISTRICT](CINEMATIC_DISTRICT.md), [PBR_STREET](PBR_STREET.md), [GRAPHICS_BENCHMARK](GRAPHICS_BENCHMARK.md). Они не заменяют актуальные gates или измерения.

## Актуальность

Начинать с [Product Direction](PRODUCT_DIRECTION.md), CURRENT_STATE (активный указатель), AGENTS, DEVELOPMENT_STAGES, DEVELOPMENT_LOG, STAGE_VALIDATION и нужного ICD. Обновлять журнал при существенном изменении; крупное решение — отдельный ADR. Статус приемки определяется последними подтверждёнными evidence и обязательными gates, а не зелёным CI. При конфликте критериев обратиться к владельцу. Историю не стирать. Различать run/attempt, HEAD и фактический checkout SHA.

Исторические записи и ранние ADR сохраняют контекст своего времени. При расхождении использовать текущий контракт и более позднее явно superseding решение. Weather Studio: [отдельный research](../weather-studio/README.md).

## Automatic validation
SDK CI runs the offline documentation validator on Markdown changes. It checks tracked local links/images and reference definitions, required document inventory and index, central ADR number/status/index coverage, independent ADR namespaces, and the marked AGENTS.md profile table against the actual Go CLI output and Android dispatch choices. Broken links or contract mismatches fail the check. It ignores code examples, historical prose, external URLs and heading anchors; it cannot judge semantic accuracy of an ADR or artistic acceptance. Local command: see [COMMANDS.md](COMMANDS.md).

- [City Definition and district policies](CITY_DEFINITION.md) — multi-city offline contract, diagnostic resolver and limits.

The documentation validator also checks the structured active-direction block in CURRENT_STATE and the first-read Product Direction link in AGENTS. This prevents a silent reset of the declared target to legacy/photorealistic work; it does not assess arbitrary prose, code semantics or visual quality.

- [Definition Independence](DEFINITION_INDEPENDENCE.md) — binding DI-01–DI-10, source ratchet, content-free checks and remaining migration scope.

- [Noir_01 — artistic Definition and visual do/don't](../world-definition/noir_01/README.md): binding visual direction and separate unvalidated candidate profile.
- [Shared Android signing on MacBook](ANDROID_SIGNING_MACBOOK.md): owner setup, no secret values in Git.
