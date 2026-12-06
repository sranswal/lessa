"""Release checks use disposable Git repositories, never user history."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

import pytest

spec = importlib.util.spec_from_file_location(
    'package_pilot', Path(__file__).resolve().parents[2] / 'scripts/package_pilot.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


@pytest.fixture
def source(tmp_path, monkeypatch):
    root = tmp_path / 'source'
    root.mkdir()
    def git(*args):
        return subprocess.check_output(['git', '-C', str(root), *args])
    git('init', '-q')
    git('config', 'user.name', 'Release fixture')
    git('config', 'user.email', 'release@fixture.test')
    (root / 'backend').mkdir()
    (root / 'backend/pilot.py').write_text('# synthetic launcher\n')
    (root / 'README.md').write_text('Synthetic setup instructions\n')
    (root / '.env.example').write_text('DEMO_MODE=true\n')
    git('add', '.')
    git('commit', '-qm', 'test: synthetic release source')
    monkeypatch.setattr(release, 'ROOT', root)
    return root, git


def test_source_archive_is_reproducible_and_excludes_untracked_data(source, tmp_path):
    root, git = source
    (root / '.env').write_text('synthetic private configuration')
    (root / 'private.sqlite3').write_bytes(b'synthetic data')
    first, second = tmp_path / 'one.zip', tmp_path / 'two.zip'
    release.package(first, source_only=True)
    release.package(second, source_only=True)
    assert first.read_bytes() == second.read_bytes()
    assert first.with_suffix('.zip.sha256').read_text().split()[0] == hashlib.sha256(first.read_bytes()).hexdigest()
    with ZipFile(first) as bundle:
        manifest = json.loads(bundle.read('release.json'))
        assert manifest['commit'] == git('rev-parse', 'HEAD').decode().strip()
        assert manifest['kind'] == 'source'
        assert set(bundle.namelist()) == {'.env.example', 'README.md', 'backend/pilot.py', 'release.json'}
        for path, digest in manifest['sha256'].items():
            assert hashlib.sha256(bundle.read(path)).hexdigest() == digest


def test_source_archive_refuses_dirty_or_unsafe_committed_inputs(source, tmp_path):
    root, git = source
    (root / 'README.md').write_text('Changed setup\n')
    with pytest.raises(ValueError, match='clean tracked'):
        release.package(tmp_path / 'dirty.zip', source_only=True)
    (root / 'private.key').write_text('synthetic fixture only')
    git('add', '.')
    git('commit', '-qm', 'test: unsafe synthetic entry')
    with pytest.raises(ValueError, match='Blocked source archive path'):
        release.package(tmp_path / 'unsafe.zip', source_only=True)


def test_runtime_archive_retains_project_license(source, tmp_path):
    root, git = source
    license_text = 'Synthetic project license fixture\n'
    (root / 'LICENSE').write_text(license_text)
    git('add', 'LICENSE')
    git('commit', '-qm', 'test: add license fixture')
    for build in release.BUILD_DIRS:
        directory = root / build
        directory.mkdir(parents=True)
        (directory / 'index.html').write_text('<html>Synthetic build</html>')
    archive = tmp_path / 'runtime.zip'
    release.package(archive)
    with ZipFile(archive) as bundle:
        assert bundle.read('LICENSE').decode() == license_text
