# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp==1.30.0"]
# ///
"""Read-only World Factory inspection over MCP stdio; Blender runs in isolated processes."""
import argparse
import asyncio
import json
from math import isfinite
import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter
from urllib.parse import quote

from anyio import CancelScope
from mcp.server.fastmcp import FastMCP

sys.path.insert(0, str(Path(__file__).resolve().parent))
from card import load_card, read
from hierarchy import load_tree, leaf_ids

parser = argparse.ArgumentParser()
parser.add_argument("--workspace", type=Path, required=True)
parser.add_argument("--blender", type=Path, required=True)
args = parser.parse_args()
if not args.workspace.is_absolute() or not args.workspace.is_dir():
    parser.error("--workspace must be an absolute existing directory")
WORKSPACE = args.workspace.resolve()
BLENDER = args.blender.resolve()
if not BLENDER.is_file() or not os.access(BLENDER, os.X_OK):
    parser.error("--blender must be an executable file")
HERE = Path(__file__).resolve().parent
mcp = FastMCP("World Factory Review")
BINDING_PREVIEW_LIMIT = 12
BLENDER_GATE = asyncio.Semaphore(1)


def confined(path, parent=WORKSPACE):
    path = (parent / path).resolve(strict=True)
    if not path.is_relative_to(WORKSPACE) or not path.is_file():
        raise ValueError(f"Input must be a file within workspace: {path}")
    return path


def require_suffix(path, suffix):
    if path.suffix.lower() != suffix:
        raise ValueError(f'Expected {suffix} input: {path.name}')


def validate_refs(path, kind):
    """Validate only references consumed by the existing card and review readers."""
    data = read(path)
    def pinned(entry):
        return confined(entry['path'], path.parent)
    if kind == 'job':
        for key in ('baseline', 'cameras'):
            confined(data[key], path.parent)
        validate_refs(confined(data['breakdown'], path.parent), 'breakdown')
        if data.get('dimensions'):
            validate_refs(confined(data['dimensions'], path.parent), 'dimensions')
        if 'reference_evidence' in data:
            pinned(data['reference_evidence'])
    elif kind == 'breakdown':
        pinned(data['reference'])
    elif kind == 'dimensions':
        pinned(data['reference_breakdown'])
        for catalog in data.get('catalogs', []):
            pinned(catalog)
    elif kind == 'spec':
        if 'group_tree' in data:
            pinned(data['group_tree'])
        for view in data.get('views', {}).values():
            for shape in [view.get('assembly', {}), *view.get('parts', {}).values()]:
                if 'mask' in shape:
                    pinned(shape['mask'])


def inputs(job, spec=None, candidate=None):
    job = confined(Path(job))
    require_suffix(job, '.json')
    validate_refs(job, 'job')
    card = load_card(job)
    result = {'job': job, 'card': card}
    if spec is not None:
        spec = confined(Path(spec))
        require_suffix(spec, '.json')
        validate_refs(spec, 'spec')
        document = read(spec)
        if document.get('reference_sha256') != card['reference_sha256']:
            raise ValueError('Spec references another reference image')
        if document.get('definition_node') != card['definition_node']:
            raise ValueError('Spec belongs to another Definition node')
        labels = {p['id']: p['label'] for p in card['parts']}
        if 'group_tree' in document:
            _, tree = load_tree(spec.parent, document['group_tree'], card['definition_node'], labels)
        else:
            tree = {'id': card['definition_node'], 'label': card['label'], 'kind': 'assembly',
                    'children': [{'id': key, 'label': label, 'kind': 'part', 'children': []} for key, label in labels.items()]}
        result.update(spec=spec, document=document, tree=tree, hierarchical='group_tree' in document)
    if candidate is not None:
        result['candidate'] = confined(Path(candidate))
        require_suffix(result['candidate'], '.blend')
    return result


def select(tree, node_id):
    if node_id is None:
        return tree
    todo = [tree]
    while todo:
        node = todo.pop()
        if node['id'] == node_id:
            return node
        todo.extend(node['children'])
    raise ValueError(f'Unknown node: {node_id}')


