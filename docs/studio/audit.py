"""Offline, read-only consistency checks and optional private register data."""
import argparse
import ast
import csv
import hashlib
import json
from pathlib import Path
import re
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FILM = ROOT / 'film'
SUN = FILM / 'heart/sunrise'
JOURNEY = FILM / 'heart/journey'
ASSETS = FILM / 'assets/SOURCES.csv'
PACKS = ROOT / 'tools/sources.csv'
COLUMNS = ['file', 'source page', 'license', 'credit line', 'download', 'sha256']
PACKAGE = ['section', 'file', 'download', 'sha256', 'use', 'unpack',
           'source page', 'license', 'credit line']
SHA = re.compile('[0-9a-f]{64}')


def require(value, msg):
    if not value:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_table(file, schema):
    with file.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f, strict=True)
        require(next(reader, []) == schema, f'Unexpected header in {file.name}')
        while True:
            line = reader.line_num + 1
            values = next(reader, None)
            if values is None:
                break
            where = f'{file.name} line {line}'
            require(len(values) == len(schema), f'{where} has {len(values)} fields')
            row = dict(zip(schema, (v.strip() for v in values), strict=True))
            for col in ['file', 'source page', 'license', 'credit line']:
                require(row[col], f'{where} missing {col}')
            require(SHA.fullmatch(row['sha256']) or
                    (not row['sha256'] and schema == COLUMNS), f'{where} has a bad digest')
            if schema == PACKAGE:
                require(row['section'] and row['download'], f'{where} lacks package details')
            yield line, row


def key(prefix, desc, page):
    normalized = unicodedata.normalize('NFC', desc.strip()+'\0'+page.strip())
    return prefix + '-' + sha(normalized.encode())[:12].upper()


def category(file):
    top = file.removeprefix('../').split('/')[0]
    use = 'Cataloged'
    if file.startswith('cosmos/data/sprites.f16'):
        use = 'Historic galaxy sprites'
    elif file.startswith('arrival/'):
        use = 'Morning source'
    elif file.startswith('fonts/Inter'):
        use = 'Current type'
    elif top == 'music':
        use = 'Private media reference'
    return top, use


def catalog(file=ASSETS, packages=False):
    seen, names, data = set(), set(), []
    for line, row in read_table(file, PACKAGE if packages else COLUMNS):
        desc = row['file']
        if packages:
            desc = row['section']+'/'+desc
        identity = key('PK' if packages else 'AS', desc, row['source page'])
        require(identity not in seen, f'Duplicate source or short ID at line {line}')
        require(desc.casefold() not in names, f'Duplicate descriptor at line {line}')
        seen.add(identity)
        names.add(desc.casefold())
        group, use = category(desc)
        if packages:
            use = 'Build input'
        entry = dict(id=identity, line=line, group=group, use=use,
                     license=row['license'], sha256=row['sha256'] or None)
        data.append(entry)
    require(data, 'Empty source catalog')
    return data


def doc(file):
    return json.loads((HERE/file).read_text(encoding='utf-8'))


def tree(file):
    return ast.parse(file.read_text(encoding='utf-8'))


def function(block, name):
    return next(n for n in ast.walk(block)
                if isinstance(n, ast.FunctionDef) and n.name == name)


def assigned(block, target):
    for n in ast.walk(block):
        if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == target:
            return n.value
    raise ValueError('Missing assignment for '+target)


def expression(node, expected):
    """Compare expressions without depending on formatting or comments."""
    return ast.dump(node) == ast.dump(ast.parse(expected, mode='eval').body)


def literal(block, target):
    return ast.literal_eval(assigned(block, target))


