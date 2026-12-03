# Публикация оригиналов референсов с Mac через GitHub CLI

Разовая операция переноса 12 ранее утверждённых оригиналов без изменения байтов. Репозиторий `HakHakopyan/gotham-living-city`, только рабочая ветка `feature/component-integration` (PR #13). Используется существующая авторизация `gh`, повторная установка не требуется. Никаких токенов или ключей в архиве, Git либо переписке.

## 1. Подготовка

Сохранить архив `noir_01_original_references.zip` из переписки ChatGPT на Mac (например, в Downloads). В архиве находятся сами изображения, manifest, SHA256SUMS и скрипт `publish.py`. Оригинальные сторонние скриншоты используются исключительно как референсы, не как игровые текстуры.

Проверить авторизацию и наличие Python:

```bash
gh auth status --hostname github.com
python3 --version
```

Только если авторизации нет, выполнить `gh auth login --hostname github.com --web` в браузере. Для API необходим доступ на запись в указанную рабочую ветку. Не выводить `gh auth token`.

## 2. Проверка и публикация

Вставить этот блок в Terminal на Mac. Если ZIP сохранён не в Downloads, изменить только переменную ARCHIVE.

```bash
(
  set -e
  ARCHIVE="$HOME/Downloads/noir_01_original_references.zip"
  test -f "$ARCHIVE"
  printf '%s  %s\n' \
    '3cead03d2a76558f0f2847e750a841fddccc72b5f0005049530632ca9c768831' \
    "$ARCHIVE" | shasum -a 256 -c -
  WORK="$(mktemp -d)"
  unzip -q "$ARCHIVE" -d "$WORK"
  cd "$WORK/noir-originals"
  gh auth status --hostname github.com
  python3 publish.py
  python3 publish.py --publish
)
```

Без `--publish` скрипт только проверяет локальные оригиналы. При публикации он использует `gh api` для загрузки двоичных Git blobs, обновления реестра, world contract и указателя CURRENT_STATE, затем создаёт один коммит и выполняет fast-forward без force. Проверяет exact HEAD, CI, контрольные суммы и состав дерева; останавливается при несовместимых изменениях документов, неизвестном/активном/неуспешном CI или изменении HEAD. Не требуется клонировать проект, настраивать git credential helper, создавать новую ветку или устанавливать Git LFS. Не запускает APK. При STOP не обходить проверку, не применять force: зафиксировать сообщение ошибки и проверить актуальный HEAD.

## 3. Проверка результата

```bash
gh api repos/HakHakopyan/gotham-living-city/git/ref/heads/feature/component-integration --jq '.object.sha'
gh run list -R HakHakopyan/gotham-living-city --branch feature/component-integration --limit 5
```

После публикации проверить ссылку на коммит из вывода скрипта и новые CI. Все 12 файлов должны иметь прежние SHA-256, а ссылки и pins — указывать на оригиналы. Архив содержит 16 106 146 байт оригинальных изображений. Локальная проверка этих байтов выполнена; авторизованная загрузка через Mac ещё не подтверждена. Не отмечать перенос завершённым до проверки нового HEAD и файлов в Git.

[Реестр референсов](category-references.md) · [Контракт мира](world-contract.md) · [CURRENT_STATE](../../docs/CURRENT_STATE.md).
