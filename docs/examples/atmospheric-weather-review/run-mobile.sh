set -euo pipefail
repo="$PWD"
if (( $# != 2 )); then
    echo "usage: run-mobile.sh SELECTED_STYLE STAGED_DATA_REL" >&2
    exit 2
fi
style="$1"
data_rel="$2"
test -n "$data_rel"
test -f "$style"
[[ "$data_rel" != /* && "/$data_rel/" != *"/../"* && "/$data_rel/" != *"/./"* && "$data_rel" != */ && "$data_rel" != *//* ]]
stage="$RUNNER_TEMP/atmosphere-stage"
review="$repo/build/first-street/atmosphere-review"
py="$RUNNER_TEMP/author-venv/bin/python"
icd="$(find /usr/share/vulkan/icd.d -maxdepth 1 -name 'lvp_icd*.json' -print -quit)"
test -n "$icd"
export VK_DRIVER_FILES="$icd" XDG_RUNTIME_DIR="$RUNNER_TEMP/atmosphere-review-xdg"
mkdir -p "$XDG_RUNTIME_DIR"; chmod 700 "$XDG_RUNTIME_DIR"
test ! -e "$stage"
test ! -e "$review"
python3 tools/integration/street_runtime_bundle.py --stage-review build/phone-bundle "$stage" --style "$style"
cp docs/examples/atmospheric-weather-review/capture.gd.txt "$stage/capture_atmosphere.gd"
data="$stage/$data_rel"
test -d "$data"
log="$RUNNER_TEMP/atmosphere-mobile.log"
timeout --kill-after=20s 360 xvfb-run -a godot --path "$stage" --rendering-method mobile --rendering-driver vulkan --audio-driver Dummy --script res://capture_atmosphere.gd -- "$data/runtime-layout.json" "$data/style.json" "$data" "$review" mobile 2>&1 | tee "$log"
if grep -E 'SCRIPT ERROR:|(^|[[:space:]])ERROR:' "$log"; then exit 1; fi
"$py" docs/examples/atmospheric-weather-review/verify.py "$review" "$data/runtime-layout.json" "$data/style.json" > "$review/verification.json"
"$py" - "$review" "$stage" "$repo/build/phone-delivery/city.zip" "$repo/docs/examples/atmospheric-weather-review/capture.gd.txt" "$repo/docs/examples/atmospheric-weather-review/verify.py" "$(command -v godot)" "$(git rev-parse HEAD)" "$(git rev-parse 'HEAD^{tree}')" "$EXPECTED_HEAD_SHA" "$data_rel" <<'PY'
import hashlib, json, pathlib, re, shutil, sys, zipfile
review, stage, bundle, capture, verifier, godot = map(pathlib.Path, sys.argv[1:7])
checkout, tree, head, data_rel = sys.argv[7:11]
assert all(re.fullmatch(r'[0-9a-f]{40}', value) for value in (checkout, tree, head)), 'source identity'
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()
verified = json.loads((review/'verification.json').read_text())
manifest = json.loads((stage/'review-manifest.json').read_text())
assert verified['renderer'] == 'mobile' and verified['driver'] == 'vulkan', 'not actual Mobile/Vulkan'
assert verified['frame_count'] == 20 and verified['art_acceptance'] is False and verified['device_test'] == 'NOT_RUN'
assert manifest['files'][data_rel+'/runtime-layout.json'] == verified['layout_sha256']
assert manifest['files'][data_rel+'/style.json'] == verified['style_sha256']
assert sha(stage/'capture_atmosphere.gd') == sha(capture), 'stale capture'
assert manifest['bundle_manifest_sha256'] == sha(stage/data_rel/'bundle.json')
with zipfile.ZipFile(bundle) as archive:
    assert hashlib.sha256(archive.read('bundle.json')).hexdigest() == manifest['bundle_manifest_sha256'], 'city ZIP manifest differs'
    for name in ('runtime-layout.json', 'style.json'):
        assert hashlib.sha256(archive.read(name)).hexdigest() == manifest['files'][data_rel+'/'+name], 'city ZIP input differs'
shutil.copyfile(stage/'review-manifest.json', review/'review-manifest.json')
receipt = {'schema': 1, 'scope': 'optional_atmosphere_diagnostic_only', 'source_checkout': checkout, 'source_tree': tree, 'pr_head': head, 'city_zip_sha256': sha(bundle), 'stage_manifest_sha256': sha(review/'review-manifest.json'), 'capture_sha256': sha(capture), 'verifier_sha256': sha(verifier), 'godot_sha256': sha(godot), 'raw_receipt_sha256': sha(review/'receipt.json'), 'verification_sha256': sha(review/'verification.json'), 'renderer': 'mobile', 'driver': 'vulkan', 'art_acceptance': False, 'device_test': 'NOT_RUN'}
(review/'provenance.json').write_text(json.dumps(receipt, indent=2, sort_keys=True)+'\n')
PY