def clock(style, scenes):
    fixed = style['fixed']
    timeline = scenes['timeline']
    cuts = literal(tree(FILM/'heart/edit.py'), 'CUTS')
    fps, frames = fixed['fps'], fixed['frames']
    require([timeline['width'], timeline['height']] == fixed['picture_px'] == [1920, 1080],
            'Picture dimensions changed')
    require(timeline['frame_rate'] == fps == 24 and frames == [cuts[0], cuts[-1]],
            'Frame clock changed')
    require(timeline['duration_frames'] == cuts[-1] == fps*timeline['duration_seconds'],
            'Film length changed')
    require(fixed['audio_hz'] % fps == 0 and fixed['audio_hz']*timeline['duration_seconds']
            == 7776000, 'Audio clock changed')
    west = FILM/'heart/west'
    city = literal(tree(west/'release.py'), 'CUTS')
    require(fixed['affected_frames'] == [[city[0],city[-1]], list(cuts[-2:])],
            'West boundaries changed')
    require(city[0] == 1464 and city[1:] == cuts[9:13], 'City reels changed')
    require(fixed['chapters'] == [0,630,1278,1764,2137,2520,3402,3888], 'Chapter clock')
    updates = {t['id']:t for t in scenes['production_updates']}
    near = updates['west_manhattan_harbor']['heart_interval']
    far = updates['west_las_vegas']['heart_interval']
    require([far[0],near[1]] == fixed['glass_overlap'] and
            [near[0],far[1]] == fixed['affected_frames'][0], 'Glass interval')
    pane = tree(west/'city.py')
    for key, name in [('near_px','NEAR_FOCUS'), ('transmit','THROUGH')]:
        a, b, amount = literal(pane, name)
        require([a,b,amount] == fixed['glass_focus'][key] and far[0] <= a < b < near[1],
                'City window focus changed')
    require(updates['fixed_closing_iris']['iris_radius_output_pixels'] ==
            style['shot']['optics']['constant_px'], 'Recorded aperture changed')
    groups = scenes['scenes']
    require([(s['start'], s['end']) for s in groups] == list(zip(cuts, cuts[1:])),
            'Edit boundaries differ from encoder groups')
    for collection in (groups, scenes['visual_ranges']):
        require(len({s['id'] for s in collection}) == len(collection), 'Duplicate shot ID')
        for s in collection:
            require(0 <= s['start'] < s['end'] <= cuts[-1], 'Shot out of range')
            for link in s.get('handoffs', []):
                check_link(HERE, link)
    return cuts[-1]


def type_check(tokens):
    source = tree(FILM/'recut/look.py')
    linked = literal(source, 'FONTS')
    for key_, name in linked.items():
        face = tokens['faces'][key_]
        require(Path(face['file']).name == name, 'Font changed for '+key_)
        for field in ['file', 'license_file']:
            require((ROOT/face[field]).is_file(), 'Missing font file or license')
    presets = tokens['foreground_presets']['current_ending']['rows']
    active = [(function(tree(SUN/'lens.py'), 'lettering'), ['verse', 'verse_reference']),
              (function(tree(FILM/'heart/last.py'), 'type_over'),
               ['invitation', 'organization', 'card_detail']),
              (function(tree(FILM/'heart/edit.py'), 'cosmic'), ['cosmic_overlay'])]
    for fn, names in active:
        gates = {ast.unparse(n.targets[0]): [ast.literal_eval(a) for a in n.value.args[1:]]
                 for n in ast.walk(fn) if isinstance(n, ast.Assign)
                 and isinstance(n.value, ast.Call) and ast.unparse(n.value.func) == 'gate'}
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call)
                 and ast.unparse(n.func) == 'ink']
        for name in names:
            spec = presets[name] if name in presets else tokens['timeline_tracks'][name]
            call = next(n for n in calls if name == 'cosmic_overlay'
                        or repr(spec['copy_key']) in ast.unparse(n.args[1]))
            for arg, field in zip(call.args[2:6], ['x_px','baseline_y_px','face','size_px']):
                require(ast.literal_eval(arg) == spec[field], 'Type mismatch '+name+' '+field)
            gate = spec['alpha_gate']
            require(gates[ast.unparse(call.args[6])] ==
                    [gate[k] for k in ['start_s','end_s','fade_in_s','fade_out_s']],
                    'Gate changed for '+name)
            kw = {arg.arg: arg.value for arg in call.keywords}
            tracking = call.args[7] if len(call.args) > 7 else kw.get('track')
            require((ast.literal_eval(tracking) if tracking else 0) == spec['tracking'],
                    'Tracking mismatch for '+name)
            require(ast.literal_eval(kw['shadow']) == spec['shadow_opacity'],
                    'Shadow changed for '+name)
            require((ast.literal_eval(kw['align']) if 'align' in kw else 'left')
                    == spec['align'], 'Alignment changed for '+name)
            rgb = kw.get('rgb')
            colors = literal(fn, 'honey') if isinstance(rgb, ast.Name) else (
                ast.literal_eval(rgb) if rgb else (255, 250, 244))
            require(list(colors) == spec['rgb8'], 'Color changed for '+name)
    tv = tokens['timeline_tracks']['television']
    a, b = tv['heart_frames_inclusive']
    require(b-a+1 == tv['frame_count'] == 240 and
            [x+tv['daylight_to_heart_frame_offset'] for x in tv['daylight_source_frames_inclusive']]
            == [a, b], 'TV timebase mismatch')


