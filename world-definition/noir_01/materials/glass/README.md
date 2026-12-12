# Стекло Noir 01

Передавать цвет и глубину. Цвет материала и эмиссия включённого светильника задаются отдельно. В общем кандидате Art Direction тон стекла `#172342`.

Материал сверяем с [Visual Direction Lock Noir 01](../../visual-direction-lock.md). Параметры и исходная формулировка — [Art Direction Noir 01](../../art-direction.json).

Оттенок стекла задаёт цвет поверхности. Эмиссия включённого фонаря записывается отдельным параметром.

## Референсы и проверка

Фара (`lamp`) и задний фонарь (`tail-lamp`). У фары при включении сверяем кремовое ядро и янтарный край. Красная линза должна оставаться красной при выключенной эмиссии.

[Согласованный лист мотоцикла](../../vehicles/civilian/personal_mobility/motorcycle/references/candidates/motorcycle-v1.md) · [Ракурсы и области деталей](../../vehicles/civilian/personal_mobility/motorcycle/references/candidates/motorcycle-v1.breakdown.json).

## Варианты

Таблица сформирована из [`glass.json`](glass.json). Значения относятся к локальным кандидатам.

<!-- material-variants:start -->
| Вариант | Отделка | Базовый цвет sRGB | Шероховатость | Эмиссия |
| --- | --- | --- | --- | --- |
| Янтарное стекло фары — `noir.glass-headlamp@1` | `headlamp-lens` | `#A7663A` | `0.34` | `#FFB76B` × `1.1` |
| Стекло сигнальных фонарей первого прогона — `noir.glass-signal@1` | `donor-lens` | Цвет донора | — | Выключена |
| Красное стекло заднего фонаря — `noir.glass-tail-red@1` | `tail-lens` | `#A50F14` | `0.14` | Выключена |
<!-- material-variants:end -->
