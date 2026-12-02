"""Run existing pure Flutter tests without the unrelated native audio build hook."""
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('lesson_recap', 'presentation_timeline', 'whiteboard', 'board_drawing',
           'lessa_theme', 'teaching_state', 'teacher_avatar', 'teacher_avatar_state',
           'playback_envelope')


def main():
    flutter = shutil.which('flutter')
    if not flutter:
        raise SystemExit('Install Flutter 3.47.5 and add it to PATH.')
    with TemporaryDirectory(prefix='lessa-component-tests-') as name:
        root = Path(name)
        (root / 'lib').mkdir()
        (root / 'test').mkdir()
        (root / 'pubspec.yaml').write_text(
            'name: lessa\nenvironment:\n  sdk: ">=3.12.0 <4.0.0"\n'
            'dependencies:\n  flutter:\n    sdk: flutter\n'
            'dev_dependencies:\n  flutter_test:\n    sdk: flutter\n'
            'flutter:\n  uses-material-design: true\n', encoding='utf-8')
        for source in SOURCES:
            shutil.copy2(ROOT / 'flutter_client/lib' / f'{source}.dart', root / 'lib')
        for test in (ROOT / 'flutter_client/test').glob('*_test.dart'):
            shutil.copy2(test, root / 'test')
        subprocess.run([flutter, 'pub', 'get'], cwd=root, check=True)
        subprocess.run([flutter, 'test', '--no-pub'], cwd=root, check=True)


if __name__ == '__main__':
    main()