def journey_type(tokens, profile):
    """Check the printed heart's source without loading any renderer or font."""
    spec = tokens['edition_specific_additions']['journey_heartlight']
    recipe = profile['production_recipe']['type']
    before = tokens['timeline_tracks']['cosmic_overlay']
    reuse, place, timing = spec['reuse'], spec['placement'], spec['clock']
    light = tree(JOURNEY/'heartlight.py')
    title, paint = function(light, 'title'), function(light, 'paint')
    start, end = literal(light, '(START, END)')
    fps = profile['baseline']['target']['fps']
    require(spec['reel_checks'] == ['rendered', 'decoded', 'screened']
            and spec['source'].startswith('film/heart/journey/heartlight.py::')
            and spec['copy_source'] == 'film/heart/journey/heartlight.py::COPY',
            'Journey printed type record changed')
    require([start, end] == [3221, 3313] == timing['frame_interval_half_open']
            == recipe['frames_half_open'] and end-start == timing['frame_count'] == 92
            and fps == timing['fps'] == 24
            and [round(i/fps, 10) for i in (start, end)] == timing['time_seconds_interval_half_open'],
            'Journey heart interval changed')
    require(any(isinstance(n, ast.If) and expression(n.test, 'i < START or i >= END')
                and ast.unparse(n.body[0]) == 'return img' for n in paint.body),
            'Journey lettering guard changed')

    # The shadow, veil and travelling highlight have separate gates.
    def gate(node, record, expected):
        calls = [n for n in ast.walk(node) if isinstance(n, ast.Call)
                 and ast.unparse(n.func) == 'look.gate']
        require(len(calls) == 1 and len(calls[0].args) == 5 and
                ast.unparse(calls[0].args[0]) == 'i', 'Journey gate clock changed')
        values = [record[k] for k in ('start', 'end', 'fade_in_frames', 'fade_out_frames')]
        require(values == expected == [ast.literal_eval(a) for a in calls[0].args[1:]],
                'Journey lettering gate changed')

    lighting = spec['appearance']['light']
    gate(assigned(paint, 'gate'), timing['text_gate_frames'], [start, end-1, 17, 19])
    gate(assigned(paint, 'veil'), timing['veil_gate_frames'], [start, end-1, 14, 18])
    gate(assigned(paint, 'glint'), lighting['glint_gate_frames'], [start, 3254, 10, 12])
    reveal = lighting['reveal']
    require([reveal[k] for k in ('start_frame','sweep_frames','rise_frames','fade_frames')]
            == [3222, 4.25, 15, [3293, 3312]]
            and expression(assigned(paint,'age'), 'np.clip((i-3222-u*4.25)/15.,0.,1.)')
            and expression(assigned(paint,'opacity'),
                           'age*age*(3.-2.*age)*(1-look.smooth(i,3293.,3312.))'),
            'Journey light reveal changed')
    mid, baseline, size, track = literal(light, '(MID, BASELINE, SIZE, TRACKING)')
    require([mid, baseline, size, track] == [960, 542, 79, .005]
            == [place[k] for k in ('horizontal_center_x_px','baseline_y_px','size_px','tracking')]
            == [*recipe['center_px'], recipe['size_px'], recipe['tracking']]
            == [before[k] for k in ('x_px','baseline_y_px','size_px','tracking')]
            and place['alignment'] == before['align'] == 'center'
            and expression(assigned(title, '(x, y)'), '(round(MID-pad-w*.5),BASELINE-pad-SIZE)'),
            'Journey heart placement changed')
    face = tokens['faces']['light']
    require(reuse['face_token'] == recipe['face_token'] == before['face'] == 'light'
            and (face['family'],face['style'],face['weight']) == ('Inter Display','Light',300)
            and all(reuse[k] == face[k] for k in ('family','style','weight','font_version','license_file'))
            and reuse['font_file'] == face['file'] == 'film/assets/fonts/InterDisplay-Light.otf'
            and expression(assigned(title, '(a, s, w, pad)'), "look.lettering(COPY,'light',SIZE,TRACKING)"),
            'Journey Inter Display Light changed')
    before_ink = function(tree(FILM/'heart/edit.py'), 'cosmic')
    require(any(isinstance(n, ast.Call) and ast.unparse(n.func) == 'ink'
                and ast.literal_eval(n.args[1]) == literal(light,'COPY') for n in ast.walk(before_ink)),
            'Journey heart wording differs from West')
    # The optical check is performed in the staged image test. Here compare
    # its expected rounded position, leaving the nominal centre at x=960.
    raster_test = function(tree(JOURNEY/'test_light.py'), 'test_type')
    require(any(isinstance(n,ast.Call) and ast.unparse(n.func) == 'self.assertEqual'
                and expression(n.args[0], '(block[1].start+pad+width*.5,heartlight.BASELINE)')
                and ast.literal_eval(n.args[1]) == (place['raster_center_x_px'],baseline)
                for n in ast.walk(raster_test)), 'Journey raster centre changed')
    glyph = function(tree(FILM/'recut/look.py'), 'lettering')
    raster = tokens['foreground_presets']['shared_raster']
    scale, pad = literal(glyph,'ss'), literal(glyph,'pad')
    space = round(size*scale*track)
    require(scale == raster['supersample'] == place['supersample'] == 4
            and pad == raster['block_padding_px'] == place['glyph_block_padding_px'] == 54
            and baseline-pad-size == place['glyph_block_top_y_px']
            and expression(assigned(glyph,'space'), 'round(px*ss*tracking)')
            and space == place['tracking_raster_px'] and space/scale == place['tracking_output_px']
            and place['resample'] == raster['resample'] == 'Lanczos'
            and any(isinstance(n,ast.Attribute) and ast.unparse(n)=='Image.Resampling.LANCZOS'
                    for n in ast.walk(glyph)), 'Journey raster changed')


