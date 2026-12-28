"""Small local checks for the studio index. No scene, network or media required."""
import csv
import tempfile
from pathlib import Path
import unittest

if __package__:
    from . import audit
else:
    import audit


class Integrity(unittest.TestCase):
    first = ['stage/panel, blue', 'https://example.org/panel', 'sample', 'source', '', 'a'*64]
    second = ['stage/lens', 'https://example.org/lens', 'sample', 'source', '', '']

    def rows(self, *rows):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'sources.csv'
            with path.open('w', newline='') as f:
                out = csv.writer(f)
                out.writerows([audit.COLUMNS, *rows])
            return audit.catalog(path)

    def test_id_survives_row_order(self):
        a, b = self.rows(self.first, self.second)
        c, d = self.rows(self.second, self.first)
        self.assertEqual((a['id'], b['id']), (d['id'], c['id']))
        self.assertIsNone(c['sha256'])
        self.assertNotEqual(a['line'], d['line'])

    def test_reject_shifted_and_repeated_records(self):
        for rows in [[['stage/panel',' blue',*self.first[1:]]], [self.second, self.second]]:
            with self.assertRaises(ValueError):
                self.rows(*rows)

    def test_reject_missing_license_and_bad_hash(self):
        for index, value in [(2,''), (5,'k'*64)]:
            row = self.first[:]
            row[index] = value
            with self.assertRaises(ValueError):
                self.rows(row)

    def test_detect_changed_timing_and_type(self):
        style, scenes = audit.doc('style.json'), audit.doc('scenes.json')
        scenes['scenes'][1]['start'] -= 1
        with self.assertRaisesRegex(ValueError, 'boundaries'):
            audit.clock(style, scenes)
        tokens = audit.doc('type.json')
        tokens['foreground_presets']['current_ending']['rows']['verse']['baseline_y_px'] -= 1
        with self.assertRaisesRegex(ValueError, 'Type mismatch'):
            audit.type_check(tokens)

    def test_west_iris_and_overlap(self):
        style, scenes = audit.doc('style.json'), audit.doc('scenes.json')
        style['shot']['optics']['constant_px'] = 3.21
        with self.assertRaisesRegex(ValueError,'aperture'):
            audit.production(style)
        style = audit.doc('style.json')
        style['fixed']['glass_overlap'][1] -= 1
        with self.assertRaisesRegex(ValueError,'Glass interval'):
            audit.clock(style, scenes)

    def test_real_index(self):
        d = audit.check()
        self.assertEqual(d['frames'], 3888)
        self.assertEqual(sum(d['samples'].values()), 353)


if __name__ == '__main__':
    unittest.main()
