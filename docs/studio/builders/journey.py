"""Refresh the West design records for the Journey picture pass.

The input and output are caller supplied. This builder reads the archived
West book, keeps the unaffected designs, refreshes the
changed shots and adds OP15 through OP22. It never writes the
input file.
"""
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path
import json
import re

WEST = 'one-petal.realistic-3d.west.1'
JOURNEY = 'one-petal.realistic-3d.journey.1'


def clock(frame):
    return f"{frame//1440:02d}:{frame//24%60:02d}.{frame%24:02d}"


LESSONS = {
    "OP01": ["T13.1","T13.3"],
    "OP02": ["T05.2","T15.1"],
    "OP03": ["T04.1","T13.1"],
    "OP04": ["T06.2","T06.4"],
    "OP05": ["T05.3","T04.1"],
    "OP08": ["T07.1","T15.4"],
    "OP09": ["T05.3","T13.1"],
    "OP12": ["T08.2","T16.2"],
    "OP13": ["T15.1","T05.1"],
}


# Applied to copies only. Character and chapter names remain stable across editions.
UPDATES = {
    "OP04": dict(
        source="film/heart/route.py",
        more="docs/SHOT-NOTES.md",
        settings="Introduce the Paris view at 932. Keep the foreground from Giza through 973. The complete word “cities” starts near 42.68 s.",
    ),
    "OP05": dict(
        more="film/heart/route.py",
        settings="The blend starts after 1160. Check the last reflected layer at 1230 and the first open frame at 1231. The word “seas” falls at 51.888 to 52.639 s. Sunset reaches the water near 1364.",
    ),
    "OP06": dict(
        title="Cross the country in a window",
        frames=[1660, 1696, 1722],
        labels=["Reflection", "Halfway through", "Lake visible"],
        desc="Let the camera follow a real reflection until the street on the other side becomes Las Vegas.",
        steps=[
            "Keep the two cities on the same clock. Prepare the lake, street, room lights and depth correction before blending the city seen through the window.",
            "Read the fourth channel of the near image as transmission. Blur the weighted light and its coverage together. An unweighted blur leaves a dark edge.",
            "Soften the horizontal rail before it fills the upper third. Carry the same bending foreground through the overlap, then give the viewer time to recognize the lake.",
        ],
        settings="“From the east” begins at 67.805 s and “to the west” at 70.893 s. The two views overlap for 64 frames, 1660 through 1723. Both last frames transmit the entire view.",
        check="Play the line at normal speed. Step through 1674, 1696 and 1707 to catch doubled bars, dark edges, a sudden jump in scale or a second petal.",
        source="film/heart/journey/optics.py",
        more="film/heart/journey/harbor/HANDOFF.md",
        techniques=["T04.1", "T06.4"],
        related="OP07, OP18",
    ),
    "OP07": dict(
        title="Name the place with light",
        frames=[1757, 1822, 1937],
        labels=["Enter the district", "Spoken name", "Lake turn"],
        desc="Let the tower, lit balloon, wheel and line of fountains identify the Strip as the voice names the city.",
        steps=[
            "Start with the surveyed lake edge and street. Check the wheel to the left of the replica tower, the balloon near the road and the mountains beyond the light.",
            "Break the nearest long rows into rooms, terraces, separate pools of traffic light and gaps. Keep hotel names, logos and invented boards out of view.",
            "Turn only partway while the voice is speaking. Keep the tower and balloon together, then guide the eye left over running water.",
        ],
        settings="The place name begins at 75.875 s. Trace at 48 samples per pixel through 1859, then 64 through 2003. Use the early and late camera joins in OP19.",
        check="Pause on the place name. The tower tip, balloon and moving petal should read separately. Resume at full speed to check the water carries the turn.",
        source="film/heart/journey/strip/HANDOFF.md",
        more="film/heart/journey/strip/panes.py",
        techniques=["T15.1", "T15.3"],
        related="OP18, OP19, OP20",
    ),
    "OP08": dict(
        labels=["Approach", "First church view", "Later church view"],
    ),
    "OP10": dict(
        title="Bring the last star home",
        frames=[3258, 3389, 3409, 3435],
        labels=["Read the heart", "One light", "Brightest point", "First bloom"],
        desc="Let the heart hold the spoken line. Give its last point of light the same optical center as the returning flower.",
        steps=[
            "Shape the projected web into two shoulders and a point. Keep its filaments moving under the short phrase in OP21.",
            "Let the words disappear before the heart shrinks to a single star. Ease its brightness independently of the scale of the heart.",
            "Follow the point across the cut at 3408. Increase the radius as the flower appears, then release the added light so the original petal color returns.",
        ],
        settings="The late light runs from 3361 through 3435 and peaks at 3409. Its spread grows from 16 to 127 px. Keep this gate independent of the earlier text.",
        check="Play through the last spoken consonant, cut and piano entrance. The center should stay fixed as the glow opens, with no flash at the change of shot.",
        source="film/heart/edit.py",
        more="film/heart/space/heart_lens.py",
        techniques=["T13.4", "T14.3"],
        related="OP09, OP14, OP21",
    ),
    "OP11": dict(
        title="Let a greeting interrupt a walk",
        frames=[3587, 3609, 3633, 3654, 3687],
        labels=["An open palm", "The reply", "Waiting", "Closing the gap", "Rejoin"],
        desc="Give two pairs different reasons to slow down. Keep the natural rhythm of everyone passing them.",
        steps=[
            "Fix the entrances, parked cars and lanes. Use independent route marks and vary which foot leads. Offset the head turn, shoulder, hand and bag.",
            "On the left, let the coral sleeve lift first. The answer starts later and continues through a stride. Plant both feet during the pause.",
            "In the other pair, send one visitor ahead. Let that person look back and wait. The companion gains ground, then the two continue together.",
        ],
        settings="Thirteen people. Source walk at 60 Hz, film at 24 fps. First palm at 1.65 s into the return, reply at 2.72 s, second pair waits at 4.37 to 5.55 s.",
        check="Watch the silhouettes through the final lens. Then check the clear view for planted shoes, free swinging hands and changing gaps between companions.",
        source="film/heart/journey/arrivals/HANDOFF.md",
        more="film/heart/journey/arrivals/performance.py",
        techniques=["T16.2", "T14.1"],
        related="OP13, OP14, OP22",
    ),
    "OP12": dict(
        source="film/heart/sunrise/lens.py",
        more="docs/studio/TYPE.md",
        check="Inspect the two lower lines against the moving crowd at 3670. Both lettering and blossom should stay sharp. Check the space between the verse and the invitation.",
    ),
    "OP13": dict(
        more="film/heart/west/ending.py",
        settings="Eight profiles, 84 positions. Near-row seed 712. Coat roughness 0.067, IOR 1.56, rubber roughness 0.64. Use the fixed 8.55 px base radius in the composite.",
    ),
    "OP14": dict(
        title="Settle on the flower",
        frames=[3528, 3728, 3731, 3887],
        labels=["Return in daylight", "Still moving", "First contact", "Final hold"],
        desc="The church and arriving members stay soft throughout the return. The eye follows the blossom all the way to the stone.",
        steps=[
            "Keep the background on its constant aperture. Apply the two depth responses before adding the foreground. Preserve the actual frontage and clear side window.",
            "Render the falling flower with the original 48-sample foreground and contact light. Match its digest to the earlier plate before compositing.",
            "Place the lettering after the lens. Let the blossom touch down, then hold as the last arrivals continue behind it.",
        ],
        settings="The return covers 3528 through 3887. Use an 8.55 px base radius with depth factors 1.226 and 0.756. Contact at 155.44 s rounds to frame 3731.",
        check="Compare 3728, 3731 and 3743. The shadow should meet the stone under the first point of support. Check for a sudden change of focus even in the final frame.",
        source="film/heart/journey/arrivals/finish.py",
        more="film/heart/west/ending.py",
        techniques=["T16.2", "T14.4"],
        related="OP10, OP11, OP12",
    ),
    "OP15": dict(
        title="Let a few grains catch the sun",
        frames=[319, 705, 857, 1034, 1215, 1612, 1806],
        labels=["At the stem", "Crosswind", "Desert sun", "Over the roofs", "Sea air", "Cool windows", "Fountain light"],
        desc="Leave a sparse glimmer behind the petal. Release it in short breaths and let the air carry it away.",
        steps=[
            "Choose an edge vertex on the bending surface at each release. Sample its world position and the wind at that instant. Work in camera-relative millimetres.",
            "Let the grain drift independently under drag. Give each grain its own brightness cycle. Reproject for each shutter sample and hide any grain behind the petal.",
            "Blend the warm core into available light with a soft highlight limit. Leave gaps during the landmark reveals, the glass crossing and the return.",
        ],
        settings="Seed 60821. Nine bursts, 109 grains in total. Seven shutter evaluations span ±0.20 frame. Release counts in travel order are 6, 15, 19, 8, 16, 3, 19, 6 and 17.",
        check="Check the detachment over the wall at full size. A dot should drift free, glint briefly and fade. It should never follow a fold after release or burn through the edge.",
        source="film/heart/journey/pollen.py",
        more="film/heart/journey/EFFECTS.md",
        techniques=["T14.1", "T14.3"],
        related="OP01, OP03, OP18",
        use="Use a small physical cue to link distant places. Reserve some passages for the unadorned flight.",
        why="A short independent drift lets the viewer see the air around the petal.",
        shot="flight",
    ),
    "OP16": dict(
        title="Time the torch to the strings",
        frames=[1416, 1462, 1488],
        labels=["Island approach", "Orchestra returns", "Bank left"],
        desc="Come in low across the harbor, reveal ground around the statue and catch the gold as the orchestra returns.",
        steps=[
            "Check the island plan, Fort Wood and pedestal against the park reference. Build the near cap, paving, gallery lights and wall returns. Keep the lawn quiet.",
            "Use the saved figure. Refine folds, crown framing and channels in the hair. Export the evaluated Blender meshes, reopen and compare the exports.",
            "Find the area-weighted center of the actual gold faces. Project it with the moving lens. Drive the glint from the luminance at that point and the musical beat.",
        ],
        settings="Model height 46 m. Seven crown rays and 25 glazed openings. Test the 19 × 19 px brightness patch at the projected flame. The peak falls on frame 1462.",
        check="Play through the bank. The coastal strip should run behind the statue, the torch should clear the top edge and the highlight should remain attached to the flame.",
        source="film/heart/journey/liberty/HANDOFF.md",
        more="film/heart/journey/optics.py",
        techniques=["T15.1", "T15.4"],
        related="OP05, OP17",
        use="Use a projected light cue when a real reflective surface crosses a beat. Keep its response local.",
        why="Crown, pedestal and shoreline establish scale long before the camera passes the figure.",
        shot="liberty",
    ),
    "OP17": dict(
        title="Put a city across the water",
        frames=[1462, 1558, 1643, 1689],
        labels=["Far shore", "Hudson wide", "Atrium and ribs", "Reflected shore"],
        desc="Let Liberty State Park and the Jersey skyline fall away to reveal the ferry, North Cove and the layered glass of Lower Manhattan.",
        steps=[
            "Build from the shore and surveyed heights. Remove open-water extrusions. Add parapets, crowns, roof screens, banks and piers before filling the windows.",
            "Shape the taper of One World Trade Center and the ribbed roof of the Winter Garden. Separate broad cool reflections from small groups of warm rooms.",
            "Anchor rooms to floors and bays. Use the same material weights on reflected and direct rays. Let the far bank soften into the atmosphere.",
        ],
        settings="12,233 parts on the Jersey skyline. At 48 samples per pixel, ramp the window change to 72% and the landmark change to 80% over 1536 to 1563. Hold through 1652, fade by 1681.",
        check="Watch the water below the ferry and the vertical light under the buildings. At 1643 inspect the vaulted atrium, the small white station ribs and the dark seams between floors.",
        source="film/heart/journey/harbor/HANDOFF.md",
        more="film/heart/journey/harbor/patina.hpp",
        techniques=["T15.2", "T05.1"],
        related="OP06, OP16, OP18",
        use="Separate large reflective planes before adding fine lighting. Check the view in motion at its final size.",
        why="Silhouette, groups of dark rooms and changes in the water give the river crossing a sense of distance.",
        shot="harbor",
    ),
    "OP18": dict(
        title="Carry light through the glass",
        frames=[1660, 1674, 1696, 1707, 1722, 1723],
        labels=["Glass begins", "Approach", "Focus shifts", "Rail softens", "Clear glass", "Open view"],
        desc="The sky cools one side of the petal in New York. The street warms the same tissue as Las Vegas comes through the glass.",
        steps=[
            "Match focal length and distance to preserve the width of the folded petal. Rotate the original mesh with the existing wind curve.",
            "Read four broad pools of light diagonally around the petal in linear space. Trace the bent tissue at shutter open and close. Leave veins darker than the translucent edge.",
            "Reduce the near weight while the window falls out of focus. Rebuild the lighting cache after any change to the sky, room lights or reflected surfaces.",
        ],
        settings="13 mm reference width. Trace 64 samples per pixel. Fill scale 0.775 times the shell response. Extra defocus reaches 79 px by 1712. Near weight falls by up to 58% by 1718.",
        check="Inspect the span across 1692 at speed and frame by frame. Verify that the evolving color comes from the city and the apparent width stays continuous.",
        source="film/heart/journey/fold.py",
        more="film/heart/journey/optics.py",
        techniques=["T04.1", "T05.3"],
        related="OP06, OP07, OP15",
        use="Use for a shared subject crossing different lighting environments. Match apparent width first.",
        why="Light on the petal should change as the city changes. An unchanged pink edge would make it feel pasted on.",
        shot="strip_reflection",
    ),
    "OP19": dict(
        title="Begin the turn over water",
        frames=[1712, 1776, 1845, 1925, 1998],
        labels=["Last pane", "First bank", "Hold the tower", "Turn across water", "Aerial resumes"],
        desc="Move gently to the left as the camera descends. Give the viewer a few seconds to recognize the landmarks before the larger turn.",
        steps=[
            "Read the old camera pose and velocity on both sides of the new curve. Use world position and viewing direction so the movement follows the survey.",
            "Start the first small move at 1712.5. Hold both landmark shapes through the spoken place name. Carry the larger bank over open water.",
            "Match the outgoing solve in position and velocity. Hand back to the original aerial at 83.25 s and inspect through the edit at 2004.",
        ],
        settings="At 1920 px, the tower tip moves 245.7 px over frames 1712 to 1846. Peak pan from 1846 through 1929 falls from 32.07°/s to 22.96°/s.",
        check="Track the tower tip first, then the horizon on the return to the aerial. If either accelerates abruptly, adjust the neighboring handles together.",
        source="film/heart/journey/strip/camera.py",
        more="film/heart/journey/strip/HANDOFF.md",
        techniques=["T05.2", "T05.3"],
        related="OP06, OP07, OP20",
        use="Distribute one sharp camera turn across two quieter moves. Keep the larger rotation over empty space.",
        why="A steady line of travel makes a wide skyline easier to remember.",
        shot="boulevard_fountains",
    ),
    "OP20": dict(
        title="Give the jets a falling edge",
        frames=[1740, 1818, 1890, 1912],
        labels=["Mist arrives", "Light and spray", "Lower jets", "Behind the arc"],
        desc="Carry the light a short distance past the top of each water jet, then let the droplets disappear against the lake.",
        steps=[
            "Keep pressure, timing and orientation tied to the nozzles. Trace the main jets in the full scene. Let thin spray trail the larger arcs under gravity and wind.",
            "Sample every eleventh launch index at the actual shutter times. Use the water, terrace lights, trees and buildings to limit the soft scattering term.",
            "Combine the local drift with the ungraded 1080p image after the weather treatment. Recalculate the light falling on the flower before applying the final grade.",
        ],
        settings="Soft scatter grid 640 × 360. Peak opacity factor 0.287. Fade in over 1724 to 1755, out over 1931 to 1961. Keep 83% of the direct field and diffuse 17%.",
        check="Disable spray with amount zero and compare. The jet bases should remain sharp. Watch the mist fall away unevenly without brightening the surrounding buildings.",
        source="film/heart/journey/strip/spray.py",
        more="film/heart/journey/strip/distance.py",
        techniques=["T14.1", "T14.4"],
        related="OP07, OP18, OP19",
        use="Use for mist, rain or stage light. Treat the soft scatter separately from the sharp material producing it.",
        why="Thin water catches the light briefly. A uniform white line would make the fountain look rigid.",
        shot="boulevard_fountains",
    ),
    "OP21": dict(
        title="Let the light form the words",
        frames=[3221, 3229, 3258, 3292, 3312],
        labels=["Clear center", "Ink forms", "Spoken line", "Final hold", "Light leaves"],
        desc="Set “God is love.” in the heart. The words stay still as a faint warmth travels along the letterforms.",
        steps=[
            "Start from the original moving volume without its earlier type. Reduce only local contrast under the line using a wide, softly tapered ellipse.",
            "Set the full line on one stationary baseline. Bring the warm highlight across the existing ink mask. Keep the surrounding motion visible between letters.",
            "Ease the line to ivory and hold. Release the line as one unit before the heart closes. Check the result against the narration and strings.",
        ],
        settings="Inter Display Light, 79 px. Center x 960, baseline 542, tracking 0.005 em. Re-expose 3221 through 3312. Bloom radius parameter 6.30 px. Shadow scale 0.56.",
        check="Read the line on a phone and step through the leading edge. Check for covered counters, leftover type from the earlier print or a dark rectangle behind the text.",
        source="film/heart/journey/heartlight.py",
        more="docs/studio/TYPE.md",
        techniques=["T08.2", "T11.5"],
        related="OP10, OP12",
        use="Use for one brief statement. Transfer the idea of directing focus, with type always on a steady plane.",
        why="The voice carries the emphasis. Moving only the illumination leaves the words easy to read.",
        shot="galaxy_heart",
    ),
    "OP22": dict(
        title="Give each walker a clock",
        frames=[3587, 3609, 3633, 3654, 3661],
        labels=["First greeting", "Reply", "Waiting", "Catch up", "Together"],
        desc="Make a small exchange visible through the soft lens. Let the head, hands and weight change at slightly different times.",
        steps=[
            "Start with separate route marks, stride, tempo, shoulder swing and leading foot. Apply the individual time offsets before sampling the walk.",
            "Turn the gaze before the hand. Plant the supporting shoe on the surveyed slope and use clearance only on the free step. Fit each bag on the side away from the gesture.",
            "Render the occupied and empty views at matching sample counts. Inspect the clear difference first. Then judge the action through the constant background blur.",
        ],
        settings="Shot time starts at 147 s. For a Blender frame add 3527 to get the film frame. Check 04 and 05 on the left, then 11 and 12 on the right. Keep seven door entries.",
        check="Follow one person at a time. Check the three-frame neighborhood around a plant for sliding, fingers through cloth or repeated arm swings. Then watch the whole group.",
        source="film/heart/journey/arrivals/performance.py",
        more="film/heart/journey/arrivals/HANDOFF.md",
        techniques=["T16.2", "T05.3"],
        related="OP11, OP13, OP14",
        use="Use for small groups at a shared destination. Give each person a different cause for changing pace.",
        why="Independent weight transfers are still visible when a soft lens hides faces.",
        shot="morning_arrival",
    ),
}


