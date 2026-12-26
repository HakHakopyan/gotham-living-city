# Почва Noir 01

Локальный кандидат для цветочных ящиков The Lantern Café. Под тёплым светом земля остаётся тёмно-коричневой. Между комками читаются тёмные углубления, на верхушках видны приглушённые мазки. Влажные участки слегка темнее и дают мягкий блик.

[Референс ImageGen](https://github.com/HakHakopyan/world-factory-data/blob/prod/authoring/noir/reference-studies/world-definition/noir_01/materials/soil/references/candidate-v1/loam-reference.png) · [Маски на референсе](https://github.com/HakHakopyan/world-factory-data/blob/prod/authoring/noir/reference-studies/world-definition/noir_01/materials/soil/references/candidate-v1/overlay.png) · [Замеры](references/candidate-v1/measurements.json)

У референса нет физически откалиброванного масштаба. Цвета ниже описывают рисунок, включая нарисованные тени. Базовый оттенок выбран для отдельной пробы под нейтральным светом.

| Участок | Медиана видимого цвета sRGB | Пиксели |
| --- | ---: | ---: |
| [Верхушка комка](references/candidate-v1/masks/clod-top.png) | `#483229` | 4505 |
| [Тёмное углубление](references/candidate-v1/masks/damp-recess.png) | `#2A1D18` | 3612 |
| [Мелкая крошка](references/candidate-v1/masks/fine-crumbs.png) | `#36251E` | 4202 |
| [Переход от комка к углублению](references/candidate-v1/masks/clod-to-recess.png) | `#422D25` | 8833 |

Для каждой маски сохранены пять ступеней яркости и сетка 4 × 4 в координатах оригинала.

## Вариант Blender

<!-- material-variants:start -->
| Вариант | Отделка | Базовый цвет sRGB | Шероховатость |
| --- | --- | --- | --- |
| Влажная тёмная земля — `noir.soil-dark-loam-damp@1` | `damp` | `#36261F` | `0.88` |
<!-- material-variants:end -->

В пробе Blender размер комков около 3,6 см, зерна около 9 мм, мелкий рельеф 2,5 мм. Плотность рисунка и матовость проверены на образце и в сцене под фонарём. Материал применяется к грунту внутри бортиков.
