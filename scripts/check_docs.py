"""Check local Markdown/HTML link targets without network access."""
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def main():
    documents = sorted([*ROOT.glob('*.md'), *ROOT.joinpath('docs').rglob('*.md')])
    failures = []
    checked = 0
    for document in documents:
        content = document.read_text(encoding='utf-8')
        content = re.sub(r'(?ms)^(`{3,}|~{3,}).*?^\1[^\n]*$', '', content)
        targets = re.findall(r'!?\[[^\]]*\]\(([^\s)]+)(?:\s+"[^"]*")?\)', content)
        targets += re.findall(r'(?:href|src)=["\']([^"\']+)["\']', content)
        for target in targets:
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            checked += 1
            path = (document.parent / unquote(parsed.path)).resolve()
            if not path.exists():
                failures.append(f'{document.relative_to(ROOT)}: missing {target}')
            elif parsed.fragment and path.suffix == '.md':
                headings = re.findall(r'^#{1,6}\s+(.+)$', path.read_text(encoding='utf-8'), re.M)
                anchors = {re.sub(r'[^\w\- ]', '', h.lower()).replace(' ', '-') for h in headings}
                if unquote(parsed.fragment) not in anchors:
                    failures.append(f'{document.relative_to(ROOT)}: missing heading {target}')
    for failure in failures:
        print(failure)
    print(f'Checked {checked} local link targets across {len(documents)} documents; {len(failures)} missing.')
    return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
