"""Package the tested static builds and committed backend sources."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIRS = ('web/out', 'flutter_client/build/web')
BLOCKED_SUFFIXES = {'.db', '.sqlite', '.sqlite3', '.pem', '.key', '.pfx', '.zip', '.mp4', '.map', '.symbols'}


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def allowed(path):
    candidate = PurePosixPath(path)
    return candidate.suffix.lower() not in BLOCKED_SUFFIXES and all(
        not part.startswith('.env') and part not in {'__pycache__', 'node_modules', '.git'}
        for part in candidate.parts
    )


def source_inputs():
    """Only committed files; reject unsafe entries rather than silently dropping source."""
    records = git('ls-tree', '-rz', 'HEAD').split(b'\0')
    for record in records:
        if not record:
            continue
        metadata, raw_path = record.split(b'\t', 1)
        mode, kind, oid = metadata.decode().split()
        path = raw_path.decode('utf-8')
        if kind != 'blob' or mode not in ('100644', '100755'):
            raise ValueError('Source archive cannot contain symlinks or submodules.')
        if not allowed(path) and path != '.env.example':
            raise ValueError(f'Blocked source archive path: {path}')
        yield path, git('cat-file', 'blob', oid)


def inputs():
    tracked = git('ls-tree', '-r', '--name-only', 'HEAD', '--', 'backend/app',
                  'backend/requirements.txt', 'backend/front_door.py', 'backend/pilot.py',
                  'backend/runtime_role.sql', 'deploy/nginx-pilot.conf', 'docs', 'DEPLOYMENT.md',
                  'README.md', 'AGENTS.md', 'DEMO.md', 'THIRD_PARTY_NOTICES.md').decode().splitlines()
    for path in tracked:
        if allowed(path):
            yield path, git('show', f'HEAD:{path}')
    for name in BUILD_DIRS:
        directory = ROOT / name
        if not (directory / 'index.html').is_file():
            raise ValueError(f'Missing static build in {name}.')
        for file in sorted(directory.rglob('*')):
            if file.is_file():
                relative = file.relative_to(ROOT).as_posix()
                if file.is_symlink():
                    raise ValueError('Static build contains a symbolic link.')
                if allowed(relative):
                    yield relative, file.read_bytes()


def package(output, *, source_only=False):
    sha = git('rev-parse', 'HEAD').decode().strip()
    if not re.fullmatch(r'[0-9a-f]{40}', sha):
        raise ValueError('Expected an exact Git commit SHA.')
    if git('status', '--porcelain', '--untracked-files=no'):
        raise ValueError('Release packaging requires a clean tracked worktree.')
    entries = dict(source_inputs() if source_only else inputs())
    if 'backend/pilot.py' not in entries:
        raise ValueError('The source commit is missing the pilot launcher.')
    entries['release.json'] = json.dumps({
        'commit': sha,
        'kind': 'source' if source_only else 'pilot',
        'sha256': {path: hashlib.sha256(data).hexdigest() for path, data in sorted(entries.items())},
    }, indent=2).encode() + b'\n'
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, 'w') as bundle:
        for name, data in sorted(entries.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o644 << 16
            bundle.writestr(info, data, compress_type=ZIP_STORED if source_only else ZIP_DEFLATED,
                           compresslevel=None if source_only else 9)
    with output.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    output.with_suffix(output.suffix + '.sha256').write_text(f'{digest}  {output.name}\n', encoding='ascii')
    print(f'Packaged {sha} with {len(entries)} entries. SHA-256 {digest}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--source-only', action='store_true',
                        help='Package the complete committed source; no local build outputs.')
    args = parser.parse_args()
    package(args.output, source_only=args.source_only)
