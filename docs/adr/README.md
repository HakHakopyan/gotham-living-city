# ADR — Architecture Decision Records

Отдельный короткий ADR на решение, которое влияет на архитектуру, ownership/ICD, зависимости, схемы, toolchain/cache, безопасность, приемку или долгосрочный эксплуатационный контракт. Обычный багфикс — в DEVELOPMENT_LOG и при необходимости BUILD_TROUBLESHOOTING.

| ID | Решение | Статус |
|---|---|---|
| [ADR-0001](0001-stage-gates.md) | Поэтапная приемка и реальные кадры | Accepted |
| [ADR-0002](0002-component-boundaries.md) | Один репозиторий, строгие границы компонентов | Accepted |
| [ADR-0003](0003-pipeline-core.md) | Go Pipeline Core как единый исполнитель | Accepted |
| [ADR-0004](0004-material-lighting.md) | Общие материалы и изолированная калибровка света | Accepted |
| [ADR-0005](0005-toolchain-cache.md) | Проверяемый кеш архивов инструментов | Accepted; эффект измеряется |
| [ADR-0006](0006-documentation.md) | Единый регламент документации | Accepted |
| [ADR-0007](0007-bounded-incremental-pipeline.md) | Изоляция и ограниченная инкрементальная сборка | Accepted; реализация и замеры pending |
| [ADR-0008](0008-isolated-blender-pair.md) | Ограниченный параллелизм Blender | Accepted; эксперимент pending |
| [ADR-0009](0009-hero-key-light-ab.md) | Контролируемый A/B направленного ночного света на hero | Accepted; verification pending |

| [ADR-0013](0013-world-definition.md) | World Definition и контекстный фрагмент улицы | Accepted design; integration pending |
| [ADR-0014](0014-weather-studio-staged-integration.md) | Изолированная интеграция Weather Studio | Accepted; verification pending |

| [ADR-0015](0015-component-ci-contract.md) | Component CI contracts and diagnostic profiles | Accepted direction; implementation pending |

| [ADR-0016](0016-ghcr-component-packages.md) | GHCR component package transport | Accepted direction; pilot pending |

| [ADR-0017](0017-optional-apk-and-extracted-cache.md) | APK on demand and extracted cache experiment | Accepted; CI pending |

| [ADR-0018](0018-artwork-package-transport.md) | GHCR artwork transport | Accepted direction; pilot pending |

| [ADR-0019](0019-world-definition-compiler.md) | World Definition compiler v1 | Accepted direction; CI pending |

| [ADR-0020](0020-ci-build-keys-and-metrics.md) | Diagnostic keys and metrics | Accepted direction; verification pending |

| [ADR-0021](0021-core-handoff-and-artwork-equivalence.md) | Core handoff and artwork equivalence | Accepted direction; CI pending |

| [ADR-0022](0022-layered-artwork-transport.md) | Layered artwork transport | Accepted direction; verification pending |

ADR фиксирует решение, а не техническую/художественную приемку. 0001–0005 — ретроспективные записи существующих решений; дата оформления не дата первоначального принятия. Канонические ICD и критерии остаются в профильных документах.

## Правила

- Следующий номер не переиспользовать. Статусы: Proposed, Accepted, Rejected, Superseded.
- Если решение изменилось, создать новый ADR с Supersedes/Superseded by; не стирать прежние причины.
- Согласование владельца обязательно при изменении scope, gates, несовместимых публичных контрактов или prod. До согласования — Proposed.
- Связать ADR с DEVELOPMENT_LOG, точным commit/PR и регламентом, не копируя их содержание.

## Шаблон (обычно до одной страницы)

```md
# ADR-NNNN — Название
Дата / этап / статус / владелец:
## Контекст
Проблема, ограничения, свидетельства.
## Варианты
Варианты и почему не выбраны.
## Решение
Что принимаем и почему.
## Последствия
Риски, границы, обратимость, способ проверки.
## Ссылки
Журнал, ICD, PR/commit, CI; supersedes при наличии.
```

ADR-0023: [Hierarchical versioned build units and durable package keys](0023-hierarchical-build-units.md) — Accepted direction; implementation/verification pending.

ADR-0024: [Offline Asset Compiler pilot](0024-offline-asset-compiler.md) — Accepted direction; implementation/verification pending.

ADR-0025: [Scoped asset task packages](0025-scoped-asset-task-packages.md) — Accepted direction; implementation/verification pending.

ADR-0026: [Recursive Asset Compiler (GRAC)](0026-recursive-asset-compiler.md) — Accepted direction; implementation and verification in progress.

ADR-0027: [GRAC replaces legacy S01 geometry generator](0027-grac-production-geometry.md) — Accepted direction; fresh integration verification pending.

ADR-0028: [Blender-free consumer and offline asset production](0028-blender-free-assembly.md) — Accepted direction; implementation/verification pending.

ADR-0029: [Bounded CI profiles and tool provisioning](0029-ci-profiles.md) — Accepted direction; verification pending.
