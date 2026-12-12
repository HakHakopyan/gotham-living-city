#!/bin/sh
set -eu
binary="$1"
"$binary" --self-test
if "$binary" >/dev/null 2>&1; then
  echo 'missing arguments should fail' >&2
  exit 1
fi
if "$binary" --models /missing --image /missing --prompts /missing --out /missing >/dev/null 2>&1; then
  echo 'direct inference mode should fail' >&2
  exit 1
fi
response=$(printf '%s\n' '{"image":"relative","prompts":"relative","out":"relative"}' | "$binary" --serve --models /missing)
printf '%s' "$response" | ruby -rjson -e 'j=JSON.parse(STDIN.read); abort "expected error response" unless j["ok"]==false'
echo 'NDJSON invalid request and EOF passed without loading models'
