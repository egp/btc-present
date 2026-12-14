"""Offline checks for the audience-facing Pages landing page."""
import hashlib
import io
from contextlib import redirect_stdout
import unittest
import sys
from unittest.mock import patch
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'
sys.path.insert(0, str(ROOT / 'scripts'))
import verify_site

RESOURCES = tuple(f'{part}-{resource}.pdf' for part in ('part-1', 'part-2')
                  for resource in ('slides', 'handout', 'faq'))


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.text = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)


class PagesTests(unittest.TestCase):
    def page(self):
        return Page((SITE / 'index.html').read_text(encoding='utf-8'))

    def test_BB_PAGES_006_approved_qr_asset(self):
        # Digest of the presenter-supplied PNG, independently decoded before freeze.
        raw = (ROOT / 'assets/QRcode.png').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         'd54e662b1d33f83b4c70648d41388df2b2658e933dc1ed69864863437403b79b')

    def test_BB_PAGES_001_only_approved_public_files(self):
        # Extend only for reviewed audience materials.
        self.assertFalse(any(p.is_symlink() for p in SITE.rglob('*')))
        self.assertEqual({p.relative_to(SITE).as_posix() for p in SITE.rglob('*')
                          if p.is_file()}, {'index.html', *RESOURCES})

    def test_BB_PAGES_002_mobile_and_language(self):
        page = self.page()
        self.assertIn(('html', {'lang': 'en'}), page.tags)
        self.assertIn(('meta', {'name': 'viewport',
                                'content': 'width=device-width, initial-scale=1'}), page.tags)
        self.assertEqual(sum(tag == 'h1' for tag, _ in page.tags), 1)
        self.assertEqual(sum(tag == 'h2' for tag, _ in page.tags), 2)

    def test_BB_PAGES_003_titles_match_readme(self):
        page = self.page()
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        headings = [line.removeprefix('## ') for line in readme.splitlines()
                    if line.startswith('## ')]
        self.assertEqual(len(headings), 2)
        for heading in headings:
            self.assertIn(heading, page.text)

    def test_BB_PAGES_004_six_resource_links(self):
        page = self.page()
        expected = [f'{part}-{resource}' for part in ('part-1', 'part-2')
                    for resource in ('slides', 'handout', 'faq')]
        actual = [attrs.get('id') for tag, attrs in page.tags if tag == 'li']
        self.assertEqual(actual, expected)
        self.assertEqual([attrs.get('href') for tag, attrs in page.tags if tag == 'a'],
                         list(RESOURCES))
        self.assertEqual(sum(text.strip() == 'Placeholder — final version forthcoming'
                             for text in page.text), 6)

    def test_WB_PAGES_001_no_external_assets_or_active_content(self):
        for tag, attrs in self.page().tags:
            self.assertNotIn(tag, {'script', 'iframe', 'object', 'embed', 'form', 'link', 'base'})
            for key, value in attrs.items():
                self.assertFalse(key.startswith('on'))
                if tag == 'a' and key == 'href':
                    self.assertIn(value, RESOURCES)
                    continue
                if key in {'src', 'href', 'srcset', 'action'}:
                    self.fail(f'Unexpected resource or navigation target: {value}')


    def test_BB_PAGES_007_pdf_files(self):
        for name in RESOURCES:
            with self.subTest(name=name):
                raw = (SITE / name).read_bytes()
                self.assertTrue(raw.startswith(b'%PDF-'))
                self.assertTrue(raw.rstrip().endswith(b'%%EOF'))

    def test_BB_PAGES_008_manifest_matches_all_files(self):
        manifest = verify_site.manifest(SITE)
        self.assertEqual(set(manifest), {'index.html', *RESOURCES})
        for name, digest in manifest.items():
            self.assertEqual(digest, hashlib.sha256((SITE / name).read_bytes()).hexdigest())

    def test_BB_PAGES_009_http_verification(self):
        raw = b'%PDF-example'
        digest = hashlib.sha256(raw).hexdigest()
        for status, mime, body in ((200, 'application/pdf', raw),
                                   (404, 'application/pdf', raw),
                                   (200, 'text/html', raw),
                                   (200, 'application/pdf', b'stale')):
            with self.subTest(status=status, mime=mime, body=body):
                with patch.object(verify_site, 'fetch', return_value=(status, mime, body)):
                    self.assertEqual(verify_site.matches('part-1-slides.pdf', digest),
                                     status == 200 and mime == 'application/pdf' and body == raw)

    def test_BB_PAGES_010_retry_and_failure(self):
        with patch.object(verify_site, 'matches', side_effect=[False, True]), \
                patch.object(verify_site.time, 'sleep'), redirect_stdout(io.StringIO()):
            verify_site.verify({'index.html': 'a' * 64}, attempts=2)
        with patch.object(verify_site, 'matches', return_value=False), \
                patch.object(verify_site.time, 'sleep'), self.assertRaises(RuntimeError):
            verify_site.verify({'index.html': 'a' * 64}, attempts=2)


if __name__ == '__main__':
    unittest.main()