async def stop_blender(process):
    if process.returncode is not None:
        return
    try:
        process.terminate()
    except ProcessLookupError:
        pass
    try:
        await asyncio.wait_for(process.wait(), timeout=5)
    except asyncio.TimeoutError:
        try:
            process.kill()
        except ProcessLookupError:
            pass
        await process.wait()


async def run(script, arguments, timeout=600):
    queued = perf_counter()
    async with BLENDER_GATE:
        parent = WORKSPACE / '.world-factory-mcp'
        parent.mkdir(exist_ok=True)
        if parent.is_symlink() or not parent.resolve().is_relative_to(WORKSPACE):
            raise ValueError('Report directory must remain inside workspace')
        folder = Path(tempfile.mkdtemp(prefix='run-', dir=parent))
        cmd = [str(BLENDER), '--background', '--factory-startup', '--disable-autoexec',
               '--python-exit-code', '1', '--python', str(HERE / script), '--', *map(str, arguments(folder))]
        stdout_path, stderr_path = folder / 'stdout.log', folder / 'stderr.log'
        started = perf_counter()
        status = 'ok'
        with stdout_path.open('wb') as stdout, stderr_path.open('wb') as stderr:
            process = await asyncio.create_subprocess_exec(
                *cmd, stdin=asyncio.subprocess.DEVNULL, stdout=stdout, stderr=stderr, cwd=WORKSPACE,
            )
            try:
                await asyncio.wait_for(process.wait(), timeout=timeout)
            except asyncio.TimeoutError:
                status = 'timeout'
                await stop_blender(process)
            except asyncio.CancelledError:
                with CancelScope(shield=True):
                    await stop_blender(process)
                    (folder / 'cancelled.json').write_text(
                        json.dumps({'status': 'cancelled', 'blender_pid': process.pid,
                                    'returncode': process.returncode}) + '\n', encoding='utf-8',
                    )
                raise
        result = {'status': status, 'run_path': str(folder),
                  'queued_s': round(started - queued, 3), 'elapsed_s': round(perf_counter() - started, 3)}
        if status == 'timeout':
            return {**result, 'message': f'Blender timed out after {timeout}s'}
        if process.returncode:
            tail = bytearray()
            for path in (stderr_path, stdout_path):
                with path.open('rb') as stream:
                    stream.seek(max(0, path.stat().st_size - 2500))
                    tail.extend(stream.read())
                    tail.extend(b'\n')
            return {**result, 'status': 'error', 'exit_code': process.returncode,
                    'message': tail.decode('utf-8', errors='replace')}
        return result


@mcp.tool()
def inspect_definition(job: str, spec: str, node_id: str | None = None) -> dict:
    """Resolve hierarchy and identify bound, unbound, and annotated parts in a Definition."""
    data = inputs(job, spec)
    node = select(data['tree'], node_id)
    ids = set(leaf_ids(node))
    parts = [p for p in data['card']['parts'] if p['id'] in ids]
    coverage = {'bound': [p['id'] for p in parts if p['geometry']],
                'unbound': [p['id'] for p in parts if not p['geometry']]}
    annotations = {view: sorted(ids.intersection(plan['parts'])) for view, plan in data['document']['views'].items()}
    if node['kind'] != 'part':
        parts = [{'id': p['id'], 'label': p['label'], 'action': p['action'],
                  'binding_count': len(p['geometry'])} for p in parts]
    return {'definition_node': data['card']['definition_node'], 'node': node, 'hierarchical': data['hierarchical'],
            'parts': parts, 'coverage': {**coverage, 'annotated_by_view': annotations}}


