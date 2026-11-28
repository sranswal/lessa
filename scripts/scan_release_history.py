"""Report only commit IDs and paths matching known credential formats."""

import argparse
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = (
    r'-----BEGIN ([A-Z0-9]+ )*PRIVATE KEY-----',
    r'AIza[0-9A-Za-z_-]{35}',
    r'sb_secret_[A-Za-z0-9_-]{20,}',
    r'gh[pousr]_[A-Za-z0-9]{30,}',
    r'github_pat_[A-Za-z0-9_]{50,}',
    r'AKIA[0-9A-Z]{16}',
    r'eyJ[A-Za-z0-9_-]{12,}\.eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{20,}',
    r'postgres(ql)?://[^ /:@]+:[^ /@]{12,}@[^ /]*(supabase\.co|supabase\.com)',
)


def run(*args, **kwargs):
    return subprocess.run(['git', '-C', str(ROOT), *args], text=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history', action='store_true')
    history = parser.parse_args().history
    revisions = run('rev-list', '--all', 'HEAD', capture_output=True, check=True).stdout.splitlines() if history else []
    patterns = [part for pattern in PATTERNS for part in ('-e', pattern)]
    found = False
    for revision in [*revisions, None]:
        scan = run('grep', '-IlE', *patterns, *([revision] if revision else ['--cached']),
                   '--', '.', capture_output=True)
        if scan.returncode not in (0, 1):
            raise SystemExit('Git credential scan failed.')
        if scan.returncode == 0:
            found = True
            print(scan.stdout.rstrip())
    print(f'Checked the index and {len(revisions)} reachable commits for known credential formats.')
    return int(found)


if __name__ == '__main__':
    raise SystemExit(main())
