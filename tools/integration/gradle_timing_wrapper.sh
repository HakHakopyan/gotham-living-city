#!/usr/bin/env bash
# Central integration only: time the verified, freshly extracted Gradle wrapper.
# Never log arguments (Godot may pass signing credentials).
set -u
: "${GOTHAM_GRADLE_TIMINGS:?}"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || exit 1
original="$script_dir/gradlew.gotham-original"
if [[ ! -f "$original" || -L "$original" || ! -x "$original" ]]; then
  echo 'Missing verified original Gradle wrapper' >&2
  exit 1
fi
started=$SECONDS
status=0
"$original" "$@" || status=$?
if ! printf '%s\t%s\n' "$((SECONDS - started))" "$status" >> "$GOTHAM_GRADLE_TIMINGS"; then
  echo 'Unable to record Gradle timing' >&2
  if (( status != 0 )); then exit "$status"; fi
  exit 1
fi
exit "$status"