@mcp.tool()
async def inspect_scene(job: str, spec: str, candidate: str, node_id: str) -> dict:
    """Inspect selected group bindings and evaluated world-space geometry."""
    data = inputs(job, spec, candidate)
    node = select(data['tree'], node_id)
    ids = leaf_ids(node)
    result = await run('mcp_scene.py', lambda f: ['scene', '--job', data['job'], '--candidate', data['candidate'],
                  '--parts', json.dumps(ids), '--out', f / 'result.json'])
    if result['status'] == 'ok':
        details_path = Path(result['run_path']) / 'result.json'
        result.update(read(details_path), node_id=node['id'], details_path=str(details_path))
        for part in result['parts']:
            bindings = part['bindings']
            part['binding_count'] = len(bindings)
            part['bindings_truncated'] = len(bindings) > BINDING_PREVIEW_LIMIT
            part['bindings'] = bindings[:BINDING_PREVIEW_LIMIT]
            if 'evaluated_sources' in part:
                part['evaluated_sources'] = part['evaluated_sources'][:BINDING_PREVIEW_LIMIT]
    return result


@mcp.tool()
async def inspect_mesh_islands(candidate: str, object_id: str, limit: int = 20, min_faces: int = 1,
                         bounds_cm: list[list[float]] | None = None) -> dict:
    """Summarize disconnected components of a stable-ID mesh, sorted by face count."""
    candidate = confined(Path(candidate))
    require_suffix(candidate, '.blend')
    if bounds_cm is not None:
        if len(bounds_cm) != 2 or any(len(row) != 3 for row in bounds_cm) or any(
            isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v)
            for row in bounds_cm for v in row) or any(bounds_cm[0][i] > bounds_cm[1][i] for i in range(3)):
            raise ValueError('bounds_cm must contain finite ordered min and max 3-vectors')
    if not object_id.strip() or not 1 <= limit <= 100 or min_faces < 1:
        raise ValueError('Expected object_id, limit 1..100 and positive min_faces')
    result = await run('mcp_scene.py', lambda f: ['islands', '--candidate', candidate, '--object-id', object_id,
                  '--limit', limit, '--min-faces', min_faces, '--bounds', json.dumps(bounds_cm), '--out', f / 'result.json'])
    if result['status'] == 'ok':
        result.update(read(Path(result['run_path']) / 'result.json'))
    return result


@mcp.tool()
async def check_geometry(job: str, candidate: str, changed: list[str] | None = None) -> dict:
    """Run existing dimension and clearance checks for all or selected changed parts."""
    data = inputs(job, candidate=candidate)
    unknown = set(changed or ()) - {p['id'] for p in data['card']['parts']}
    if unknown:
        raise ValueError(f'Unknown changed parts: {sorted(unknown)}')
    profile = data['card']['geometry_checks']
    follow = set(changed or ())
    if not any(not follow or follow.intersection(pair['parts']) for pair in profile.get('clearances', [])) and not any(
            not follow or part in follow for part in profile.get('bounds_cm', {})):
        raise ValueError('No checks configured for the selected parts')
    result = await run('mcp_scene.py', lambda f: ['checks', '--job', data['job'], '--candidate', data['candidate'],
                  '--parts', json.dumps(changed or []), '--out', f / 'result.json'])
    if result['status'] == 'ok':
        result.update(read(Path(result['run_path']) / 'result.json'))
    return result


@mcp.tool()
async def review_candidate(job: str, spec: str, candidate: str, node_id: str | None = None) -> dict:
    """Run full fixed-camera review and return per-view assessment and report path."""
    data = inputs(job, spec, candidate)
    node = select(data['tree'], node_id)
    result = await run('assembly_review.py', lambda f: ['--job', data['job'], '--spec', data['spec'],
                  '--candidate', data['candidate'], '--out', f / 'report'])
    if result['status'] != 'ok':
        return result
    folder = Path(result['run_path']) / 'report'
    receipt_path = folder / 'assembly.json'
    report = read(receipt_path)
    report_path = folder / 'index.html'
    ids = set(leaf_ids(node))
    views = {}
    for key, view in report['views'].items():
        views[key] = {'alignment': view.get('alignment'), 'assembly': view.get('assembly'),
                      'parts': {k: v for k, v in view.get('parts', {}).items() if k in ids},
                      'group': view.get('groups', {}).get(node['id'])}
    result.update(report_path=str(report_path), receipt_path=str(receipt_path),
                  report_url=report_path.as_uri() +
                  ('#node=' + quote(node_id, safe='') if node_id and data['hierarchical'] else ''),
                  assessment=report['assessment'], node=node['id'], views=views)
    return result