def journey_edit(style, tokens, profile, decisions):
    """Distinguish newly encoded groups from frames with new lettering."""
    fixed, base = style['fixed'], profile['baseline']
    west, edit = decisions['preserved_west_and_edit'], decisions['edit']
    spec = tokens['edition_specific_additions']['journey_heartlight']
    handoff = spec['west_handoff']
    release = tree(JOURNEY/'release.py')
    cuts = literal(tree(FILM/'heart/edit.py'), 'CUTS')
    west_release = tree(FILM/'heart/west/release.py')
    joins = [*literal(west_release,'CUTS'), cuts[-2]]
    require(base['profile'] == '../style.json' and handoff['source_profile'] == 'style.json'
            and handoff['source_edition'] == style['edition'] == 'East to West'
            and style['id'] == 'one-petal.realistic-3d.west.1'
            and west['comparison_baseline'] == 'film/heart/west/README.md'
            and west['source_match_checks'] == [[i-1,i] for i in joins]
            and handoff['group_source'] == 'film/heart/journey/release.py::WORDS'
            and handoff['source_record'] == 'film/heart/journey/sources.py::MASTER'
            and SHA.fullmatch(literal(tree(JOURNEY/'sources.py'),'MASTER'))
            and west['original_cut_boundaries'] == list(cuts)
            and edit['clock_fps'] == fixed['fps'] == base['target']['fps']
            and edit['expected_total_frames'] == cuts[-1] == base['target']['frames']
            == literal(west_release,'COUNT') == 3888,
            'Journey West baseline changed')
    # Read the actual assembler expressions and cross-check both independent lists.
    dust, cities = literal(release,'DUST'), literal(release,'CITIES')
    words, arrival = literal(release,'WORDS'), literal(release,'ARRIVAL')
    groups = (*dust, *cities, words, arrival)
    require(expression(assigned(release,'PICTURES'), '(*DUST,*CITIES,WORDS)')
            and expression(assigned(release,'REELS'), '(*PICTURES,ARRIVAL)')
            and expression(assigned(function(release,'assemble'),'ranges'),
                           'DUST[:1] if test else REELS')
            and groups == literal(tree(JOURNEY/'evidence.py'),'REELS')
            and [list(pair) for pair in groups] == edit['spans'],
            'Journey replacement groups changed')
    require(len(dust) == 6 and len(cities) == 5 and cities[0][0] == 1296
            and cities[-1][1] == fixed['affected_frames'][0][1]
            and list(arrival) == fixed['affected_frames'][1]
            and all(0 <= a < b <= cuts[-1] and not any(a < c < b for c in cuts) for a,b in groups)
            and all(left[1] <= right[0] for left,right in zip(groups,groups[1:])),
            'Journey group crosses an edit or another group')
    changed = sum(b-a for a,b in groups)
    require(changed == edit['expected_replacement_frames'] == 1692
            and cuts[-1]-changed == edit['expected_retained_frames'] == 2196,
            'Journey West packet counts changed')
    start, end = spec['clock']['frame_interval_half_open']
    require(list(words) == handoff['reel_frames_half_open'] == [3203,3347]
            and words[1]-words[0] == handoff['reel_frame_count'] == 144
            and [[words[0],start],[end,words[1]]] == handoff['west_picture_ranges_half_open']
            and handoff['retains_west_on_both_sides'] is True,
            'Journey West heart handles changed')
    # Each revised picture group must use the intended source at the same frame.
    reel = function(release,'reel')
    render = function(release,'render')
    require(any(expression(n, 'picture.Reader(master)') for n in ast.walk(render) if isinstance(n, ast.Call))
            and any(expression(n, 'reel(old,start,end)') for n in ast.walk(render) if isinstance(n, ast.Call)),
            'Journey West reader changed')
    branches = {ast.unparse(n.test): n for n in ast.walk(reel) if isinstance(n,ast.If)}
    for condition, call in [('(start, stop) in DUST', 'pollen.expose(old(i).copy(),i)'),
                            ('(start, stop) in CITIES', 'pollen.expose(optics.make(i,old,camera),i)')]:
        require(condition in branches and any(expression(n, call)
                for stmt in branches[condition].body for n in ast.walk(stmt) if isinstance(n,ast.Call)),
                'Journey early or city source changed')
    arrivals = function(tree(JOURNEY/'arrivals/finish.py'), 'pictures')
    require(expression(assigned(arrivals,'lens'), "FixedLens(moving='company')")
            and expression(assigned(arrivals,'shot'), 'lettering(img,i)'),
            'Journey closing lens or lettering changed')
    require(any(expression(node.test, 'heartlight.START<=i<heartlight.END')
                and isinstance(node.body[0], ast.Expr) and isinstance(node.orelse[0], ast.Expr)
                and expression(node.body[0].value, '(yield i,heartlight.frame(camera,i,old))')
                and expression(node.orelse[0].value, '(yield i,old(i))')
                for node in ast.walk(reel) if isinstance(node,ast.If) and node.orelse),
            'Journey heart reader changed')
    light = tree(JOURNEY/'heartlight.py')
    # The reel must read the same West frame on both sides of each blend.
    frame = function(light, 'frame')
    require(expression(assigned(frame, 'new'), 'paint(raw(camera,i),i)')
            and any(isinstance(n, ast.Return)
                    and expression(n.value, 'cv2.addWeighted(new,a,west(i),1.-a,0.)')
                    for n in ast.walk(frame)), 'Journey West picture changed')
    blend = handoff['blend_gate_frames']
    require([blend[k] for k in ('start','end','fade_in_frames','fade_out_frames')]
            == [start-1,end,4,5] and expression(assigned(frame,'a'), 'look.gate(i,START-1.,END,4.,5.)'),
            'Journey West edge blend changed')
    return dict(baseline=style['id'], groups=len(groups), replaced=changed,
                retained=cuts[-1]-changed, heart_exposures=end-start, heart_group=words[1]-words[0])


