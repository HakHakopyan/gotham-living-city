#!/usr/bin/env bash
# Central integration: verified vendor archives only; unpack into fresh runner paths.
set -euo pipefail
: "${GODOT_VERSION:?}" "${RUNNER_TEMP:?}" "${GITHUB_PATH:?}"
if (( $# > 1 )) || [[ "${1:-}" != "" && "${1:-}" != "--templates" ]]; then
  exit 2
fi
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
started=$SECONDS
archive="$(python3 "$script_dir/toolchain.py" godot "$GODOT_VERSION" "$RUNNER_TEMP/gotham-toolchain/godot")"
unzip -q "$archive" -d "$RUNNER_TEMP/godot"
chmod +x "$RUNNER_TEMP/godot/Godot_v${GODOT_VERSION}_linux.x86_64"
ln -s "$RUNNER_TEMP/godot/Godot_v${GODOT_VERSION}_linux.x86_64" "$RUNNER_TEMP/godot/godot"
if [[ "${1:-}" == "--templates" ]]; then
  archive="$(python3 "$script_dir/toolchain.py" godot-templates "$GODOT_VERSION" "$RUNNER_TEMP/gotham-toolchain/godot-templates")"
  unzip -q "$archive" -d "$RUNNER_TEMP/templates"
  mkdir -p "$HOME/.local/share/godot/export_templates"
  mv "$RUNNER_TEMP/templates/templates" "$HOME/.local/share/godot/export_templates/${GODOT_VERSION/-/.}"
fi
echo "$RUNNER_TEMP/godot" >> "$GITHUB_PATH"
printf 'Godot provisioning: %ss\n' "$((SECONDS - started))"
