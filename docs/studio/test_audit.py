"""Small local checks for the studio index. No scene, network or media required."""
import ast
import csv
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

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

    def test_journey_type_tokens(self):
        profile = audit.doc('journey/profile.json')
        for section, field, value, message in [
                ('clock', 'frame_interval_half_open', [3220, 3312], 'interval'),
                ('clock', 'frame_count', 144, 'interval'),
                ('placement', 'baseline_y_px', 541, 'placement'),
                ('placement', 'raster_center_x_px', 960, 'raster centre'),
                ('placement', 'size_px', 81, 'placement'),
                ('placement', 'tracking', 0, 'placement'),
                ('placement', 'tracking_output_px', .395, 'raster'),
                ('reuse', 'style', 'Regular', 'Inter Display'),
                ('reuse', 'face_token', 'medium', 'Inter Display')]:
            with self.subTest(field=field):
                tokens = audit.doc('type.json')
                tokens['edition_specific_additions']['journey_heartlight'][section][field] = value
                with self.assertRaisesRegex(ValueError, message):
                    audit.journey_type(tokens, profile)

    def test_journey_west_relationship(self):
        for section, field, value, message in [
                ('edit', 'expected_retained_frames', 2248, 'packet counts'),
                ('preserved_west_and_edit', 'source_match_checks', [], 'baseline'),
                ('preserved_west_and_edit', 'comparison_baseline', 'Morning', 'baseline')]:
            with self.subTest(field=field):
                style, tokens, profile, decisions = self.journey_inputs()
                decisions[section][field] = value
                with self.assertRaisesRegex(ValueError, message):
                    audit.journey_edit(style, tokens, profile, decisions)
        style, tokens, profile, decisions = self.journey_inputs()
        # Preserve both duration and total count while moving the start and stop.
        decisions['edit']['spans'][0] = [299, 347]
        with self.assertRaisesRegex(ValueError, 'replacement groups'):
            audit.journey_edit(style, tokens, profile, decisions)
        style, tokens, profile, decisions = self.journey_inputs()
        handoff = tokens['edition_specific_additions']['journey_heartlight']['west_handoff']
        handoff['west_picture_ranges_half_open'][0][1] += 1
        with self.assertRaisesRegex(ValueError, 'handles'):
            audit.journey_edit(style, tokens, profile, decisions)

    def journey_inputs(self):
        return tuple(map(audit.doc, ('style.json','type.json','journey/profile.json','journey/decisions.json')))

    def test_journey_source_drift(self):
        # Only change the in-memory parse, never the film or its media.
        read_source = audit.tree
        for file, old, new, message in [
                ('heartlight', '3221, 3313', '3222, 3314', 'interval'),
                ('heartlight', '17.0, 19.0', '17.0, 20.0', 'gate'),
                ('heartlight', 'u * 4.25', 'u * 5.25', 'reveal'),
                ('heartlight', "COPY, 'light'", "COPY, 'medium'", 'Inter Display'),
                ('heartlight', 'west(i)', 'west(i+1)', 'West picture'),
                ('release', '(*PICTURES, ARRIVAL)', '(*PICTURES, WORDS)', 'replacement groups'),
                ('release', 'old(i).copy()', 'old(i+1).copy()', 'early or city source'),
                ('release', 'picture.Reader(master)', 'picture.Reader(dest)', 'West reader'),
                ('arrivals/finish', "moving='company'", "moving='members'", 'closing lens'),
                ('release', 'yield (i, old(i))', 'yield (i, old(i-1))', 'heart reader')]:
            with self.subTest(file=file, source=old):
                path = audit.JOURNEY/(file+'.py')
                original = ast.unparse(read_source(path))
                self.assertEqual(original.count(old), 1)
                changed = ast.parse(original.replace(old,new))
                style, tokens, profile, decisions = self.journey_inputs()
                with patch.object(audit, 'tree', lambda p: changed if p == path else read_source(p)):
                    with self.assertRaisesRegex(ValueError, message):
                        audit.journey_type(tokens, profile)
                        audit.journey_edit(style, tokens, profile, decisions)

    def test_real_index(self):
        d = audit.check()
        self.assertEqual(d['frames'], 3888)
        self.assertEqual(sum(d['samples'].values()), 353)
        self.assertEqual(d['journey'], dict(baseline='one-petal.realistic-3d.west.1',
                                            groups=13, replaced=1692, retained=2196,
                                            heart_exposures=92, heart_group=144))


if __name__ == '__main__':
    unittest.main()
