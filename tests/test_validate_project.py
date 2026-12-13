"""Black-box project checks and index integration tests; synthetic fixtures only."""
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.validate_project import REQUIRED, validate, read_index


def fixture():
    files = {name: b'# Document\n' for name in REQUIRED}
    files['docs/REQUIREMENTS.md'] = b'# Requirements\n\n| ID | Requirement |\n|---|---|\n| R01 | Example |\n| R02 | Example |\n'
    files['docs/PROJECT-PLAN.md'] = b'# Plan\n\n| ID | Milestone | Exit criterion |\n|---|---|---|\n| M00 | Start | Done |\n| M01a | CI | Done |\n| M01 | Review | Done |\n'
    files['docs/TRACEABILITY.md'] = b'| Requirement | Coverage |\n|---|---|\n| R01 | Pending |\n| R02 | Pending |\n'
    for number, roman in [(1, 'I'), (2, 'II')]:
        files[f'part-{number}/OUTLINE.md'] = (
            f'# Outline\n\n| Section | Minutes |\n|---|---:|\n'
            f'| {roman}.1 First | 20 |\n| {roman}.2 Second | 20 |\n'
            f'| Presentation total | 40 |\n| Q&A | 20 |\n\n'
            f'## {roman}.1 — First\n\n## {roman}.2 — Second\n').encode()
    return files


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.files = fixture()

    def change(self, path, old, new):
        self.files[path] = self.files[path].replace(old.encode(), new.encode())

    def fails(self, code):
        self.assertIn(code, {issue.code for issue in validate(self.files)})

    def test_BB_valid_project(self):
        self.assertEqual(validate(self.files), [])

    def test_BB_missing_document(self):
        del self.files['README.md']
        self.fails('CI01')

    def test_BB_unclosed_fence(self):
        self.files['README.md'] += b'\n```text\nexample\n'
        self.fails('CI02')

    def test_BB_trailing_whitespace(self):
        self.files['README.md'] += b'bad  \n'
        self.fails('CI03')

    def test_BB_missing_final_newline(self):
        self.files['README.md'] = b'# Document'
        self.fails('CI03')

    def test_BB_broken_relative_link(self):
        self.files['README.md'] += b'\n[missing](docs/missing.md)\n'
        self.fails('CI04')

    def test_BB_valid_links_and_code(self):
        self.files['README.md'] += b'\n[local](docs/REQUIREMENTS.md#requirements)\n[web](https://example.invalid)\n`[code](missing)`\n```\n[example](missing)\n```\n'
        self.assertEqual(validate(self.files), [])

    def test_BB_39_minutes(self):
        self.change('part-1/OUTLINE.md', 'First | 20', 'First | 19')
        self.fails('CI05')

    def test_BB_41_minutes(self):
        self.change('part-2/OUTLINE.md', 'First | 20', 'First | 21')
        self.fails('CI05')

    def test_BB_declared_total(self):
        self.change('part-1/OUTLINE.md', 'total | 40', 'total | 39')
        self.fails('CI05')

    def test_BB_qa_duration(self):
        self.change('part-2/OUTLINE.md', 'Q&A | 20', 'Q&A | 19')
        self.fails('CI05')

    def test_BB_missing_section(self):
        self.change('part-1/OUTLINE.md', '## I.2 — Second', '## I.3 — Second')
        self.fails('CI05')

    def test_BB_duplicate_section(self):
        self.change('part-2/OUTLINE.md', 'II.2 Second', 'II.1 Second')
        self.fails('CI05')

    def test_BB_duplicate_requirement(self):
        self.change('docs/REQUIREMENTS.md', 'R02', 'R01')
        self.fails('CI06')

    def test_BB_malformed_requirement(self):
        self.change('docs/REQUIREMENTS.md', 'R02', 'R2')
        self.fails('CI06')

    def test_BB_duplicate_milestone(self):
        self.change('docs/PROJECT-PLAN.md', 'M01a', 'M00')
        self.fails('CI07')

    def test_BB_malformed_milestone(self):
        self.change('docs/PROJECT-PLAN.md', 'M01a', 'M1a')
        self.fails('CI07')

    def test_BB_absent_traceability_file(self):
        del self.files['docs/TRACEABILITY.md']
        self.fails('CI01')

    def test_BB_missing_traceability(self):
        self.files['docs/TRACEABILITY.md'] = b'| Requirement | Coverage |\n|---|---|\n| R01 | Pending |\n'
        self.fails('CI08')

    def test_BB_complete_traceability(self):
        self.files['docs/TRACEABILITY.md'] = b'| Requirement | Coverage |\n|---|---|\n| R01 | Pending |\n| R02 | Pending |\n'
        self.assertEqual(validate(self.files), [])

    def test_BB_secret_like_token(self):
        # Synthetic pattern, not an actual key; constructed to avoid self-match.
        self.files['README.md'] += ('xpr' + 'v' + 'A' * 107 + '\n').encode()
        self.fails('CI09')

    def test_BB_prohibited_file(self):
        self.files['wallets/example.wallet'] = b''
        self.fails('CI09')
        self.files['.venv/bin/python'] = b''
        self.fails('CI10')

    def test_BB_index_reads_staged_not_worktree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(['git', 'init', '-q', str(root)], check=True)
            path = root / 'README.md'
            path.write_bytes(b'staged\n')
            subprocess.run(['git', '-C', str(root), 'add', 'README.md'], check=True)
            path.write_bytes(b'unstaged\n')
            (root / 'untracked.md').write_bytes(b'untracked\n')
            self.assertEqual(read_index(root), {'README.md': b'staged\n'})


if __name__ == '__main__':
    unittest.main()
