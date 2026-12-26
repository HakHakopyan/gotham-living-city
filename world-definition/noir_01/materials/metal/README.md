# Металл Noir 01

Объём читается по силуэту и отдельным бликам. Выбирать ширину и яркость блика по обработке поверхности. `#222C4E` — тон металла в общем кандидате Art Direction.

Материал сверяем с [Visual Direction Lock Noir 01](../../visual-direction-lock.md). Параметры и исходная формулировка — [Art Direction Noir 01](../../art-direction.json).

Структурная сталь и литьё дают спокойные широкие участки, а небольшие детали из полированного металла ловят локальные блики.

## Референсы и проверка

Рама под баком на боковом виде, светлая крышка картера (`engine-cover`), пары накладок на баке (`tank-badges`) и пряжки кофра (`pannier-flap`). На накладке сверяем основание, ободок и середину. Латунь проверяем на кромках пряжек под боковым светом.

[Согласованный лист мотоцикла](../../vehicles/civilian/personal_mobility/motorcycle/references/candidates/motorcycle-v1.md) · [Ракурсы и области деталей](../../vehicles/civilian/personal_mobility/motorcycle/references/candidates/motorcycle-v1.breakdown.json).

## Варианты

Таблица сформирована из [`metal.json`](metal.json). Значения относятся к локальным кандидатам.

<!-- material-variants:start -->
| Вариант | Отделка | Базовый цвет sRGB | Шероховатость | Металличность |
| --- | --- | --- | --- | --- |
| Рама в тёмном индиго — `noir.frame-indigo@1` | `frame-coated` | `#242333` | `0.62` | `0.28` |
| Приглушённая сталь — `noir.steel-dulled@1` | `steel-matte` | `#433A46` | `0.62` | `0.35` |
| Тёмное литьё — `noir.cast-dark@1` | `cast-matte` | `#392E35` | `0.64` | `0.3` |
| Сталь светлой крышки — `noir.steel-cover@1` | `steel-cover` | `#64545A` | `0.6` | `0.35` |
| Состаренная латунь — `noir.brass-aged@1` | `brass-aged` | `#AE8152` | `0.29` | `0.83` |
| Приглушённый хром — `noir.chrome-smoked@1` | `chrome-smoked` | `#605157` | `0.38` | `0.82` |
| Полированный хром — `noir.chrome-polished@1` | `chrome-polished` | `#D7CECA` | `0.24` | `0.81` |
| Сатинированный хром — `noir.chrome-satin@1` | `chrome-satin` | `#BEB4AE` | `0.37` | `0.67` |
<!-- material-variants:end -->
