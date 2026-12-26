# Общий сертификат Android: однократная настройка на MacBook

Инструкция владельца для диагностических сборок Gotham. Это ключ подписи APK, а не SSH-ключ GitHub и не PAT. Один и тот же JKS используется для Storage Manager, Render Agent и Asset Factory. MacBook нужен только для первоначальной настройки/резервного хранения; последующие сборки выполняются в GitHub Actions.

## 1. Установить инструменты и войти в GitHub

В Terminal (macOS, Homebrew):
```sh
brew install openjdk@17 gh
gh auth login --hostname github.com --web
gh auth status --hostname github.com
```

Используйте учётную запись владельца с правом настройки Actions secrets и variables всех трёх репозиториев.

## 2. Создать и загрузить один общий ключ

Вставьте весь блок в Terminal. Если файл уже существует, он будет повторно использован, а не перезаписан. Не создавайте новый ключ при потере старого: сначала восстановите резервную копию. Если постоянный сертификат уже был настроен ранее, перед выполнением убедитесь, что используете именно его JKS; не заменяйте существующий signer другим.

```bash
bash <<'GOTHAM_SIGNING'
set -euo pipefail
umask 077
KEYTOOL="$(brew --prefix openjdk@17)/bin/keytool"
KEY="$HOME/.gotham-signing/shared.jks"
mkdir -p "$HOME/.gotham-signing"
chmod 700 "$HOME/.gotham-signing"
if [ ! -e "$KEY" ]; then
  "$KEYTOOL" -genkeypair -storetype JKS -keystore "$KEY" \
    -alias androiddebugkey -storepass android -keypass android \
    -keyalg RSA -keysize 3072 -validity 10000 -dname 'CN=Living City'
fi
chmod 600 "$KEY"
"$KEYTOOL" -list -keystore "$KEY" -storepass android -alias androiddebugkey >/dev/null
CERT_SHA256=$("$KEYTOOL" -exportcert -keystore "$KEY" -storepass android \
  -alias androiddebugkey | shasum -a 256 | awk '{print $1}')
[[ "$CERT_SHA256" =~ ^[0-9a-f]{64}$ ]]
printf "Public certificate SHA-256: %s\n" "$CERT_SHA256"

# Check any existing certificate variable before modifying any repository.
for repo in HakHakopyan/android-storage-manager HakHakopyan/android-render-agent HakHakopyan/android-asset-factory; do
  old=$(gh variable list --repo "$repo" --json name,value --jq \
    '.[] | select(.name == "DIAGNOSTIC_CERT_SHA256") | .value')
  if [ -n "$old" ] && [ "$old" != "$CERT_SHA256" ]; then
    printf "STOP: existing signer differs in %s\n" "$repo" >&2
    exit 1
  fi
done
for repo in HakHakopyan/android-storage-manager HakHakopyan/android-render-agent HakHakopyan/android-asset-factory; do
  base64 < "$KEY" | tr -d '\r\n' | gh secret set DIAGNOSTIC_KEYSTORE_B64 --repo "$repo"
  gh variable set DIAGNOSTIC_CERT_SHA256 --repo "$repo" --body "$CERT_SHA256"
  gh secret list --repo "$repo"
  gh variable list --repo "$repo"
done
GOTHAM_SIGNING
```

Имена и формат проверены по `.github/workflows/android.yml` всех трёх рабочих веток: JKS, alias `androiddebugkey`, диагностические пароли `android` (требование существующего CI), SHA-256 DER-сертификата без двоеточий, в нижнем регистре. Это не production signing; пароль диагностического JKS не является достаточной защитой. Храните JKS и его резервную копию в зашифрованном хранилище с ограниченным доступом.

## 3. Проверить настройки в GitHub

- [Storage Manager — Actions secrets/variables](https://github.com/HakHakopyan/android-storage-manager/settings/secrets/actions)
- [Render Agent — Actions secrets/variables](https://github.com/HakHakopyan/android-render-agent/settings/secrets/actions)
- [Asset Factory — Actions secrets/variables](https://github.com/HakHakopyan/android-asset-factory/settings/secrets/actions)

Во всех трёх репозиториях: repository secret `DIAGNOSTIC_KEYSTORE_B64` и repository variable `DIAGNOSTIC_CERT_SHA256` (один и тот же публичный отпечаток). GitHub не показывает сохранённое значение секрета; вывод списка подтверждает только наличие. Если один из шагов загрузки завершился ошибкой, исправьте доступ и повторите с тем же JKS; не генерируйте другой.

## 4. Приёмка и безопасное обновление

- Не прерывать текущие CI. Следующие разрешённые сборки должны использовать постоянный signer, не ephemeral fallback. Проверить реальные APK каждого приложения через `apksigner verify --print-certs`, одинаковый SHA-256 сертификата и соответствие переменной, SHA-256 APK, версии, ABI и исходные ревизии.
- Не удалять установленные приложения и не очищать app-private Storage. Если текущая подпись несовместима, требуется отдельно согласованная безопасная миграция с экспортом и проверкой восстановления данных; совпадение новых подписей не доказывает возможность обновления старых APK.
- Отдельно подтвердить защищённый IPC на устройстве, обмен ревизией и дельтой, отчёт Mobile, откат и retention. Успешная подпись/CI не означает, что физическая приёмка завершена.

Никогда не отправлять JKS, его Base64, приватный ключ или токены в чат, Git, PR, Actions logs или артефакты. Сохранить зашифрованную резервную копию `~/.gotham-signing/shared.jks`. Публичный отпечаток сертификата не является секретом.

Источник: ранее согласованная инструкция владельца от 02.12.2026; проверка контракта CI по Storage `d0215de`, Render `06fa6c9`, Asset Factory `49229c2`. Фактическое создание ключа, загрузка секретов и устройство этой документационной правкой не проверялись.