@mcp.tool()
async def preview_workbench(job: str, baseline: str, candidate: str, subject_collection: str,
                            profile: str = 'object', preset: str = 'draft',
                            views: list[str] | None = None, context_collection: str | None = None,
                            template_file: str | None = None, reference_report: str | None = None,
                            reuse_baseline: str | None = None) -> dict:
    """Compare saved scenes; reuse a pinned draft baseline for repeat previews."""
    data = inputs(job, candidate=candidate)
    before = confined(Path(baseline))
    require_suffix(before, '.blend')
    if profile not in {'object', 'facade', 'street'} or preset not in {'draft', 'form', 'material'}:
        raise ValueError('Unknown workbench profile or preset')
    if not subject_collection.strip():
        raise ValueError('Choose a subject collection')
    selected = views or []
    if len(set(selected)) != len(selected) or set(selected) - {'front', 'rear', 'left', 'right', 'top', 'three-quarter', 'street-level'}:
        raise ValueError('Provide distinct standard workbench view IDs')
    template = None
    if template_file is not None:
        template = confined(Path(template_file))
        require_suffix(template, '.blend')
    report = None
    if reference_report is not None:
        report = confined(Path(reference_report))
        require_suffix(report, '.json')
        confined('index.html', report.parent)
    baseline_receipt = None
    if reuse_baseline is not None:
        if preset != 'draft':
            raise ValueError('Reusing the baseline is only available for draft previews')
        baseline_receipt = confined(Path(reuse_baseline))
        require_suffix(baseline_receipt, '.json')
    def arguments(folder):
        args = ['--job', data['job'], '--baseline', before, '--candidate', data['candidate'],
                '--subject-collection', subject_collection, '--profile', profile,
                '--preset', preset, '--out', folder / 'workbench']
        for view in selected:
            args.extend(('--view', view))
        if context_collection is not None:
            args.extend(('--context-collection', context_collection))
        if template is not None:
            args.extend(('--template-file', template))
        if report is not None:
            args.extend(('--reference-report', report))
        if baseline_receipt is not None:
            args.extend(('--reuse-baseline', baseline_receipt))
        return args
    result = await run('workbench.py', arguments)
    if result['status'] != 'ok':
        return result
    workspace = Path(result['run_path']) / 'workbench'
    report = workspace / 'index.html'
    return {**result, 'profile': profile, 'preset': preset, 'report_path': str(report),
            'report_url': report.as_uri(), 'receipt_path': str(workspace / 'workbench.json'),
            'reused_baseline': baseline_receipt is not None}


@mcp.tool()
async def edit_workbench(source: str, plan: str, apply: bool = False) -> dict:
    """Inspect an exact pinned translation or scale plan, optionally apply it to a new scene."""
    source_path = confined(Path(source))
    require_suffix(source_path, '.blend')
    plan_path = confined(Path(plan))
    require_suffix(plan_path, '.json')
    document = read(plan_path)
    selection = document.get('selection', {})
    if 'selection_path' in selection:
        confined(selection['selection_path'], plan_path.parent)
    def arguments(folder):
        args = ['--source', source_path, '--plan', plan_path, '--out', folder / 'edit']
        if apply:
            args.append('--apply')
        return args
    result = await run('workbench_edit.py', arguments)
    if result['status'] == 'ok':
        workspace = Path(result['run_path']) / 'edit'
        result['receipt_path'] = str(workspace / 'receipt.json')
        result['edit'] = read(workspace / 'receipt.json')
        if apply:
            result['candidate_path'] = str(workspace / 'result.blend')
    return result


if __name__ == '__main__':
    mcp.run(transport='stdio')
