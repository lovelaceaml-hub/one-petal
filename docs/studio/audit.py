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
LETTERING = FILM / 'heart/lettering'
CLEAR = FILM / 'heart/clear.json'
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


def light_fonts(spec):
    """Check variable face definitions without opening any font or mesh."""
    faces = assigned(tree(LETTERING/'glyphs/outlines.py'), 'FACES')
    expected = {'main': ('Plus Jakarta Sans', 750, 745),
                'italic': ('Libre Baskerville Italic', 400, 770)}
    require(spec['font_license'] == 'SIL Open Font License 1.1' and set(spec['fonts']) == set(expected)
            and [ast.literal_eval(call.args[0]) for call in faces.elts] == list(expected),
            'Light needs both mesh alphabets')
    for call in faces.elts:
        key, name, file, weight, cap = map(ast.literal_eval, call.args[:5])
        face = spec['fonts'][key]
        require((name, weight, cap) == expected[key] ==
                (face['name'], face['weight'], face['cap_per_1000'])
                and file == face['file'] and ast.literal_eval(call.args[7]) == face['notice']
                and all(SHA.fullmatch(ast.literal_eval(call.args[i])) for i in (6,8)),
                'Light outline or license changed for '+key)
    geom = spec['geometry']
    mesh = tree(LETTERING/'glyphs/construct.py')
    require(geom['cap_units'] == 1 and geom['crease_degrees'] == literal(mesh,'CREASE')
            and all(geom[name] == literal(mesh,name.upper()) for name in ('radius','depth','sections'))
            and geom['italic_g_radius'] == .00425
            and expression(assigned(function(mesh,'build'),'radius'),
                           ".00425 if (face.key,ch)==('italic','g') else RADIUS"),
            'Light bevel or mesh depth changed')


def light_surfaces(spec, source, cues):
    """Follow the actual crop and projection paths. Never run a renderer."""
    paths = spec['sources']
    for item in paths.values():
        path = ROOT / item.split('::')[0]
        require(path.is_relative_to(LETTERING) and path.is_file(), 'Missing Light source '+item)
    tex = spec['textures']
    extract = function(tree(LETTERING/'comps/textures.py'), 'extract')
    for name in ('tissue','trees'):
        tile = tex[name]
        x,y,right,bottom = tile['crop']
        expected = f"frame({tile['frame']})[{y}:{bottom},{x}:{right}]"
        require(expression(assigned(extract,name), expected), 'Light crop changed for '+name)
    sky = function(tree(LETTERING/'space/cosmo/prepare.py'),'extract')
    x,y,right,bottom = tex['gas']['crop']
    require(expression(assigned(sky,'star'), f"frame({tex['stars']['frame']})")
            and any(isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=='gas'
                    and expression(n.value,f"frame({tex['gas']['frame']})") for n in ast.walk(sky))
            and y == 0 and any(isinstance(n,ast.Assign) and expression(n.value, f'gas[:{bottom},{x}:{right}]')
                               for n in sky.body), 'Light spiral sources changed')

    exposure = tree(LETTERING/'comps/expose.py')
    comp = function(exposure,'composite')
    require(expression(assigned(comp,'pic'), 'clean.restore(i,bgr)')
            and expression(assigned(comp,'cue'),'next(cues(i),None)')
            and expression(assigned(comp,'a'), 'cv.extractChannel(word,3)')
            and spec['plane']['coverage_channel'] == 3, 'Light clean or mask path changed')
    branches = {ast.unparse(n.test):n for n in ast.walk(comp) if isinstance(n,ast.If)}
    for code, guard in [('OP24','n == 24'), ('OP26','n == 26'), ('OP29','n == 29'),
                        ('OP30','n in (30, 31)'), ('OP31','n in (30, 31)')]:
        require(guard in branches, 'Missing Light mask '+code)
        branch = branches[guard]
        require(all(ast.unparse(assigned(branch,key).func) == cues[code][key] for key in ('face','shield')),
                'Light layer assignment '+code)
    reflect = ast.literal_eval(assigned(comp,'(kind, strength)').value)
    require(reflect == {n:tuple(cues[f'OP{n}']['reflection']) for n in (29,30,31)},
            'Light reflection strengths changed')
    require(sum(isinstance(n,ast.Call) and ast.unparse(n.func)=='west.through'
                for n in ast.walk(comp)) == 1 and 'n == 31' in branches
            and expression(branches['n == 31'].body[0].value,'west.through(i)')
            and [cues[c]['anchor']['glass_passes'] for c in ('OP30','OP31')]==[0,1],
            'Light office glass must cover WEST once')
    sample = assigned(function(exposure,'city_face'),'room')
    require(expression(sample,'sample(pic,x,y+.89*p.cap)')
            and all(cues[c]['anchor']['room_offset_caps']==.89 for c in ('OP30','OP31')),
            'Light window sampling changed')

    bud = cues['OP24']['anchor']
    keys = assigned(source, 'BRANCH')
    require(bud['curve']=='BRANCH' and list(ast.literal_eval(keys.args[0]))==bud['keys']
            and list(literal(tree(LETTERING/'petal/bud/bud.py'),'(FIRST, STOP)'))==bud['bud_frames'],
            'Light bud timing changed')
    ridge = tree(LETTERING/'east/ridge.py')
    wall = cues['OP26']['anchor']
    require(expression(assigned(function(ridge,'_plane'),'(eye, axes, focal)'),
                       f"_great_wall({wall['reference']})")
            and [ast.literal_eval(x) for x in function(ridge,'quad').args.defaults[-2:]]
            == [wall['bank_degrees'], wall['distance']], 'Light ridge calibration changed')
    spiral = cues['OP36']
    sky = function(tree(LETTERING/'space/cosmo/horizon.py'),'expose')
    require(spiral['face']=='expose' and spiral['shield']=='core'
            and spiral['anchor']['edge_fractions']==[.099,.12]
            and expression(assigned(sky,'envelope'),'min(1.,max(0.,min(phase/.099,(1.-phase)/.12)))')
            and expression(assigned(branches['n == 36'],'output'),
                           'expose(i,pic,a,box,phase=(i-2960.)/105.,strength=cue.density)'),
            'Light spiral exposure changed')


