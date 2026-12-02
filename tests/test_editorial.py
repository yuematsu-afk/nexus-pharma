import importlib.util
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('editorial', ROOT / 'scripts/build_editorial.py')
editorial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(editorial)


class EditorialTests(unittest.TestCase):
    def test_monthly_schedule(self):
        self.assertEqual(len(editorial.load_articles()), 12)

    def test_listing_lastmod_never_moves_backwards(self):
        ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        source = ET.parse(ROOT / 'sitemap.xml')
        original = next(entry.findtext('s:lastmod', namespaces=ns) for entry in source.getroot()
                        if entry.findtext('s:loc', namespaces=ns) == editorial.BASE + 'columns.html')
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / '_test-site'
            editorial.build(output, '2026-12-01')
            result = ET.parse(output / 'sitemap.xml')
            actual = next(entry.findtext('s:lastmod', namespaces=ns) for entry in result.getroot()
                          if entry.findtext('s:loc', namespaces=ns) == editorial.BASE + 'columns.html')
            self.assertEqual(actual, max(original, '2026-12-01'))

    def test_release_boundaries_and_idempotence(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / '_test-site'
            plan = editorial.load_articles()
            for date, expected in [('2026-11-30', 0), ('2026-12-01', 1), ('2026-12-14', 1), ('2026-12-15', 2), ('2027-05-15', 12)]:
                released = editorial.build(output, date)
                self.assertEqual(len(released), expected)
                urls = (output / 'sitemap.xml').read_text(encoding='utf-8')
                ET.fromstring(urls)
                listing = (output / 'columns.html').read_text(encoding='utf-8')
                for article in plan:
                    filename = article['slug'] + '.html'
                    self.assertEqual((output / filename).exists(), article['date'] <= date)
                    self.assertEqual(filename in urls, article['date'] <= date)
                    self.assertEqual(filename in listing, article['date'] <= date)
            editorial.build(output, '2026-12-01')
            first = (output / 'columns.html').read_text(encoding='utf-8')
            editorial.build(output, '2026-12-01')
            self.assertEqual(first, (output / 'columns.html').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
