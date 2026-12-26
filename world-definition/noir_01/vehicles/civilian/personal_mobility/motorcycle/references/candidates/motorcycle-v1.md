# Мотоцикл Noir 01 — референс v1

[Оригинал PNG](https://github.com/HakHakopyan/world-factory-data/blob/prod/authoring/noir/reference-studies/world-definition/noir_01/vehicles/civilian/personal_mobility/motorcycle/references/candidates/motorcycle-v1.png) · 1536 × 1024 · 03.12.2026

**Лист согласован владельцем как визуальный ориентир для моделирования.** 03.12.2026 владелец подтвердил, что рисунок подходит по стилю. Одобрение относится к изображению с указанным ниже SHA‑256. Производственный статус узла в Definition остаётся `BLOCKED_REFERENCE`.

Ориентир — гражданский мотоцикл между автобусом и жёлтой машиной во втором ряду листа `world-definition/noir_01/vehicles/references/vehicles-v2.webp`. На новом листе четыре вида одной модели. При моделировании сверять низкую посадку, объём бака и крыльев, круглую фару, положение двигателя и бокового кофра. Физические размеры определяются отдельно.

- Источник Definition — `48d73f35283be8f2fc417687f38ac3b00a1dc148`.
- SHA‑256 исходного листа — `7d2c31838e274e7867fd9913096607ff0571c3e1c265caf9f3d7fe44e66aeb53`.
- Происхождение — встроенный ImageGen с листом `vehicles-v2` в качестве визуального входа.
- SHA‑256 нового листа — `5534f3745c157a8496084014680fc3cacb9d40cc1dbc3a8e93ad7c1c644b9e1a`.
- Git blob нового листа — `27d74ece0a721a6bbf96d043b5b262aa65f897e1`.

[Разбор референса](motorcycle-v1.breakdown.json) связывает детали между ракурсами и задаёт области для сравнения с 3D-кадрами. Координаты относятся к этому PNG. [Размеры и привязки материалов](../../material-authoring/candidates/motorcycle-parts-v1.json) записаны для локального 3D-кандидата.

## Запрос на генерацию

```text
Transform the supplied World Factory “Stylized Noir Vehicles” board into a dedicated model-sheet illustration of ONE existing vehicle. Copy the design intent only from the CIVILIAN MOTORCYCLE near the center-right of the second civilian row, between the red bus and the yellow utility truck (about 64% from the left, 42% from the top). This specific civilian motorcycle is the only subject. The green military motorcycle in the bottom row is excluded. No other objects from the board.

Make a horizontal landscape character turnaround with exactly four separated full-object views on a clean, solid muted charcoal-slate backdrop: upper left true orthographic left profile (front wheel faces left); upper right near-orthographic front-left three-quarter at the low angle of the board; lower left straight-on orthographic front; lower right straight-on orthographic rear. All four views depict the exact SAME assembled design with the same parts, proportions, wheelbase, ride height and accessories, wheels straight and the bike upright. Align tires on a common level baseline within each row. The profile and three-quarter views occupy the width of their cells. The front and rear are naturally narrower and are drawn at the same physical scale, not enlarged. Include generous gutters and complete wheels and handlebars, no clipping. Make full use of the landscape canvas.

Geometry from the civilian subject: authentic late interwar to 1940s urban road motorcycle, low and stout, broad compact teardrop tank generously round at the shoulders, visually substantial softly curved deeply valanced fenders that closely follow the tires, chunky tires on visible but simplified spoked rims, a coherent low rounded engine and crankcase mass that visibly fills the lower frame, short exhaust, one low oxblood solo saddle, relaxed low bars, and compact rectangular dark chestnut leather luggage mounted tight alongside the rear wheel. Keep the lamp big, circular and single, centered above the front fender; modest warm amber glow contained inside its glass, crisp rim. Preserve period mechanical logic, a clear short fork and coherent joints. The target reads purposeful, solid and elegant, not like a tall narrow exposed bicycle frame. All views agree on which side any pannier and exhaust occupy.

Style: the same painterly cinematic Noir 01 design language as the supplied artwork, broad deliberate painted masses, deep midnight blue-black enamel, a subtle desaturated blue highlight along large curved surfaces, oxblood and worn chestnut leather, warm subdued nickel with scarce highlights and matte dark rubber. Neutral soft light for clear shape reading, with small local amber highlights only. Show clean readable edges and the separation between tire, fender, engine, tank, and luggage. No brushy noise or excessive tiny parts. Use no skyline, street set, rider, lettering, emblems, star, branding, panel numbers, arrows, dimension marks, decorative frame, extra small drawings, or captions. The sole deliverable is the coherent four-view original full-resolution 2D reference sheet for Blender authoring.
```