def light_poses(spec, cues):
    """Check the full-film gates, including the shared city branch and separate sky reveal."""
    source = tree(LETTERING/'comps/choreography.py')
    engine = tree(LETTERING/'comps/engine.py')
    pose = function(source,'plane').body[0].value
    scale = spec['plane']
    require(spec['active_face']=='main' and spec['study_only_face']=='italic'
            and expression(pose,'Pose(text,x,y,cap,depth=.03,skew=width,polish=0.,gap=gap,lag=0.,turn=0.,**kwargs)')
            and [scale[k] for k in ('depth_scale','polish','lag','turn')]==[.03,0,0,0]
            and any(isinstance(n,ast.AnnAssign) and ast.unparse(n.target)=='tiny'
                    and ast.literal_eval(n.value) is False for n in ast.walk(engine)),
            'Light main mesh or motion changed')
    require(expression(function(source,'fade').body[0].value,
                       'smooth(i,first,rise)*smooth(i,stop,fall)'), 'Light fade formula changed')
    branches = [n for n in function(source,'cues').body if isinstance(n,ast.If)]
    require(len(branches) == 5 and sum(isinstance(n,ast.Yield) for n in ast.walk(function(source,'cues')))==5,
            'Light must have five pauses')
    for branch,code in zip(branches, ('OP24','OP26','OP29','OP30','OP36')):
        cue = cues[code]
        first, stop = cue['frames']
        call = branch.body[-1].value.value
        number,plane,alpha = call.args[:3]
        if code == 'OP30':
            require(expression(branch.test,'1582<i<1668 or 1670<i<1749')
                    and expression(assigned(branch,'eastern'),'i<1668')
                    and expression(number,'30 if eastern else 31')
                    and expression(plane,"plane('EAST' if eastern else 'WEST',x,y,cap,gap,width,focus=focus)")
                    and expression(alpha,'.90*a'), 'Light city branch changed')
            continue
        require(expression(branch.test, f'{first}<=i<{stop}')
                and ast.literal_eval(number)==int(code[2:]) and ast.literal_eval(plane.args[0])==cue['word'],
                'Light renderer clock or word '+code)
        if code == 'OP36':
            require(ast.literal_eval(alpha)==cue['density'] and cue['anchor']['opening']=='O'
                    and cue['anchor']['phase']==[2960,105] and cue['anchor']['cap']==[190,-41]
                    and expression(assigned(branch,'cap'),'190.-41.*((i-2960.)/105.)')
                    and literal(branch,'gap')==cue['gap'] and cue['width']==1.
                    and expression(assigned(branch,'origin'),'x+cap*(width*.5-pens[1]-(left+right)*.5)'),
                    'Light O placement changed')
            continue
        gate = assigned(branch,'a') if code == 'OP24' else alpha.right
        require(ast.literal_eval(alpha.left)==cue['density'] and ast.unparse(gate.func)=='fade'
                and [ast.literal_eval(k) for k in gate.args[1:]]==cue['gate']
                and [ast.literal_eval(k) for k in plane.args[4:6]]==[cue['gap'],cue['width']],
                'Light gate or spacing '+code)
        if code == 'OP26':
            target = cue['anchor']
            require([ast.literal_eval(k.value) for k in call.args[3].keywords]
                    == target['baseline_xy']+target['size'], 'Light forest plane changed')
        if code == 'OP29':
            a = cue['anchor']
            require(a['phase']==[1224,85] and a['cap']==[166,27] and a['x']==[1218,47]
                    and a['ebb']==[1271,1308] and expression(assigned(branch,'phase'),'(i-1224)/85.')
                    and expression(assigned(branch,'cap'),'166.+27.*phase')
                    and expression(assigned(branch,'x'),'1218.+47.*phase')
                    and expression(assigned(branch,'ebb'),'smooth(i,1271,1308)')
                    and expression(assigned(branch,'y'),'east.waterline(i,x)+cap*(.087+.48*ebb)'),
                    'Light waterline changed')
    city = function(tree(LETTERING/'west/skyline.py'),'city')
    sides = [n for n in city.body if isinstance(n,ast.If)]
    require(len(sides)==2, 'Light skyline count changed')
    for branch,code in zip(sides, ('OP30','OP31')):
        cue = cues[code]
        anchor = cue['anchor']
        a,b,c,d = cue['gate']
        x,y,h = anchor['offset_and_cap']
        call = branch.body[-1].value
        require(cue['frames']==[a+1,d] and expression(branch.test, f'{a}<i<{d}')
                and expression(assigned(branch,'gate'),f'_ease(i,{a},{b})*(1.-_ease(i,{c},{d}))')
                and expression(assigned(branch,'(x, y)'),f"points[{anchor['point']!r}]")
                and ast.literal_eval(assigned(branch,'scale').right)==anchor['scale_divisor']
                and expression(call, f"Placement(x-{float(-x)}*scale,y{'+' if y>0 else '-'}{float(abs(y))}*scale,"
                               f"{float(h)}*scale,{cue['width']},{cue['gap']},gate*{anchor['gain']})")
                and cue['density']==.90, 'Light skyline controls '+code)
    light_surfaces(spec, source, cues)