def production(style):
    camera = tree(SUN/'set.py')
    guests = tree(SUN/'arrivals.py')
    cars = tree(SUN/'vehicles.py')
    moving = tree(SUN/'moving.py')
    shot = style['shot']
    jacket = [a for a, _ in literal(guests, 'WOOL')]
    require(jacket == shot['wardrobe']['coats_srgb'] and len(jacket) == shot['walk']['guests'],
            'Wardrobe or cast changed')
    require(list(literal(cars, 'BODIES')) == shot['cars']['profiles'], 'Body profiles changed')
    require(literal(camera, 'sun.data.energy') == shot['key']['energy'] and
            list(literal(camera, 'sun.data.color')) == shot['key']['linear_rgb'],
            'Morning key changed')
    require(literal(moving, 'c.seed') == shot['movement']['seed'] and
            literal(moving, 'S.sc.render.motion_blur_shutter') == shot['walk']['shutter_frames'],
            'Moving exposure changed')
    active = tree(FILM/'heart/west/ending.py')
    require(literal(active,'RADIUS') == shot['optics']['constant_px'], 'West aperture changed')
    fixed = next(n for n in active.body if isinstance(n,ast.ClassDef) and n.name=='FixedLens')
    iris = function(fixed,'iris')
    require(len(iris.body)==1 and ast.unparse(iris.body[0])=='return RADIUS',
            'West iris varies during the final reel')
    # Validate the previous moving iris independently for reversibility.
    old = doc(style['fixed']['parent'])['shot']
    require(old['movement'] == shot['movement'] and old['view'] == shot['view'],
            'Inherited performance or camera changed')
    lens = function(tree(SUN/'lens.py'), 'focus')
    for n in lens.body:
        if isinstance(n, ast.Assign):
            require([ast.literal_eval(a) for a in n.value.args[1:]]
                    == old['optics']['intervals_s'][ast.unparse(n.targets[0])],
                    'Focus interval changed')
    # The public records check runs without loading Blender or importing any renderer.
    numbers = [n.value for n in ast.walk(lens.body[-1]) if isinstance(n, ast.Constant)]
    for field in ['minimum_px','initial_excess_px','landing_delta_px','still_delta_px']:
        require(old['optics'][field] in numbers, 'Focus value changed for '+field)
    ranges = shot['movement']['ranges_start_stop_spp']
    require([i for a,b,_ in ranges for i in range(a,b)] == list(range(3535,3888)),
            'Missing or overlapping motion range')
    return {n: sum(b-a for a,b,s in ranges if s == n) for n in {s for _,_,s in ranges}}


