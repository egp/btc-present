"""Offline checks of the staged Git snapshot (Python 3.10+, standard library)."""
from collections import Counter
from dataclasses import dataclass
import hashlib
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

REQUIRED = frozenset({
    'README.md', '.gitignore', 'docs/PROJECT-PLAN.md', 'docs/REQUIREMENTS.md',
    'docs/CURRENT-STATUS.md', 'docs/DECISIONS.md', 'docs/TRACEABILITY.md',
    'part-1/OUTLINE.md',
    'part-2/OUTLINE.md', 'docs/CI-SPECIFICATION.md',
    '.github/workflows/ci.yml', 'scripts/validate_project.py',
    'tests/test_validate_project.py',
})
TEXT_SUFFIXES = {'.md', '.py', '.yml', '.yaml', '.txt', '.csv', '.json', '.html', '.svg', '.toml', '.sh'}
# Preserve the exact upstream DS09 JSON bytes, including its missing final LF.
# This exception is specific to the audited source path and SHA-256, not to JSON generally.
SOURCE_NO_FINAL_LF = {
    'data/raw/ds09-godric.json': 'ca0bec65403fc7e8d4add3459793ffbf1bcfdf4ab4eb005b1fd831c71a61bf15',
}
CHECKS = {
    'CI01': 'Required files', 'CI02': 'Markdown fences', 'CI03': 'Text whitespace',
    'CI04': 'Relative inline links', 'CI05': 'Outline timing and sections',
    'CI06': 'Requirement identifiers', 'CI07': 'Milestone identifiers',
    'CI08': 'Traceability identifiers', 'CI09': 'Limited confidentiality screening',
    'CI10': 'Repository hygiene',
}
SECRET_PATTERNS = (
    re.compile(r'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----'),
    re.compile(r'(?<![A-Za-z0-9])(?:[xtyzuv]prv|[XYZUV]prv|[xtyzuv]pub|[XYZUV]pub)[1-9A-HJ-NP-Za-km-z]{100,120}(?![A-Za-z0-9])'),
    re.compile(r'(?<![A-Za-z0-9])(?:5[1-9A-HJ-NP-Za-km-z]{50}|[KLc][1-9A-HJ-NP-Za-km-z]{51}|9[1-9A-HJ-NP-Za-km-z]{50})(?![A-Za-z0-9])'),
)


@dataclass(frozen=True)
class Issue:
    code: str
    path: str
    message: str


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def read_index(root):
    """Read exact staged blobs; reject merge conflicts and nonregular files."""
    files = {}
    for entry in git(root, 'ls-files', '--stage', '-z').split(b'\0'):
        if not entry:
            continue
        metadata, raw_path = entry.split(b'\t', 1)
        mode, oid, stage = metadata.decode('ascii').split()
        if stage != '0' or mode not in {'100644', '100755'}:
            raise ValueError('Index contains unresolved merges or nonregular files')
        path = raw_path.decode('utf-8')
        # Avoid reading potentially large binary assets into memory.
        files[path] = (git(root, 'cat-file', 'blob', oid)
                       if is_text(path) else b'')
    return files


def is_text(path):
    return PurePosixPath(path).suffix.lower() in TEXT_SUFFIXES or path == '.gitignore'


def prose_lines(text):
    """Return non-fenced lines and whether a fence was left unclosed."""
    lines, fence = [], None
    for line in text.splitlines():
        match = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if fence:
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence) and not match[2].strip():
                fence = None
        elif match:
            fence = match[1]
        else:
            lines.append(line)
    return lines, fence is not None


def table_rows(lines, header):
    """Find exactly one named, contiguous pipe table, including its header."""
    def cells(line):
        return [cell.strip() for cell in line.strip().strip('|').split('|')]

    starts = [i for i, line in enumerate(lines) if line.strip().startswith('|') and cells(line) == header]
    if len(starts) != 1:
        raise ValueError('Expected exactly one designated table')
    start = starts[0]
    if start + 1 >= len(lines):
        raise ValueError('Missing table separator')
    separator = cells(lines[start + 1])
    if len(separator) != len(header) or not all(re.fullmatch(r':?-{3,}:?', cell) for cell in separator):
        raise ValueError('Malformed table separator')
    rows = []
    for line in lines[start + 2:]:
        if not line.strip().startswith('|'):
            break
        row = cells(line)
        if len(row) != len(header) or not all(row):
            raise ValueError('Malformed table row')
        rows.append(row)
    if not rows:
        raise ValueError('Empty designated table')
    return rows


def identifiers(lines, header, pattern):
    ids = [row[0] for row in table_rows(lines, header)]
    if any(not re.fullmatch(pattern, value) for value in ids) or len(ids) != len(set(ids)):
        raise ValueError('Malformed or duplicate identifiers')
    return set(ids)