def refresh(book, revision, proof=False):
    if book.get('profile') != WEST or not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError('Supply the archived West design book and a pinned source revision')
    original = book.get('designs', [])
    expected = [f'OP{i:02d}' for i in range(1, 15)]
    if len(original) != 14 or [r.get('code') for r in original] != expected:
        raise ValueError('Expected the ordered West designs OP01 through OP14')

    designs = {r['code']: deepcopy(r) for r in original}
    for code, fields in UPDATES.items():
        designs.setdefault(code, dict(code=code, ids=[])).update(deepcopy(fields))
    for code, item in designs.items():
        frames = item['frames']
        if (not frames or any(type(f) is not int or f not in range(3888) for f in frames)
                or len(set(frames)) != len(frames) or len(item['labels']) != len(frames)):
            raise ValueError(f'Check frame evidence for {code}')
        if code in LESSONS:
            item['techniques'] = list(LESSONS[code])
        if not item['ids']:
            item['ids'] = list(dict.fromkeys(t[:3] for t in item['techniques']))
        item.update(film='one-petal', at=clock(frames[0]),
                    clock='Zero-based film frame at 24 fps',
                    evidence=('Unverified layout study' if proof else 'Frame from the joined master'),
                    status=('retained' if code not in UPDATES or code in
                            {'OP04','OP05','OP08','OP12','OP13'} else
                            'revised' if code in expected else 'new'))
    if sorted(designs) != [f'OP{i:02d}' for i in range(1, 23)]:
        raise ValueError('Missing or extra design')
    lessons = deepcopy(book['lessons'])
    lessons.setdefault('T08', dict(title='Place timed words at different depths over footage'))
    lessons.setdefault('T11', dict(title='Instrument rings, depth, connectors, orbits, and photo mattes'))
    book = deepcopy(book)
    book.update(
        profile=JOURNEY, lessons=lessons,
        source_revision=revision,
        edition='Journey', proof=proof,
        title='One Petal | Journey | Design records',
        display_clock="MM:SS.FF. The last two digits count frames, from 00 to 23.",
        use=('Frame numbers start at zero at 24 fps. Frames 0 through 665 include the opening macro, temple and departure. '
             'Preserve the West baseline and its original edit boundaries. '
             'OP15 through OP22 identify Journey additions. Each record points to its source and review criteria.'),
        designs=[designs[f'OP{i:02d}'] for i in range(1, 23)],
    )
    return book


if __name__ == '__main__':
    ap = ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('output', type=Path)
    ap.add_argument('revision')
    ap.add_argument('--proof', action='store_true', help='Label an unjoined study')
    args = ap.parse_args()
    new = refresh(json.loads(args.source.read_text()), args.revision, args.proof)
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(new, f, ensure_ascii=False, indent=2)
        f.write('\n')
