# Reference archive recovery — read-only dry-run (rev 8 source pins)

03.12.2026. Scope: PR13 / `feature/component-integration` only. Replaces the obsolete Mac/Downloads instructions. Do not execute the archived `publish.py`: it assumes contract revision 1 and would overwrite later approvals and coverage. No owner-side commands, shared-folder access, or new service are required by this plan.

## Verified recovery plan

- Source HEAD `43190d654da29cb681edf9ead2c74aea206d22f1`, exact recursive tree `50897b7de58867aa74b1be1b07985d190e75debb`; non-truncated. Verified 8/8 contract file pins, 17/17 local RULES pins and CURRENT_STATE contract pointer using the GitHub connector. All five reported source-head checks passed. No original archive destination is currently tracked.
- Existing archive `noir_01_references_complete.zip`, SHA-256 `db4627260350ccc52d94b9f5cbbebe12eb924dd74d71a78679bfcda34a4cf84b`. Actual archive loaded from the existing private Library copy; read only, no execution of bundled code. 20/20 byte counts, SHA-256 and Git blob identities match.
- Dry-run proposes 17 generated concept/category images (32,441,366 original bytes): 9 existing locked roles, 4 conditionally approved category boards, 4 candidates. No approval promotion. Three private screenshot references (2325, 3405, 3406) remain private; do not upload them to the public repository. Existing approved roles and negative-reference identities remain unchanged.
- Local tests: source fixture from verified exact-tree entries, successful 17/3 split, identical-destination reuse, reject destination collision, incomplete tree, changed source tree, changed source pin — 6 checks PASS. Tested code below has Git blob identity `f929bc563f94846a43771d0fb40e4dbd8da0344d`. Fixture tests are not a live publication.
- Civilian and tracked-tractor originals are additional candidates outside this 20-file archive; preserve their separate identities in [hierarchy](reference-hierarchy.md). No new visual sheets, approval or engine evidence in this increment.

## Subsequent authorized transfer

Obtain the exact current branch HEAD and full tree through the existing connector. Reconcile newer contracts instead of bypassing pins. Run the read-only planner with the original archive, exact tree JSON and its SHA. Separately verify all current local-rules pins from the hierarchy receipt. `PROPOSE_ADD` is a plan, not permission to promote status; `KEEP_PRIVATE` must never be published; `REUSE` requires exact byte identity. Only use an authorized binary transfer channel that preserves the original bytes. If none is available, retain the archive privately and do not claim publication. Verify returned blob IDs before creating a candidate tree, preserve all existing entries and approvals, update the registry and world-contract pins in a single guarded commit, and recheck exact HEAD and active CI before fast-forward. Never force, merge, or weaken gates. Do not commit the ZIP or its obsolete publisher, source credentials, or private screenshots. No runtime, APK, or geography changes.

## Tested read-only planner

The original archive/inventory and six case results above are the historical rev 6 receipt. Rev 8 updates the three contract/hierarchy/state source-pin constants to match the vehicle generation policy; the original planner logic and archive identity are unchanged. Reconcile all 58 local-rule pins independently before any actual transfer. No new archive execution or publication is claimed by this pin refresh.

The following source is the tested offline planner, retained here as documentation rather than a new production tool or CI workflow. It accepts explicit paths only and has no network or publication mode.

