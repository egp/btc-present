"""Check published audience files against a build-time SHA-256 manifest."""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

BASE = 'https://egp.github.io/btc-present/'


def manifest(site: Path) -> dict[str, str]:
    """Hash only regular files, rejecting symlinks and unsafe URL paths."""
    result = {}
    for path in sorted(site.rglob('*')):
        name = path.relative_to(site).as_posix()
        if path.is_symlink() or not re.fullmatch(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*(?:\.[A-Za-z0-9]+)?', name):
            raise ValueError(f'Unsafe site path: {name}')
        if path.is_file():
            result[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        elif not path.is_dir():
            raise ValueError(f'Not a regular site file: {name}')
    if 'index.html' not in result:
        raise ValueError('Missing index.html')
    return result


def fetch(url: str) -> tuple[int, str, bytes]:
    request = Request(url, headers={'Cache-Control': 'no-cache', 'Accept-Encoding': 'identity'})
    with urlopen(request, timeout=10) as response:
        if response.geturl() != url:
            raise ValueError('Unexpected redirect')
        return response.status, response.headers.get_content_type(), response.read()


def matches(name: str, digest: str) -> bool:
    url = BASE if name == 'index.html' else BASE + name
    expected_type = 'text/html' if name == 'index.html' else 'application/pdf'
    try:
        status, mime, body = fetch(url)
        return (status == 200 and mime == expected_type
                and hashlib.sha256(body).hexdigest() == digest)
    except (URLError, OSError, ValueError):
        return False


def verify(expected: dict[str, str], attempts: int = 6) -> None:
    if not expected or 'index.html' not in expected or attempts < 1:
        raise ValueError('Invalid verification manifest or retry count')
    for name, digest in expected.items():
        if (not re.fullmatch(r'[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*(?:\.[A-Za-z0-9]+)?', name)
                or not re.fullmatch(r'[0-9a-f]{64}', digest)):
            raise ValueError('Invalid manifest entry')
    for name, digest in expected.items():
        for attempt in range(attempts):
            if matches(name, digest):
                print(f'PASS: HTTP 200, media type and SHA-256: {name}')
                break
            if attempt + 1 < attempts:
                time.sleep(5)
        else:
            raise RuntimeError(f'Public verification failed: {name}')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--manifest', type=Path)
    group.add_argument('--verify')
    args = parser.parse_args()
    if args.manifest:
        print(json.dumps(manifest(args.manifest), separators=(',', ':')))
    else:
        verify(json.loads(args.verify))


if __name__ == '__main__':
    main()