def check_link(folder, link):
    if link.startswith(('https://','http://','#')):
        return
    name = link.split('#')[0]
    path = (folder/name).resolve()
    require(path.is_relative_to(ROOT) and path.exists(), 'Broken reference '+name)


def check():
    style, scenes, tokens = map(doc, ['style.json','scenes.json','type.json'])
    for file in HERE.rglob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)', file.read_text(encoding='utf-8')):
            check_link(file.parent, link)
    for file in HERE.rglob('*.json'):
        doc(file)
    sources, packages = catalog(), catalog(PACKS, True)
    frames = clock(style, scenes)
    type_check(tokens)
    profile, decisions = map(doc, ['journey/profile.json','journey/decisions.json'])
    journey_type(tokens, profile)
    journey = journey_edit(style, tokens, profile, decisions)
    spp = production(style)
    return dict(profile=style['id'], sources=sources, packages=packages,
                frames=frames, samples=spp, groups=len(scenes['scenes']), journey=journey,
                records={p.relative_to(ROOT).as_posix():sha(p.read_bytes())
                         for p in [ASSETS,PACKS,HERE/'scenes.json',HERE/'type.json',HERE/'style.json',
                                   HERE/'journey/profile.json',HERE/'journey/decisions.json']})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--export', type=Path, help='New private JSON outside the checkout')
    args = p.parse_args()
    state = check()
    rows = state['sources']
    n = sum(bool(r['sha256']) for r in rows)
    print(len(rows), 'sources,', n, 'recorded digests,', len(rows)-n, 'unrecorded,',
          len(state['packages']), 'build inputs')
    print(state['groups'], 'encoder groups,', state['frames'], 'frames,',
          'planned guest exposures by sample count', state['samples'])
    journey = state['journey']
    print(journey['groups'], 'Journey groups,', journey['replaced'], 'replacement frames,',
          journey['retained'], 'West packets retained,', journey['heart_exposures'],
          'heart exposures in', journey['heart_group'], 'reel frames')
    if args.export:
        require(not args.export.resolve().is_relative_to(ROOT), 'Export outside the checkout')
        with args.export.open('x', encoding='utf-8') as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
            f.write('\n')


if __name__ == '__main__':
    main()