```python
"""Read-only plan for exact Noir_01 originals. Never executes archived code."""
import argparse
import hashlib
import json
from pathlib import PurePosixPath
from zipfile import ZipFile

ARCHIVE_SHA = 'db4627260350ccc52d94b9f5cbbebe12eb924dd74d71a78679bfcda34a4cf84b'
PREFIX = 'world-definition/noir_01/'
PINS = {
    PREFIX + 'world-contract.md': '59b87c5aa707627441e2fb06b45f016f431ac924',
    'docs/CURRENT_STATE.md': 'b6b80c2816d1e494cbdac9b25334e7a06ed31fbf',
    PREFIX + 'reference-hierarchy.md': 'e97f08c0ea06892c1b5e5fc75643a5133ee39437',
    PREFIX + 'visual-direction-lock.md': '29f923cc0325e74de752a7737c02e103ef7e9c00',
    PREFIX + 'category-references.md': 'e5e366fb092815c266bbf60091f9f5cf1a53f4c1',
    PREFIX + 'architecture-map.md': 'd9c05e76fe2bf8cc7836c0e6823aaf9c6299d419',
    PREFIX + 'visual-target-01.webp': '930533d412ed7f46e124a81709e75dc42b25a850',
    PREFIX + 'category-reference-index.webp': '30c846af955c5b4858f1ead417adc00a4ef1e5c5',
    PREFIX + 'art-direction.json': '15a3479a97cbb159c15068a9e7547eb622c54c6d',
    PREFIX + 'street-presentation.json': '3f1a92db8c7ae2805e02669a3384c287184408f1',
}
PRIVATE = {'supporting', 'material_comparison', 'rejected_cartoon'}
CONDITIONAL = {'vehicles_v2', 'characters_v3', 'animals_v2', 'vegetation_v2'}
CANDIDATES = {'vehicles_v3', 'characters_v4', 'animals_v3', 'vegetation_v3'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_source(tree, expected_tree):
    require(tree.get('sha') == expected_tree and not tree.get('truncated'),
            'Source changed or incomplete; reconcile against new HEAD')
    existing = {x['path']: x['sha'] for x in tree['tree']}
    require(all(existing.get(p) == h for p, h in PINS.items()), 'Source pin changed')


def plan(archive, tree):
    require(hashlib.sha256(open(archive, 'rb').read()).hexdigest() == ARCHIVE_SHA,
            'Archive identity changed')
    require(not tree.get('truncated'), 'Incomplete Git tree')
    existing = {x['path']: x['sha'] for x in tree['tree']}
    out = []
    with ZipFile(archive) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), 'Duplicate ZIP entry')
        rows = json.loads(z.read('noir-originals/reference-manifest.json'))
        require(len(rows) == len({r['role'] for r in rows}) == len({r['path'] for r in rows}) == 20,
                'Reference inventory changed')
        for r in rows:
            path, role = r['path'], r['role']
            require(path.startswith(PREFIX) and '..' not in PurePosixPath(path).parts and '\\' not in path,
                    'Unsafe reference path')
            raw = z.read('noir-originals/' + path)
            digest = hashlib.sha256(raw).hexdigest()
            blob = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
            require((len(raw), digest, blob) == (r['bytes'], r['sha256'], r['git_blob']),
                    'Original identity changed: ' + role)
            if role in PRIVATE:
                status, action = 'PRIVATE_REFERENCE_ONLY', 'KEEP_PRIVATE'
            else:
                status = 'CANDIDATE' if role in CANDIDATES else ('CONDITIONAL' if role in CONDITIONAL else 'EXISTING_LOCKED_ROLE')
                require(path not in existing or existing[path] == blob, 'Destination conflict: ' + path)
                action = 'REUSE' if path in existing else 'PROPOSE_ADD'
            out.append(dict(path=path, role=role, sha256=digest, git_blob=blob, bytes=len(raw),
                            status=status, action=action))
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive')
    p.add_argument('git_tree_json')
    p.add_argument('expected_tree', help='Exact tree SHA obtained from the current authorized branch HEAD')
    a = p.parse_args()
    with open(a.git_tree_json, encoding='utf-8') as f:
        tree = json.load(f)
    check_source(tree, a.expected_tree)
    print(json.dumps(plan(a.archive, tree), indent=2))
```

## Measured mobile Definition delivery budget — candidate only (03.12.2026)

This is a separate, read-only transport-sizing experiment, not a change to the original archive, the reference hierarchy, visual approval, or runtime city. Exact input is the recovered archive SHA-256 `db4627260350ccc52d94b9f5cbbebe12eb924dd74d71a78679bfcda34a4cf84b` (identity checked on this copy); 16 actual generated category boards, each 1448×1086, excluding the four world-level images and private screenshots. Their raw original image payload is 32,277,380 bytes; median 2,040,809, maximum 2,297,706 bytes. The sample includes candidate boards, not 16 new accepted references.

