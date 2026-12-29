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

    @staticmethod
    def light_spec():
        return audit.doc('type.json')['edition_specific_additions']['light_lettering']

    def test_light_clock_roles_and_techniques(self):
        for path, value, error in [
                (('fonts','main','weight'), 700, 'outline'),
                (('active_face',), 'italic', 'main mesh'),
                (('geometry','radius'), .06, 'bevel'),
                (('clean_only',0,'frames'), [6,85], 'clean windows'),
                (('clock','city_gap'), [1668,1670], 'city gap'),
                (('clock','unique_frames'), 632, 'print ranges'),
                (('cues',0,'samples',0), 268, 'editorial match OP24'),
                (('cues',1,'anchor','size'), [968,141], 'forest plane'),
                (('cues',2,'reflection'), ['lake',.31], 'reflection strengths'),
                (('cues',3,'pause'), 3, 'pauses'),
                (('cues',4,'studies'), ['T17.1','T19.2'], 'recipe links OP31'),
                (('cues',5,'gap'), .03, 'O placement'),
                (('textures','trees','frame'), 660, 'crop changed')]:
            with self.subTest(path=path):
                spec = data = self.light_spec()
                for k in path[:-1]:
                    data = data[k]
                data[path[-1]] = value
                with self.assertRaisesRegex(ValueError, error):
                    audit.light_check(spec)

    def test_light_renderer_matches_records(self):
        # Change only a parsed copy. No renderer or private material is loaded.
        read_source = audit.tree
        for name, old, new, expected in [
                ('comps/choreography','269 <= i < 332','270 <= i < 332','renderer clock'),
                ('comps/choreography','width=918.0','width=968.0','forest plane'),
                ('comps/choreography','1244, 1273','1245, 1273','gate or spacing'),
                ('comps/choreography','1670 < i < 1749','1669 < i < 1749','city branch'),
                ('comps/textures','32:555','32:556','crop changed'),
                ('comps/expose','flora(i, pic)','ridge(i, pic)','layer assignment'),
                ('comps/expose','0.89 * p.cap','0.68 * p.cap','window sampling'),
                ('comps/expose','west.through(i)','west.through(i)**2','office glass'),
                ('petal/bud/bud','275, 332','275, 331','bud timing'),
                ('east/ridge','_great_wall(661)','_great_wall(662)','ridge calibration'),
                ('west/skyline','235.0 * scale','241.0 * scale','skyline controls OP30'),
                ('space/cosmo/prepare','frame(2910)','frame(2900)','spiral sources'),
                ('space/cosmo/horizon','phase / 0.099','phase / 0.9','spiral exposure')]:
            with self.subTest(file=name, source=old):
                path = audit.LETTERING/(name+'.py')
                code = ast.unparse(read_source(path))
                self.assertEqual(code.count(old), 1)
                changed = ast.parse(code.replace(old,new))
                with patch.object(audit, 'tree', lambda p: changed if p == path else read_source(p)):
                    with self.assertRaisesRegex(ValueError, expected):
                        audit.light_check(self.light_spec())

    def test_light_range_gap_and_heading_links(self):
        real_doc = audit.doc

        def joined_gap(path):
            data = real_doc(path)
            if Path(path).name == 'render.json':
                data['ranges'][5][1] += 1
            return data

        with patch.object(audit, 'doc', joined_gap):
            with self.assertRaisesRegex(ValueError, 'print ranges'):
                audit.light_check(self.light_spec())
        spec = self.light_spec()
        spec['recipes']['T17.2'] = 'Unlinked glass test'
        with self.assertRaisesRegex(ValueError, 'recipe name'):
            audit.light_check(spec)

    def test_clear_excludes_retired_titles_and_preserves_both_repairs(self):
        spec = self.light_spec()
        plan = audit.doc(audit.CLEAR)
        for changed in [
                audit.doc(audit.LETTERING/'editorial/render.json'),
                dict(plan, ranges=[[6,86]]),
                dict(plan, ranges=[[6,86],[482,564]]),
                dict(plan, ranges=[[6.0,86],[482,563]]),
                dict(plan, revision='light-01'),
                dict(plan, cues=['retired'])]:
            with self.subTest(plan=changed), patch.object(audit, 'doc', return_value=changed):
                with self.assertRaisesRegex(ValueError, 'Clear must use'):
                    audit.clear_check(spec)

    def test_real_index(self):
        d = audit.check()
        self.assertEqual(d['frames'], 3888)
        self.assertEqual(d['clear'], dict(revision='light-02', ranges=2, clean_frames=161, cues=0))
        self.assertEqual(d['records']['film/heart/clear.json'], audit.sha(audit.CLEAR.read_bytes()))
        self.assertEqual(d['light'], dict(revision='light-02', cues=6, pauses=5, ranges=8,
                                          clean_frames=161, cue_frames=472, unique_frames=633,
                                          study_links=6))
        self.assertEqual(sum(d['samples'].values()), 353)
        self.assertEqual(d['journey'], dict(baseline='one-petal.realistic-3d.west.1',
                                            groups=13, replaced=1692, retained=2196,
                                            heart_exposures=92, heart_group=144))


if __name__ == '__main__':
    unittest.main()