def light_check(spec):
    """Check all eight print ranges against the clean and lettering branches."""
    light_fonts(spec)
    shots = doc(LETTERING/'editorial/shots.json')
    render = doc(LETTERING/'editorial/render.json')
    clock = spec['clock']
    require(spec['picture_source']=='Journey' and spec['revision']==render['revision']=='light-02'
            and clock['fps']==24 and clock['frame_origin']==0 and clock['stop']=='exclusive'
            and clock['frame_size_px']==list(literal(tree(LETTERING/'comps/engine.py'),'(W, H)'))==[1920,1080],
            'Light source or timeline changed')
    clean = [c['frames'] for c in spec['clean_only']]
    require(clean==[list(pair) for pair in literal(tree(LETTERING/'clean/clean.py'),'WINDOWS')]
            ==[[6,86],[482,563]], 'Light clean windows changed')
    rows = spec['cues']
    cues = {c['code']:c for c in rows}
    require(len(shots)==len(rows)==len(cues)==clock['cue_count']==6
            and list(cues)==['OP24','OP26','OP29','OP30','OP31','OP36']
            and [r['pause'] for r in rows]==[1,2,3,4,4,5] and clock['pauses']==5,
            'Light cue order or pauses changed')
    ranges = sorted(clean+[c['frames'] for c in rows])
    clean_count = sum(b-a for a,b in clean)
    total = sum(b-a for a,b in ranges)
    require(ranges==render['ranges'] and len(ranges)==clock['range_count']==8
            and all(0 <= a < b <= 3888 for a,b in ranges)
            and all(l[1] < r[0] for l,r in zip(ranges,ranges[1:]))
            and [cues['OP30']['frames'][1],cues['OP31']['frames'][0]]==clock['city_gap']==[1668,1671]
            and total==clock['unique_frames']==633 and clean_count==clock['clean_frames']==161
            and total-clean_count==clock['cue_frames']==472, 'Light print ranges or city gap changed')
    light_poses(spec, cues)
    guide = (HERE/'TYPE.md').read_text(encoding='utf-8')
    used = set()
    for shot,cue in zip(shots,rows):
        code = cue['code']
        a,b = cue['frames']
        samples, studies = cue['samples'], cue['studies']
        require(code==shot['code'] and [a,b]==[shot['start'],shot['stop']]
                and cue['word']==shot['hero']==shot['words'] and shot['accent']==''
                and samples==shot['frames'] and len(samples)==3
                and a <= samples[0] < samples[1] < samples[2] < b, 'Light editorial match '+code)
        require(studies==shot['techniques'] and len(set(studies))==len(studies)==2
                and set(studies)<=spec['recipes'].keys(), 'Light recipe links '+code)
        used.update(studies)
    require(set(spec['recipes'])==used and
            all(f'### {k}\n\n**{title}.**' in guide for k,title in spec['recipes'].items()),
            'Light recipe name changed')

    def tc(i):
        return f'{i//1440:02d}:{i//24%60:02d}:{i%24:02d}'

    for row in [*spec['clean_only'],*rows]:
        a,b = row['frames']
        samples = ', '.join(map(str,row.get('samples',[]))) or 'Both edges'
        links = ' · '.join(f"[{k}](#{k.lower().replace('.','')})" for k in row.get('studies',[]))
        values = [str(row.get('pause','Clean')),row.get('code','Plate'),row.get('word',row.get('name')),
                  f'{a} to {b}',f'{tc(a)} to {tc(b)}',samples]
        require('| '+' | '.join(values)+' | '+links in guide, 'Light guide clock or link '+values[2])
    return dict(revision=spec['revision'], cues=len(shots), pauses=clock['pauses'], ranges=len(ranges),
                clean_frames=clean_count, cue_frames=total-clean_count, unique_frames=total, study_links=len(used))


