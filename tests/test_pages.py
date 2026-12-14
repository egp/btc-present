"""Offline checks for the audience-facing Pages landing page."""
import hashlib
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'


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

    def test_BB_PAGES_001_only_initial_public_file(self):
        # Extend this explicit allowlist when approved materials are released.
        self.assertEqual({p.relative_to(SITE).as_posix() for p in SITE.rglob('*')
                          if p.is_file()}, {'index.html'})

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

    def test_BB_PAGES_004_six_resources_pending(self):
        page = self.page()
        expected = [f'{part}-{resource}' for part in ('part-1', 'part-2')
                    for resource in ('slides', 'handout', 'faq')]
        actual = [attrs.get('id') for tag, attrs in page.tags if tag == 'li']
        self.assertEqual(actual, expected)
        self.assertEqual(sum(text.strip() == 'Forthcoming' for text in page.text), 6)
        self.assertFalse(any(tag == 'a' for tag, _ in page.tags))

    def test_WB_PAGES_001_no_external_assets_or_active_content(self):
        for tag, attrs in self.page().tags:
            self.assertNotIn(tag, {'script', 'iframe', 'object', 'embed', 'form', 'link', 'base'})
            for key, value in attrs.items():
                self.assertFalse(key.startswith('on'))
                if key in {'src', 'href', 'srcset', 'action'}:
                    self.fail(f'Unexpected resource or navigation target: {value}')


if __name__ == '__main__':
    unittest.main()
