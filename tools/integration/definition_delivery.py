"""Offline, immutable-input Definition preview delivery. No network or original publication."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from PIL import Image, features

PROFILE = 'navigation-webp-1024-q80-v1'
MIB = 1024 * 1024
MAX_PREVIEW = 192_000
MAX_IMAGES = 96 * MIB
MAX_EXPANDED = 128 * MIB
MAX_ZIP = 96 * MIB
MAX_INDEX = 2 * MIB
MAX_FILES = 4000
MAX_SOURCE_IMAGE = 32 * MIB
MAX_TEXT = 512 * 1024
STATUS = {'APPROVED', 'CONDITIONAL', 'CANDIDATE', 'REJECTED', 'BLOCKED_REFERENCE'}
HASH = re.compile(r'[a-f0-9]{64}\Z')
PROJECT = re.compile(r'[a-z][a-z0-9-]{0,62}\Z')
VERSION = re.compile(r'v_(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def canonical(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode('utf-8')


def unique_json(raw):
    def pairs(items):
        out = {}
        for k, v in items:
            need(k not in out, 'Duplicate JSON key')
            out[k] = v
        return out
    return json.loads(raw, object_pairs_hook=pairs)


def safe(s):
    return isinstance(s, str) and 0 < len(s) <= 1024 and all(
        p not in ('', '.', '..') and ':' not in p for p in s.split('/')) and '\\' not in s and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in s)


def label(s):
    return isinstance(s, str) and bool(s.strip()) and len(s) <= 512 and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in s)


def digest(s):
    return isinstance(s, str) and HASH.fullmatch(s) is not None


def read_member(z, name, maximum):
    info = z.getinfo(name)
    need(not info.is_dir() and 0 < info.file_size <= maximum, 'Member size: ' + name)
    with z.open(info) as f:
        raw = f.read(maximum + 1)
    need(len(raw) == info.file_size, 'Member length: ' + name)
    return raw


def preview(raw):
    need(len(raw) <= MAX_SOURCE_IMAGE, 'Source image exceeds limit')
    with Image.open(io.BytesIO(raw)) as im:
        need(im.format in {'PNG', 'JPEG', 'WEBP'} and getattr(im, 'n_frames', 1) == 1, 'Expected static image')
        need(0 < im.width * im.height <= 32_000_000, 'Source pixel bound')
        im.load()
        # Do not silently drop transparency or rotate approved source pixels.
        need('A' not in im.getbands() and 'transparency' not in im.info and im.getexif().get(274, 1) == 1, 'Unsupported alpha or orientation')
        rgb = im.convert('RGB')
        rgb.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
        size = rgb.size
        out = io.BytesIO()
        rgb.save(out, 'WEBP', quality=80, method=4)
    result = out.getvalue()
    need(0 < len(result) <= MAX_PREVIEW and sha(result) != sha(raw), 'Preview exceeds budget or equals original')
    # Match the Storage Manager static single-chunk WebP header gate.
    need(result[:4] == b'RIFF' and result[8:16] == b'WEBPVP8 ' and int.from_bytes(result[4:8], 'little') + 8 == len(result), 'Unexpected WebP container')
    chunk = int.from_bytes(result[16:20], 'little')
    need(chunk >= 10 and 20 + chunk + (chunk & 1) == len(result) and result[23:26] == b'\x9d\x01\x2a', 'Unexpected WebP bitstream')
    with Image.open(io.BytesIO(result)) as decoded:
        decoded.load()
        need(decoded.size == size and max(size) <= 1024, 'Preview decode mismatch')
    return result


def pack(source, expected_sha, version, output, evidence=None, evidence_sha=None, runtime=None):
    """Convert explicit original-bearing indexed archive into compact schema 2.

    Optional evidence JSON is an explicitly selected, trusted authoring receipt,
    not automatic proof of artistic quality. Its frames must match actual local
    files and the exact runtime package. Never infer pairs from filenames.
    """
    source, output = Path(source), Path(output)
    need(digest(expected_sha) and file_sha(source) == expected_sha, 'Source archive digest mismatch')
    v = VERSION.fullmatch(version)
    need(v and all(int(x) <= 2147483647 for x in v.groups()), 'Invalid version')
    need(not output.exists() and output.parent.is_dir(), 'Output must be a new directory')
    data, nodes, images, pairs = {}, [], set(), 0
    with ZipFile(source) as z:
        entries = z.infolist()
        names = [e.filename for e in entries]
        need(len(entries) <= MAX_FILES + 1 and len(names) == len(set(names)) and all(safe(n) for n in names), 'Unsafe or duplicate source entry')
        src = unique_json(read_member(z, 'definition-index.json', MAX_INDEX))
        need(src['schema'] in (1, 2) and 'preview_profile' not in src, 'Expected original-bearing archive')
        need(PROJECT.fullmatch(src['project']) and label(src['revision']), 'Invalid project or revision')
        runtime_sha = src.get('package_sha256')
        need(src['schema'] != 1 or digest(runtime_sha), 'Missing exact legacy world binding')
        if runtime is not None:
            actual = file_sha(runtime)
            need(runtime_sha is None or actual == runtime_sha, 'Runtime binding mismatch')
            runtime_sha = actual
        inventory = src['files']
        need(0 < len(inventory) <= MAX_FILES and set(names) == set(inventory) | {'definition-index.json'}, 'Source inventory mismatch')
        need(all(safe(k) and digest(v) for k, v in inventory.items()), 'Invalid source inventory')
        ns = src['nodes']
        paths = {n['path'] for n in ns}
        need(0 < len(ns) <= MAX_FILES and len(paths) == len(ns) and all(safe(p) for p in paths), 'Invalid node tree')
        root = min(paths, key=len)
        need(all(p == root or (p.startswith(root + '/') and p.rsplit('/', 1)[0] in paths) for p in paths), 'Missing parent')
        def owner(path):
            found = [p for p in paths if path.startswith(p + '/')]
            return max(found, key=len) if found else None
        def raw(path, limit):
            need(path in inventory, 'Unlisted source member')
            b = read_member(z, path, limit)
            need(sha(b) == inventory[path], 'Source member hash mismatch: ' + path)
            return b
        def add(path, b, is_image=False):
            need(safe(path) and path not in data, 'Output collision: ' + path)
            data[path] = b
            if is_image:
                images.add(path)
                need(sum(len(data[p]) for p in images) <= MAX_IMAGES, 'Preview aggregate exceeds budget')
            need(len(data) <= MAX_FILES and sum(map(len, data.values())) <= MAX_EXPANDED, 'Archive budget exceeded')
        reference_map = {}
        consumed = set()
        for n in ns:
            p = n['path']
            need(label(n['title']) and n['status'] in STATUS, 'Invalid node metadata')
            need(not n.get('comparisons'), 'Expected original-only source index')
            node = {k: n[k] for k in ('path', 'title', 'status')}
            rules = n.get('rules')
            if rules is not None:
                need(owner(rules) == p and rules.lower().endswith('.md'), 'Rules outside node')
                node['rules'] = rules
            refs = []
            for r in n['references']:
                old = r['path']
                need(owner(old) == p and old not in consumed and label(r['role']) and r['status'] in STATUS, 'Invalid reference')
                b = raw(old, MAX_SOURCE_IMAGE)
                dest = old + '.preview.webp'
                add(dest, preview(b), True)
                consumed.add(old)
                reference_map[(p, old)] = dest
                refs.append({'path': dest, 'role': r['role'], 'status': r['status'], 'source_sha256': inventory[old]})
            node['references'] = refs
            nodes.append(node)
        for name in sorted(set(inventory) - consumed):
            need(owner(name) is not None and Path(name).suffix.lower() in {'.md', '.json', '.txt'}, 'Unexpected non-reference source member: ' + name)
            b = raw(name, MAX_TEXT)
            b.decode('utf-8')
            add(name, b)
        need(all(n.get('rules') is None or n['rules'] in data for n in nodes), 'Missing local rules')
        if evidence is not None:
            evidence = Path(evidence)
            need(runtime is not None and digest(evidence_sha) and file_sha(evidence) == evidence_sha, 'Comparison requires pinned receipt and actual runtime')
            need(evidence.stat().st_size <= MAX_INDEX, 'Evidence index exceeds limit')
            receipt = unique_json(evidence.read_bytes())
            need(receipt['schema'] == 1 and receipt['runtime_sha256'] == runtime_sha and receipt['project'] == src['project'], 'Evidence binding mismatch')
            by_path = {n['path']: n for n in nodes}
            seen = set()
            for row in receipt['frames']:
                node = by_path[row['node']]
                ref = reference_map[(row['node'], row['reference_path'])]
                rel = row['path']
                need(safe(rel) and digest(row['sha256']) and all(label(row[k]) for k in ('variant', 'view', 'condition')), 'Invalid frame evidence')
                f = evidence.parent
                for part in rel.split('/'):
                    f = f / part
                    need(not f.is_symlink(), 'Symlink frame path')
                need(f.is_file() and 0 < f.stat().st_size <= MAX_SOURCE_IMAGE, 'Invalid frame file')
                raw_frame = f.read_bytes()
                need(sha(raw_frame) == row['sha256'], 'Frame digest mismatch')
                key = (node['path'], ref, row['variant'], row['view'], row['condition'])
                need(key not in seen and len(node.get('comparisons', [])) < 64, 'Duplicate or oversized comparisons')
                seen.add(key)
                dest = node['path'] + '/comparison-previews/' + row['sha256'] + '.webp'
                image = preview(raw_frame)
                need(sha(image) != sha(data[ref]), 'Reference and render previews identical')
                if dest in data:
                    need(data[dest] == image and dest in images, 'Render path collision')
                else:
                    add(dest, image, True)
                node.setdefault('comparisons', []).append(dict(reference_path=ref, render_path=dest, frame_sha256=row['sha256'], runtime_sha256=runtime_sha, variant=row['variant'], view=row['view'], condition=row['condition']))
                pairs += 1
    index = dict(schema=2, project=src['project'], revision=src['revision'], version=version, preview_profile=PROFILE, nodes=nodes, files={k: sha(v) for k, v in data.items()})
    index_raw = canonical(index)
    expanded = len(index_raw) + sum(map(len, data.values()))
    need(len(index_raw) <= MAX_INDEX and expanded <= MAX_EXPANDED and data, 'Index/expanded budget exceeded')
    name = 'definition-' + src['project'] + '-' + version + '.zip'
    with tempfile.TemporaryDirectory(prefix='.definition-', dir=output.parent) as tmp:
        tmp = Path(tmp)
        archive = tmp / name
        with ZipFile(archive, 'w', compression=ZIP_DEFLATED, compresslevel=6) as z:
            for path, b in sorted({'definition-index.json': index_raw, **data}.items()):
                info = ZipInfo(path, (1980, 1, 1, 0, 0, 0)); info.compress_type = ZIP_DEFLATED
                z.writestr(info, b, compresslevel=6)
        need(archive.stat().st_size <= MAX_ZIP, 'Compressed archive exceeds transport bound')
        with ZipFile(archive) as z:
            need(z.testzip() is None and z.read('definition-index.json') == index_raw and all(sha(z.read(k)) == v for k, v in index['files'].items()), 'Output verification failed')
        manifest = dict(schema=1, project=src['project'], version=version, package_url=name, bytes=archive.stat().st_size, sha256=file_sha(archive))
        report = dict(source_sha256=expected_sha, definition_sha256=manifest['sha256'], runtime_sha256=runtime_sha, runtime_bytes_verified=runtime is not None, evidence_sha256=evidence_sha if evidence is not None else None, nodes=len(nodes), rules=sum('rules' in n for n in nodes), references=sum(len(n['references']) for n in nodes), comparisons=pairs, preview_bytes=sum(len(data[p]) for p in images), expanded_bytes=expanded, files=len(data), pillow=Image.__version__, libwebp=features.version('webp'), art_acceptance='NOT_RUN', device_test='NOT_RUN')
        (tmp / 'definition-manifest.json').write_bytes(canonical(manifest))
        (tmp / 'delivery-receipt.json').write_bytes(canonical(report))
        # Never replace an existing package directory. The explicit local output is not a release.
        output.mkdir()
        for f in tmp.iterdir():
            f.rename(output / f.name)
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('--source-sha256', required=True)
    p.add_argument('--version', required=True); p.add_argument('--output', type=Path, required=True)
    p.add_argument('--evidence', type=Path); p.add_argument('--evidence-sha256'); p.add_argument('--runtime-package', type=Path)
    a = p.parse_args()
    print(json.dumps(pack(a.source, a.source_sha256, a.version, a.output, a.evidence, a.evidence_sha256, a.runtime_package), indent=2))
