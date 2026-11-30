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

| [ADR-0008](0008-layered-visual-evidence.md) | Послойные визуальные кадры A–E в существующем Core | Accepted; A–C CI pending, D/E planned |

| [ADR-0009](0009-object-agnostic-material-state.md) | Универсальные состояния материалов по ID, не зависящие от типа объекта | Accepted; CI/art pending |

| [ADR-0010](0010-reusable-facade-grammar.md) | Параметрические модули фасада и индивидуальные рецепты зданий | Accepted; CI/art pending |

| [ADR-0011](0011-facade-sockets-and-profiles.md) | Единый socket/parameter-profile контракт элементов фасада и Blender handoff | Accepted; CI/art pending |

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
