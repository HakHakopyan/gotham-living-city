# ADR — Architecture Decision Records

Отдельный короткий ADR на решение, которое влияет на архитектуру, ownership/ICD, зависимости, схемы, toolchain/cache, безопасность, приемку или долгосрочный эксплуатационный контракт. Обычный багфикс — в DEVELOPMENT_LOG и при необходимости BUILD_TROUBLESHOOTING.

| ID | Решение | Статус на 30.11.2026 |
|---|---|---|
| [ADR-0001](0001-stage-gates.md) | Поэтапная приемка | Accepted; binding |
| [ADR-0002](0002-component-boundaries.md) | Модульный монолит | Accepted; binding |
| [ADR-0003](0003-pipeline-core.md) | Go Core | Accepted; binding |
| [ADR-0004](0004-material-lighting.md) | Материалы и калибровка | Accepted |
| [ADR-0005](0005-toolchain-cache.md) | Кеш vendor archives | Accepted; measured |
| [ADR-0006](0006-documentation.md) | Регламент документации | Accepted |
| [ADR-0007](0007-bounded-incremental-pipeline.md) | Изоляция и incremental | Accepted; bounded experiments |
| [ADR-0008](0008-isolated-blender-pair.md) | Blender isolated pair | Accepted; serial default |
| [ADR-0009](0009-hero-key-light-ab.md) | Hero lighting A/B | Accepted; technical diagnostic, art REWORK |
| [ADR-0013](0013-world-definition.md) | World Definition / context | Accepted; runtime integration pending |
| [ADR-0014](0014-weather-studio-staged-integration.md) | Weather research isolation | Accepted; research |
| [ADR-0015](0015-component-ci-contract.md) | Component CI diagnostic | Accepted; diagnostic retained; CP02 narrow routing separate |
| [ADR-0016](0016-ghcr-component-packages.md) | GHCR packages | Accepted; bounded publication verified |
| [ADR-0017](0017-optional-apk-and-extracted-cache.md) | APK on request | Accepted; extracted-cache experimental |
| [ADR-0018](0018-artwork-package-transport.md) | Artwork transport | Accepted; historical exact checkout |
| [ADR-0019](0019-world-definition-compiler.md) | Definition v1 | Accepted; compiler verified |
| [ADR-0020](0020-ci-build-keys-and-metrics.md) | Keys / metrics | Accepted; diagnostic |
| [ADR-0021](0021-core-handoff-and-artwork-equivalence.md) | Core handoff | Accepted; verified transport |
| [ADR-0022](0022-layered-artwork-transport.md) | Layered artwork | Accepted; diagnostic |
| [ADR-0023](0023-hierarchical-build-units.md) | Versioned units | Accepted; lock and module tests active |
| [ADR-0024](0024-offline-asset-compiler.md) | Asset Compiler v1 | Accepted; historical exact-checkout diagnostic |
| [ADR-0025](0025-scoped-asset-task-packages.md) | Task packages AC02 | Accepted; A/B verified, not promoted |
| [ADR-0026](0026-recursive-asset-compiler.md) | GRAC | Accepted; S01 implemented; advanced types pending |
| [ADR-0027](0027-grac-production-geometry.md) | Remove legacy geometry | Accepted; EC11 CI PASS |
| [ADR-0028](0028-blender-free-assembly.md) | Prepared consumer | Accepted; EC16 independent PASS; default promotion pending |
| [ADR-0029](0029-ci-profiles.md) | Profile-first provisioning | Accepted; CP02 implemented; bounded routing benchmark pending |
| [ADR-0030](0030-unit-verification.md) | Build unit verification | Accepted; CI verification pending |
| [ADR-0031](0031-static-dependency-boundaries.md) | Static dependency boundaries | Accepted; CI verification pending |

| [ADR-0032](0032-adaptive-asset-granularity.md) | Adaptive asset granularity | Accepted; authoring policy |
| [ADR-0033](0033-versioned-compatibility.md) | Versioned compatibility gate | Accepted; CI verification pending |
| [ADR-0034](0034-prepared-first-integration.md) | Prepared-first integration and per-node cache | Accepted; CI verification pending |

| [ADR-0035](0035-world-lab-cinematic.md) | View-independent Urban Gothic Noir / World Lab | Accepted; prototype pending validation |

| [ADR-0036](0036-world-lab-art-standard.md) | Visual quality first; reject placeholder art | Accepted art standard; RQ experiments proposed |

| [ADR-0037](0037-stylized-noir-preview-first.md) | Stylized Noir / preview-first authoring | Accepted; art bible, implementation pending |

| [ADR-0038](0038-asset-authoring-v2.md) | Asset Authoring v2 | Accepted; bounded implementation, verification pending |

| [ADR-0039](0039-author-bake-cas.md) | Immutable authoring bake reuse | Accepted principle; verification pending |

| [ADR-0040](0040-concept-lock.md) | Concept Lock / art passports | Accepted; metadata validation pending |

| [ADR-0041](0041-author-performance-native-kernel.md) | Author performance / Go pixel kernel | Accepted scope; benchmark pending |

| [ADR-0042](0042-go-first-native-material-producer.md) | Go-first performance policy / native material production | Accepted; full producer validation pending |

| [ADR-0043](0043-bounded-family-production.md) | Bounded family production | Accepted; CI proof pending |

| [ADR-0044](0044-asset-factory-v2.md) | Asset Factory v2 / selective resources | Accepted scope; initial proof pending |

| [ADR-0045](0045-family-pinned-registry.md) | AF05 pinned family registry restore | Accepted scope; proof pending |

| [ADR-0047](0047-multi-city-district-definition.md) | Multi-city district definition | Accepted scope; verification pending |

| [ADR-0048](0048-district-material-adapter.md) | District material adapter / local prepared diagnostic | Accepted scope; verification pending |

| [ADR-0049](0049-view-independent-stylized-direction.md) | View-independent Stylized Noir / active task selection | Accepted; binding |

| [ADR-0050](0050-illustrated-material-policy.md) | AD01 illustrated material profile and dry road candidates | Accepted scope; verification pending |

| [ADR-0051](0051-content-independent-engine-tests.md) | Content-independent tests / legacy retirement | Accepted scope; verification pending |

| [ADR-0052](0052-content-independent-pipeline-contract.md) | Content-independent Pipeline Core and CI contracts | Accepted scope; verification pending |

| [ADR-0053](0053-definition-independence-gate.md) | Definition Independence / content-free verification | Accepted; binding |

| [ADR-0054](0054-portable-studios-and-legacy-retirement.md) | Portable studios / rejected visual candidate retirement | Accepted scope; verification pending |

| [ADR-0055](0055-native-prepared-runtime-handoff.md) | Native prepared runtime handoff | Accepted scope; verification pending |

Номера 0010–0012 отсутствуют в текущем дереве; не переиспользовать зарезервированные номера. Статусы решений и актуальная проверенная реализация разделены; см. [CURRENT_STATE](../CURRENT_STATE.md).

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
