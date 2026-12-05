# Weather Studio — интеграционный контракт
Статус: архитектурное направление, production adoption pending.
| Поставщик | Данные | Потребитель |
|---|---|---|
| World Definition | Версии пресетов, статические ссылки и stable IDs | Host adapter |
| Architecture/asset compiler | GLB SHA, local proxy, будущие физические зоны и mapping | Host/Weather |
| Materials | Material ID, физические коэффициенты, PBR ресурсы | Host/Weather/visual adapter |
| Runtime | Clock, visibility, camera, transforms, quality, exposure | Weather |
| Weather | SWE и water snapshots schema 1, weather.state schema 1 | Host/visual adapter |
| Weather (planned) | versioned lightning, rain, wind events | Lighting/Audio/Simulation |
Weather не мутирует чужие mesh/materials. Host владеет регистрацией и освобождением экземпляров; physical ID = instance ID + surface ID, не индекс меша. JSON metadata v1 валидируется до регистрации, hash verified, unknown schemas rejected. V2 proposal: нормаль, экспозиция, thermal offset, визуальные зоны, нормализованное покрытие; не менять v1 молча. Не внедрять v2 до тестов миграции и согласования владельцев.
Runtime SDK v1 минимален; lifecycle, registry, context и events. Не считать текущий Event Bus полным DI, persistence или dependency DAG. Production adoption: зарегистрировать Weather и при необходимости SDK/World Definition как отдельные владельцы в central ICD/lock, exact blobs и dependency versions, root exclusion of lab, проверка APK, отсутствие обратных зависимостей. Не переносить лабораторные значения в runtime. До этого nested lab остаётся изолированной по ADR-0014.
