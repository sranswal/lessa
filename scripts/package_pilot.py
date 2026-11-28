"""Package the tested static builds and committed backend sources."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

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


def inputs():
    tracked = git('ls-tree', '-r', '--name-only', 'HEAD', '--', 'backend/app',
                  'backend/requirements.txt', 'backend/front_door.py', 'backend/pilot.py',
                  'backend/runtime_role.sql', 'deploy/nginx-pilot.conf', 'docs', 'DEPLOYMENT.md').decode().splitlines()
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


def package(output):
    sha = git('rev-parse', 'HEAD').decode().strip()
    if not re.fullmatch(r'[0-9a-f]{40}', sha):
        raise ValueError('Expected an exact Git commit SHA.')
    if git('status', '--porcelain', '--untracked-files=no'):
        raise ValueError('Release packaging requires a clean tracked worktree.')
    entries = dict(inputs())
    if 'backend/pilot.py' not in entries:
        raise ValueError('The source commit is missing the pilot launcher.')
    entries['release.json'] = json.dumps({
        'commit': sha,
        'sha256': {path: hashlib.sha256(data).hexdigest() for path, data in sorted(entries.items())},
    }, indent=2).encode() + b'\n'
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, 'w') as bundle:
        for name, data in sorted(entries.items()):
            info = ZipInfo(name)
            info.external_attr = 0o644 << 16
            bundle.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with output.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    output.with_suffix(output.suffix + '.sha256').write_text(f'{digest}  {output.name}\n', encoding='ascii')
    print(f'Packaged {sha} with {len(entries)} entries. SHA-256 {digest}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    package(parser.parse_args().output)
