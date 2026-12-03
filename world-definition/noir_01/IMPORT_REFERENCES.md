# Reference archive recovery — read-only dry-run (rev 6)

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
    PREFIX + 'world-contract.md': '15528f7601def56c4e8cbd037d3a907b0a95888a',
    'docs/CURRENT_STATE.md': 'b9a2ccf706e14966e3a407d78bac1dfce2194808',
    PREFIX + 'reference-hierarchy.md': '4f096ddf5474a1896a1eaeeb042446bbe5eeed3f',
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

[Category registry](category-references.md) · [World contract](world-contract.md) · [CURRENT_STATE](../../docs/CURRENT_STATE.md).
