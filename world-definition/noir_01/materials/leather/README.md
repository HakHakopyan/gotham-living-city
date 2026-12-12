# Кожа Noir 01

Кожа — диэлектрик. Ширину и рисунок её блика задают шероховатость и микрорельеф поверхности.

- Передавать кожу объёмом сшитых панелей, мягким бликом и выбранными швами. Для оттенка использовать крупные спокойные переходы.
- Оставлять зерно слабым и заметным преимущественно вблизи. На обычной дистанции должны читаться силуэт, цвет и форма блика.
- Собирать износ в отдельных местах контакта и сгиба. Фототекстуры использовать как источник сведений о материале и упрощать до художественного масштаба Noir 01.
- Сравнивать с согласованным референсом под нейтральным и тёплым боковым светом. Ставить `REWORK`, если поры, царапины или жёсткие блики перетягивают внимание с обивки и пошива.

Материал сверяем с [Visual Direction Lock Noir 01](../../visual-direction-lock.md). Референс семьи — [Лист мотоцикла Noir 01](../../vehicles/civilian/personal_mobility/motorcycle/references/candidates/motorcycle-v1.md).

## Референсы и проверка

Седло (`leather-seat`, `seat-upholstery`), задняя подушка (`passenger-pad`) и кофр (`pannier`, `pannier-flap`). Седло читается по изгибу верхней панели и мягкому блику. Кофр остаётся теплее и матовее седла. `leather-charcoal-glove` — кандидат для перчаток. Для проверки складок на суставах нужен отдельный крупный референс.

[Согласованный лист мотоцикла](../../vehicles/civilian/personal_mobility/motorcycle/references/candidates/motorcycle-v1.md) · [Ракурсы и области деталей](../../vehicles/civilian/personal_mobility/motorcycle/references/candidates/motorcycle-v1.breakdown.json). [Лист персонажей](../../category-references.md#7-characters-v2) задаёт общий контекст для одежды.

## Варианты

Таблица сформирована из [`leather-v3.json`](leather-v3.json). Значения относятся к локальным кандидатам.

[Карта материалов курьера](../../characters/courier/README.md) описывает цвета с референса и привязки деталей.

<!-- material-variants:start -->
| Вариант | Отделка | Базовый цвет sRGB | Шероховатость |
| --- | --- | --- | --- |
| Каштановая кожа — `noir.leather-chestnut@1` | `luggage-matte` | `#552F2A` | `0.82` |
| Бордовая кожа первого прогона — `noir.leather-oxblood@1` | `upholstery-matte-initial` | `#60323E` | `0.78` |
| Бордовая кожа обивки — `noir.leather-oxblood-upholstery@1` | `upholstery-soft` | `#51252B` | `0.6` |
| Бордовая кожа задней подушки — `noir.leather-oxblood-pillion@1` | `upholstery-muted` | `#4B2227` | `0.65` |
| Бордовая кожа боковины — `noir.leather-oxblood-skirt@1` | `sidewall-matte` | `#3A1920` | `0.71` |
| Бордовая кожа бокового лоскута — `noir.leather-oxblood-gusset@1` | `upholstery-muted` | `#4E242A` | `0.65` |
| Бордовый кожаный кант — `noir.leather-oxblood-piping@1` | `upholstery-piping` | `#67363A` | `0.61` |
| Каштановый кожаный кант — `noir.leather-chestnut-piping@1` | `luggage-piping` | `#70412F` | `0.54` |
| Тёмная кожа перчаток — `noir.leather-charcoal-glove@1` | `garment-matte` | `#332829` | `0.73` |
| Красно-коричневая кожа сумки курьера — `noir.leather-courier-satchel@1` | `luggage-supple` | `#743B40` | `0.73` |
| Кожа клапана сумки курьера — `noir.leather-courier-flap@1` | `luggage-supple` | `#884549` | `0.73` |
| Кожа ремней сумки курьера — `noir.leather-courier-strap@1` | `luggage-supple` | `#68383A` | `0.73` |
| Кожа высокого голенища курьера — `noir.leather-boot-oiled-shaft@1` | `footwear-oiled` | `#49313A` | `0.69` |
| Кожа верха ботинка курьера — `noir.leather-boot-oiled-upper@1` | `footwear-oiled` | `#3C2A32` | `0.69` |
<!-- material-variants:end -->