def check_outline(lines, roman):
    rows = table_rows(lines, ['Section', 'Minutes'])
    if [row[0] for row in rows[-2:]] != ['Presentation total', 'Q&A']:
        raise ValueError('Expected final total and Q&A rows')
    ids, minutes = [], []
    for label, duration in rows[:-2]:
        match = re.fullmatch(rf'({roman}\.[1-9][0-9]*)\s+.+', label)
        if not match or not re.fullmatch(r'[1-9][0-9]*', duration):
            raise ValueError('Invalid timed section or duration')
        ids.append(match[1])
        minutes.append(int(duration))
    expected = [f'{roman}.{i}' for i in range(1, len(ids) + 1)]
    headings = [m[1] for line in lines if (m := re.match(rf'^##\s+({roman}\.[0-9]+)\b', line))]
    if not ids or ids != expected or headings != ids:
        raise ValueError('Timing sections must be sequential and match outline headings')
    if sum(minutes) != 40 or rows[-2][1] != '40' or rows[-1][1] != '20':
        raise ValueError('Expected exactly 40 presentation minutes and 20 Q&A minutes')


def validate(files):
    issues, markdown = [], {}

    def fail(code, path, message):
        issues.append(Issue(code, path, message))

    for path in sorted(REQUIRED - files.keys()):
        fail('CI01', path, 'Required file missing')
    for path, raw in sorted(files.items()):
        p = PurePosixPath(path)
        if any(part in {'.venv', 'venv', '__pycache__', '.pytest_cache', '.ruff_cache', '.mypy_cache', 'node_modules', '.DS_Store'} for part in p.parts) or p.suffix in {'.pyc', '.pyo'} or p.parts[:2] == ('data', 'holdings-local'):
            fail('CI10', path, 'Prohibited generated/local artifact')
        if (p.name == '.env' or (p.name.startswith('.env.') and p.name != '.env.example')
                or p.suffix.lower() in {'.wallet', '.key', '.pem', '.p12', '.pfx', '.kdbx'}
                or p.name.lower() in {'wallet.dat', 'id_rsa', 'id_ed25519', 'id_ecdsa'}):
            fail('CI09', path, 'Prohibited credential or wallet filename')
        if not is_text(path):
            continue
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            fail('CI03', path, 'Expected UTF-8 text')
            continue
        no_lf_exception = SOURCE_NO_FINAL_LF.get(path) == hashlib.sha256(raw).hexdigest()
        if '\r' in text or (text and not text.endswith('\n') and not no_lf_exception) or any(line.endswith((' ', '\t')) for line in text.splitlines()):
            fail('CI03', path, 'Expected LF, final newline and no trailing spaces/tabs')
        if any(pattern.search(text) for pattern in SECRET_PATTERNS):
            fail('CI09', path, 'Potential credential pattern; inspect locally (value withheld)')
        if p.suffix.lower() != '.md':
            continue
        lines, unclosed = prose_lines(text)
        markdown[path] = lines
        if unclosed:
            fail('CI02', path, 'Unclosed fenced code block')
        for line in lines:
            line = re.sub(r'`+[^`]*`+', '', line)
            for match in re.finditer(r'!?\[[^\]]*\]\(([^\s()]+)(?:\s+"[^"]*")?\)', line):
                try:
                    url = urlsplit(match[1].strip('<>'))
                except ValueError:
                    fail('CI04', path, 'Malformed inline link')
                    continue
                if url.scheme or url.netloc or not url.path:
                    continue
                target = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(url.path)))
                if target not in files and not any(name.startswith(target + '/') for name in files):
                    fail('CI04', path, 'Relative link target is not tracked')
    for part, roman in [(1, 'I'), (2, 'II')]:
        path = f'part-{part}/OUTLINE.md'
        if path in markdown:
            try:
                check_outline(markdown[path], roman)
            except ValueError as exc:
                fail('CI05', path, str(exc))
    reqs = None
    for code, path, header, pattern in [
        ('CI06', 'docs/REQUIREMENTS.md', ['ID', 'Requirement'], r'R[0-9]{2,}'),
        ('CI07', 'docs/PROJECT-PLAN.md', ['ID', 'Milestone', 'Exit criterion'], r'M[0-9]{2,}[a-z]?'),
    ]:
        if path in markdown:
            try:
                ids = identifiers(markdown[path], header, pattern)
                if code == 'CI06':
                    reqs = ids
            except ValueError as exc:
                fail(code, path, str(exc))
    path = 'docs/TRACEABILITY.md'
    if path in markdown and reqs is not None:
        try:
            ids = identifiers(markdown[path], ['Requirement', 'Coverage'], r'R[0-9]{2,}')
            if ids != reqs:
                raise ValueError('Traceability identifiers must match requirements exactly')
        except ValueError as exc:
            fail('CI08', path, str(exc))
    return issues


def main():
    try:
        root = Path(git(Path.cwd(), 'rev-parse', '--show-toplevel').decode().strip())
        files = read_index(root)
        issues = validate(files)
    except (OSError, ValueError, subprocess.CalledProcessError):
        print('FAIL: cannot read a regular, resolved Git index', file=sys.stderr)
        return 1
    counts = Counter(issue.code for issue in issues)
    for code, label in CHECKS.items():
        status = 'FAIL' if counts[code] else ('SKIP' if code == 'CI08' and 'docs/TRACEABILITY.md' not in files else 'PASS')
        print(f'{status:4} {code} {label}')
    for issue in issues:
        # Never print matched text or raw link destinations.
        print(f'{issue.code}: {issue.path!r}: {issue.message}', file=sys.stderr)
    print(f'{len(issues)} issue(s)')
    return int(bool(issues))


if __name__ == '__main__':
    sys.exit(main())