def clear_check(spec):
    """Clear reuses Light's clean plates, never its six lettering cues."""
    plan = doc(CLEAR)
    repairs = [item['frames'] for item in spec['clean_only']]
    require(plan == {'revision': spec['revision'], 'ranges': repairs}
            and all(type(i) is int for pair in plan['ranges'] for i in pair),
            'Clear must use exactly the two clean ranges and their receipt revision')
    return dict(revision=plan['revision'], ranges=len(repairs),
                clean_frames=sum(b-a for a,b in repairs), cues=0)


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
    lettering = tokens['edition_specific_additions']['light_lettering']
    light = light_check(lettering)
    clear = clear_check(lettering)
    spp = production(style)
    return dict(profile=style['id'], sources=sources, packages=packages,
                frames=frames, samples=spp, groups=len(scenes['scenes']), journey=journey,
                light=light, clear=clear,
                records={p.relative_to(ROOT).as_posix():sha(p.read_bytes())
                         for p in [ASSETS,PACKS,HERE/'scenes.json',HERE/'type.json',HERE/'style.json',
                                   HERE/'journey/profile.json',HERE/'journey/decisions.json',
                                   LETTERING/'editorial/shots.json',LETTERING/'editorial/render.json',
                                   CLEAR]})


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
    light = state['light']
    print('Archived Light', light['revision'], 'source checks,', light['cues'], 'cues,', light['pauses'], 'pauses,',
          light['ranges'], 'ranges,', light['cue_frames'], 'lettered +', light['clean_frames'],
          'clean =', light['unique_frames'], 'frames,', light['study_links'], 'linked techniques')
    clear = state['clear']
    print('Current Clear plan,', clear['ranges'], 'repairs,', clear['clean_frames'],
          'clean frames,', clear['cues'], 'environmental titles')
    if args.export:
        require(not args.export.resolve().is_relative_to(ROOT), 'Export outside the checkout')
        with args.export.open('x', encoding='utf-8') as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
            f.write('\n')


if __name__ == '__main__':
    main()
