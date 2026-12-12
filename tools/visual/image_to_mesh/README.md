# Черновой меш из ракурсов в Modly

Локальная проба для авторинга объектов. На вход подаём изображения одного объекта в одной конфигурации. Modly и Hunyuan3D-2 MV строят черновой GLB. В Blender проверяем силуэт, толщину и раздельность деталей на тех же ракурсах. Масштаб, топологию и материалы уточняем по [правилам авторинга](../../../docs/WORLD_AUTHORING.md#compare-contours-and-colors).

## Повторить запуск

Соберите лист готовой утилитой расширения. Начните с фронтального кадра. Добавьте доступные виды слева, сзади и справа. Оставьте пропущенные ячейки белыми. У каждого вида должны совпадать форма объекта и состояние его подвижных частей.

```sh
export WF_MODLY_RUNTIME="$HOME/.local/share/world-factory/modly-pilot"
python3 "$WF_MODLY_RUNTIME/hunyuan3d-mv/tools/make_sheet.py" \
  --front "$FRONT_VIEW" --right "$RIGHT_VIEW" -o "$VIEW_SHEET"
python3 tools/visual/image_to_mesh/modly_job.py \
  --runtime "$WF_MODLY_RUNTIME" --sheet "$VIEW_SHEET" --out "$NEW_OUTPUT_DIR"
```

Файл `draft.glb` открывается через Blender → Import → glTF 2.0. Рядом сохраняются ответ Modly, параметры, время и SHA-256 входа и результата. Для следующего прогона используйте новый каталог. Запуск поднимает локальный API на время одной задачи и освобождает процесс при выходе. Параллельные прогоны из одного каталога среды блокируются. Веса остаются в общем каталоге среды.

Перед доработкой осмотрите черновик со всех сторон. Проверьте, где генерация склеила детали, размыла их края или достроила форму на стороне без референса. Используйте черновой меш как основу только для форм, которые прошли проверку. Для подвижной детали отдельно проверьте, что её можно отделить и поставить в нужную позу.

## Версии пилота

| Компонент | Версия |
|---|---|
| Modly | `v0.5.2`, `4a11b3586b4fca00b7b6b7841fde771df5d14be7` |
| Расширение Hunyuan3D 2 MV | `0.2.1`, `0b712b82a6c8d2e21cdc4e272ac448cafe21c6cc` |
| Веса Hunyuan3D-2 MV | `3a761b539b29fe4ff64714813aa9560fd66f5de0`, standard safetensors |
| Исходник hy3dgen | `f8db63096c8282cb27354314d896feba5ba6ff8a`, SHA-256 архива закреплён в расширении |

Среда использует Python 3.11, каталог `modly` с исходником Modly, `api-venv` с зависимостями его `api/requirements.txt`, расширение `hunyuan3d-mv` с окружением штатного `setup.py`, доступное через `extensions/hunyuan3d-mv`. Модель и код лежат в `models/hunyuan3d-mv/generate`. Файл `u2net/u2net.onnx` используется для локального удаления фона. [Modly](https://github.com/lightningpixel/modly/tree/v0.5.2) · [Расширение](https://github.com/open-southeners/modly-hunyuan3d-mv-extension/tree/0b712b82a6c8d2e21cdc4e272ac448cafe21c6cc) · [Веса](https://huggingface.co/tencent/Hunyuan3D-2mv/tree/3a761b539b29fe4ff64714813aa9560fd66f5de0).
