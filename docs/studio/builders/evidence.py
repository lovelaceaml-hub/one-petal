"""Reconcile the Morning ledgers with available originals without a network request."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]


def rows(name):
    with (ROOT / name).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def digest(f):
    return hashlib.file_digest(f, 'sha256').hexdigest()


def files(work, harbor, walking):
    """Use content as the join key. Store only coded locations, never private paths."""
    found = defaultdict(set)
    for directory, role in [(ROOT / 'film', 'Project'), (work / 'film' / 'assets', 'Restored assets')]:
        if not directory.is_dir():
            raise ValueError('Missing ' + role)
        for path in directory.rglob('*'):
            if (
                path.is_file()
                and not path.is_symlink()
                and path.suffix.lower()
                not in {'.py', '.pyc', '.cpp', '.sh', '.md', '.csv', '.h', '.js', '.html'}
            ):
                with path.open('rb') as f:
                    found[digest(f)].add(role)
    for archive, role in [(harbor, 'Harbor pack'), (walking, 'Walker pack')]:
        with ZipFile(archive) as z:
            for n in z.namelist():
                if n.endswith(('.obj', '.glb', '.bvh', '.target')):
                    with z.open(n) as f:
                        found[digest(f)].add(role)
                if n == 'ny/maps.zip':
                    with ZipFile(io.BytesIO(z.read(n))) as inner:
                        for entry in inner.namelist():
                            if entry.endswith('.json'):
                                with inner.open(entry) as f:
                                    found[digest(f)].add('Harbor maps')
    return found


def extras(desc, ledger):
    """A family has members, not a single-file digest. Preserve each association."""
    refs = []
    for group, catalog in ledger.items():
        for r, item in catalog:
            if not r['sha256']:
                continue
            name = r['file']
            if desc.startswith('polyhaven/') and name.startswith(desc + '/'):
                refs.append(item['id'])
            if group == 'packages':
                if desc.startswith('cherry/') and name.startswith(desc.split('*')[0]):
                    refs.append(item['id'])
                if desc.startswith('terrain/') and desc == name:
                    refs.append(item['id'])
                for lib in ('embree', 'oidn'):
                    if desc.startswith('../world/ext/' + lib) and name.startswith(
                        'programs/' + lib + '-'
                    ):
                        refs.append(item['id'])
    return sorted(set(refs))


def works(desc):
    """Resolve only clearly identified local files. Leave ambiguous descriptors alone."""
    if desc.startswith('fonts/SourceSans3-'):
        return [ROOT / 'film/assets' / name for name in desc.split()]
    if desc.startswith('vegas/data/lidar_half_metre.npz and '):
        return [
            ROOT / 'film/vegas/data' / name
            for name in ('lidar_half_metre.npz', 'ground_height.npy', 'trees.npy')
        ]
    if desc.startswith('vegas/data/block.npz,'):
        return [ROOT / 'film/vegas/data' / name for name in ('block.npz', 'block_wide.npz', 'town.npz')]
    for root in (ROOT / 'film/assets', ROOT / 'film'):
        path = (root / desc).resolve()
        if path.is_relative_to(ROOT / 'film') and path.is_file():
            return [path]
    return []


def reconcile(audit, found):
    ledger = {
        group: list(zip(rows(file), audit[group], strict=True))
        for group, file in [('sources', 'film/assets/SOURCES.csv'), ('packages', 'tools/sources.csv')]
    }
    known = {v['id']: v['sha256'] for seq in ledger.values() for _, v in seq}
    answer = {}
    for group, entries in ledger.items():
        results = []
        for entry, source in entries:
            expected = source['sha256']
            assert (entry['sha256'] or None) == expected
            desc = entry['file']
            row = {'id': source['id'], 'line': source['line'], 'ledger_sha256': expected}
            if expected:
                row['locations'] = sorted(found.get(expected, ()))
                row['state'] = 'Digest matched' if row['locations'] else 'Digest on record'
            else:
                row['related'] = extras(desc, ledger)
                row['related_matches'] = sum(known[k] in found for k in row['related'])
                row['project_copies'] = []
                for path in works(desc):
                    path = path.resolve()
                    if not path.is_relative_to(ROOT / 'film'):
                        raise ValueError('Unexpected path')
                    with path.open('rb') as f:
                        value = digest(f)
                    assert 'Project' in found[value]
                    row['project_copies'].append(
                        dict(
                            file=path.relative_to(ROOT).as_posix(),
                            sha256=value,
                            bytes=path.stat().st_size,
                        )
                    )
                if row['project_copies']:
                    row['state'] = 'Local copy hashed'
                elif row['related']:
                    row['state'] = 'Linked members'
                else:
                    row['state'] = 'Needs source review'
            results.append(row)
        answer[group] = results
    return answer


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('audit', 'stage', 'harbor', 'walkers', 'output'):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    if args.output.resolve().is_relative_to(ROOT):
        cli.error('Choose a private output outside the project')
    evidence = reconcile(
        json.loads(args.audit.read_text()), files(args.stage, args.harbor, args.walkers)
    )
    counts = {k: dict(Counter(x['state'] for x in v)) for k, v in evidence.items()}
    print(counts)
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(
            dict(
                edition='Morning',
                method='SHA-256 of local bytes and uncompressed archive members',
                scope='A content match does not establish usage, independent provenance or rights.',
                definitions={
                    'Digest matched': 'File bytes agree with a recorded digest.',
                    'Digest on record': 'No matching copy in the checked locations.',
                    'Linked members': 'Related records have their own hashes. Check scope.',
                    'Local copy hashed': 'Current bytes recorded without an upstream digest.',
                    'Needs source review': 'No digest or direct join in this review.',
                },
                counts=counts,
                **evidence,
            ),
            f,
            indent=2,
        )
        f.write('\n')


if __name__ == '__main__':
    main()