**Concrete transport constraint:** Storage Manager [DefinitionArchive.kt](https://github.com/HakHakopyan/android-storage-manager/blob/1e18db349d0825a7bff94f03d3cc0ae2e8afcaa44d3a05bf3dc43e05b41a534c/app/src/main/java/lab/storage/DefinitionArchive.kt) limits expanded archives to 128 MiB, index to 2 MiB and inventory to 4000 files; [DefinitionCache.kt](https://github.com/HakHakopyan/android-storage-manager/blob/1e18db349d0825a7bff94f03d3cc0ae2e8afcaa44d3a05bf3dc43e05b41a534c/app/src/main/java/lab/storage/DefinitionCache.kt) limits the private Definition cache to 512 MiB and preserves existing archives. At the observed mean image size, 520 independent originals alone would occupy approximately 1000.42 MiB expanded (1139.46 MiB if each were the observed maximum). These are extrapolations, not measured sizes of the uncreated 520 sheets. A single full-original phone Definition archive would not fit at this density; source originals still must be full-resolution and immutable.

Measured in memory with Pillow 12.3.0 / libwebp 1.6.0; RGB, aspect-preserving LANCZOS thumbnail, WebP method 4, every output decoded and dimensions verified (48/48). No derived bytes were added to Git or the accepted registry.

| Maximum edge / WebP quality | Mean bytes (rounded) | Maximum bytes | 520 at mean, MiB | 520 at sample maximum, MiB |
|---|---:|---:|---:|---:|
| 1448 / 85 | 278186 | 360534 | 137.96 | 178.79 |
| 1200 / 85 | 216720 | 278908 | 107.47 | 138.31 |
| 1024 / 80 | 145679 | 188240 | 72.24 | 93.35 |

Opened the 1024/80 vehicle and character derivatives: large vehicle and clothing silhouettes and color relationships remain readable, but small linework is less crisp than the original. This is a **navigation preview candidate**, never source material for construction, final visual review, or evidence that a node owns an approved reference. Small annotations and fine-detail comparisons require the original. No claim about actual Android WebView display, zoom, performance or acceptance.

**Candidate delivery policy, not enabled:** retain original bytes and approved source hashes in the authoring library; a mobile derivative has a separate filename, explicit preview role, source SHA-256, derivative SHA-256, codec settings and dimensions. Never point a source pin to a derivative. A starting budget of 192,000 bytes per preview and at most 96 MiB aggregate preview bytes allows one preview for each of 520 nodes with room for index/rules and metadata under the existing 128 MiB hard expanded bound. Check actual inventory and expanded sizes (including index), count all variants, and check remaining private cache capacity before any publication. A real package exceeding any bound is BLOCKED, not truncated, silently re-encoded, or counted complete. Additional historical boards consume budget too. The proposal does not relax Android checks, introduce a new archive format or require a new APK. If legibility is insufficient, keep originals available privately for exact review and reconsider delivery selection explicitly, not the art direction.

Existing diagnostic schema-1 archive `gotham-definition-diagnostic-728f79f4-v1.zip` SHA-256 `7b182e070ede4c1f838d8886e52ab23e5fc09182562a9467d4420379591468b4`: measured 1,822,184 ZIP bytes, 1,847,157 expanded bytes, 8,181 index bytes, 18 nodes, 18 inventory files, 19 entries including index. Bound to the existing runtime package SHA `728f79f45a60dbaf085ae687e58b4852e7c85cf9cae3d2c8afcaeababccd9def`; unchanged. This check is sizing only, not a repetition of its previous content/inventory validation. Android exact-version, latest, offline, UI and upgrade tests NOT_RUN (no ADB, emulator or device in the execution environment). No new private diagnostic data was published.

Reproduction (explicit local archive path only; no extraction, network, publication or writing to originals):

```python
import hashlib, io, statistics, sys
from pathlib import Path
from zipfile import ZipFile
from PIL import Image, features

p = Path(sys.argv[1])
assert hashlib.sha256(p.read_bytes()).hexdigest() == (
    'db4627260350ccc52d94b9f5cbbebe12eb924dd74d71a78679bfcda34a4cf84b'
)
with ZipFile(p) as z:
    images = [z.read(x) for x in z.infolist()
              if '/references/' in x.filename
              and '/noir_01/references/' not in x.filename
              and x.filename.lower().endswith(('.png', '.webp', '.jpg', '.jpeg'))]
assert len(images) == 16
print(Image.__version__, features.version('webp'))
print(sum(map(len, images)), statistics.median(map(len, images)), max(map(len, images)))
for edge, quality in [(1448, 85), (1200, 85), (1024, 80)]:
    sizes = []
    for data in images:
        im = Image.open(io.BytesIO(data)).convert('RGB')
        im.thumbnail((edge, edge), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        im.save(out, 'WEBP', quality=quality, method=4)
        raw = out.getvalue()
        with Image.open(io.BytesIO(raw)) as decoded:
            decoded.load()
            assert decoded.size == im.size
        sizes.append(len(raw))
    mean, maximum = statistics.mean(sizes), max(sizes)
    print(edge, quality, round(mean), maximum,
          round(mean * 520 / 2**20, 2), round(maximum * 520 / 2**20, 2))
```

[Category registry](category-references.md) · [World contract](world-contract.md) · [CURRENT_STATE](../../docs/CURRENT_STATE.md).
