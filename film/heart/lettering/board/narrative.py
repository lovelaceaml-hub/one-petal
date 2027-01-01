"""The film's visual outline, action notes and evidence clocks. Keep stage names impersonal."""

CHAPTERS = [
    ('One petal', 0, 630),
    ('Mountains to seas', 630, 1278),
    ('East to West', 1278, 1764),
    ('Las Vegas', 1764, 2137),
    ('One open door', 2137, 2520),
    ('Earth to the heart', 2520, 3402),
    ('Come and see', 3402, 3888),
]
OVERVIEW = [
    ('scale', 277, 'A cell becomes a flower. A breeze carries one petal past the temple.'),
    ('OP26', 661, 'A line in the stone becomes sand, iron and a path across the sea.'),
    ('harbor', 1450, 'The torch gives way to the spire. Another city appears in the glass.'),
    ('strip', 1849, 'Follow the tower down to the lake, then rise over the desert grid.'),
    ('arrival', 2299, 'The road ends at a lit window. A moving picture waits inside.'),
    ('earth', 3258, 'The city shrinks to a speck. A heart gathers out of starlight.'),
    ('flower', 3733, 'The blossom takes shape again. People arrive as it falls into place.'),
]
# Action spread = title, active chapter, intention, two rows of three clocks,
# row labels, three captions per row, practical instruction, OP codes.
BRIDGES = {
    'origin': (
        'When the scale becomes clear',
        1,
        'Let viewers discover what the first texture belongs to before the petal is named.',
        ([80, 157, 221], 'A single cell', ('Light separates', 'A surface folds', 'One pale plane')),
        (
            [261, 282, 298],
            'A flower takes shape',
            ('An edge appears', 'A petal lifts', 'The branch recedes'),
        ),
        'Hold the same pink through the change in scale. Listen for the voice as the edge pulls free. Keep the little measurement rule legible.',
        ['OP01', 'OP02', 'OP24'],
    ),
    'temple': (
        'Give the temple a moment',
        1,
        'The building tells us where the journey begins. Give the spoken place name its own time.',
        (
            [310, 333, 362],
            'Out of the tree',
            ('One loose edge', 'Through the blossom', 'Glass comes into view'),
        ),
        (
            [395, 410, 455],
            'New Jerusalem Pangyo Temple',
            ('Entrance and sign', 'The voice names it', 'Start to lift'),
        ),
        'Let the camera carry the eye from the branch to the doorway. Keep the sign and the original location line clear. Let the voice continue over the open view without another title.',
        ['OP02', 'OP15'],
    ),
    'stone': (
        'The ground changes under us',
        2,
        'Make distance disappear in a shared texture. Give the petal one uninterrupted path across two countries.',
        (
            [704, 729, 758],
            'The wall',
            ('Enter the tower', 'Turn toward the path', 'Fill the frame with brick'),
        ),
        ([774, 795, 834], 'The desert', ('Follow the grain', 'Find the petal', 'Read the peaks')),
        'Match the direction and speed of the stone as it fills the frame. Keep the change of material away from the spoken cue so the new place has room to emerge.',
        ['OP03', 'OP26'],
    ),
    'iron': (
        'Let the last peak point upward',
        2,
        'The screen fills with stone before the steel appears. Read the point of one silhouette in the next.',
        ([887, 940, 962], 'Giza', ('Close on the face', 'Stone fills the screen', 'Exit at the edge')),
        (
            [981, 1028, 1060],
            'Paris',
            ('Find the skyline', 'Keep the iron in front', 'See through the arch'),
        ),
        'Keep the sun on a consistent side of the petal. Avoid a second fade around the tower. Use the edge of the first structure to hand the viewer to the next.',
        ['OP04'],
    ),
    'river': (
        'Let one stretch of water become another',
        2,
        'The ironwork gives way to a ribbon of river. Hold the texture through the turn toward the open sea.',
        (
            [1074, 1086, 1152],
            'Through the arch',
            ('Aim below the deck', 'Pass between the beams', 'Find the river'),
        ),
        (
            [1194, 1233, 1258],
            'Out to the horizon',
            ('Let the ripples fill the frame', 'Reveal open water', 'Catch the bright edge'),
        ),
        'Follow the surface as the lens pitches up. At the word “seas” the water must already read as ocean. Follow the reflected light across the waves.',
        ['OP05', 'OP29'],
    ),
    'harbor': (
        'Let the strings carry the crossing',
        3,
        'After the sea, put the words aside. The torch and the petal can tell us where we are.',
        (
            [1312, 1353, 1415],
            'At water level',
            ('Skyline in the haze', 'Island takes shape', 'Find the pedestal'),
        ),
        (
            [1462, 1490, 1556],
            'Liberty Island to Manhattan',
            ('Torch and strings', 'Cross the shoreline', 'Follow the ferry lights'),
        ),
        'Hold the approach through the musical rise. Let the statue leave on the left while the shore draws the eye to the right. Delay the next word until the spire is clear.',
        ['OP16', 'OP17', 'OP30'],
    ),
    'glass': (
        'Two cities share one window',
        3,
        'Let the eye cross the country without losing the pink edge in front of the glass.',
        (
            [1645, 1663, 1680],
            'New York',
            ('Pass the spire', 'The corner advances', 'Find the reflection'),
        ),
        (
            [1695, 1718, 1758],
            'Las Vegas',
            ('Water inside the glass', 'The rail dissolves', 'The tower takes the lead'),
        ),
        'The shared caption starts at 1:07.805. Listen for “west” at 1:10.893. The two city views overlap on frames 1660 through 1723. Keep the background reflection and the petal on different planes.',
        ['OP18', 'OP30', 'OP31'],
    ),
    'water': (
        'Stay for the falling water',
        4,
        'The Strip needs time to feel like a place. Follow the jets down before looking over the roofs.',
        (
            [1860, 1899, 1912],
            'The turn',
            ('Trace the lake', 'Look past the roofline', 'Follow the jets'),
        ),
        ([1955, 2018, 2086], 'The climb', ('Clear the roof', 'Join the aerial', 'Find a road home')),
        'Give the skyline a moment to settle after the turn. Keep the fountain spray on the water side of the building. Match horizon and speed when the city gives way to the wide flight.',
        ['OP19', 'OP20'],
    ),
    'screen': (
        'What is playing in the window?',
        5,
        'A changing picture inside the church catches the eye before the invitation. Keep the side window quiet.',
        (
            [2216, 2238, 2262],
            'From the road',
            ('The roof appears', 'The petal clears', 'Find the centre pane'),
        ),
        (
            [2299, 2358, 2450],
            'Inside the room',
            ('Screen changes', 'Invitation begins', 'Return to the picture'),
        ),
        'The television carries ten silent seconds of church exteriors from We Do. Compare frames 2232 through 2471 with the source. Leave the moving image inside its frame and keep the side pane bare.',
        ['OP08', 'T07.1'],
    ),
    'lift': (
        'From one roof to the whole Earth',
        5,
        'The same doorway that brought us close now lets the view pull away.',
        (
            [2450, 2484, 2515],
            'Above the roof',
            ('Last view through glass', 'Begin to rise', 'Neighbourhood below'),
        ),
        (
            [2550, 2603, 2640],
            'Above the city',
            ('Street lights recede', 'The bright rim curves', 'The globe shrinks'),
        ),
        'Keep the evening invitation steady through its last readable frame. Let the roof, the street grid and the globe become successively smaller shapes. Follow the camera outward with the next line.',
        ['OP08', 'OP09'],
    ),
    'turn': (
        'Follow the first spiral arm',
        6,
        'The camera should glide far enough for the first spiral arm to resolve before the personal line.',
        (
            [2782, 2850, 2890],
            'Through the field',
            ('Streaks pass', 'Dust gains colour', 'A bright curve appears'),
        ),
        (
            [2930, 2980, 3015],
            'Into the spiral',
            ('Centre enters from the right', 'Camera settles', 'Hold one point of light'),
        ),
        'Follow the first curve across frames 2895 through 3036. A bright centre entering from the right should arrive smoothly, without a second zoom or sudden reverse.',
        ['OP09', 'OP36'],
    ),
    'heart': (
        'Leave room for the heart',
        6,
        'Let the words “God is love.” settle inside the shape they name. A quiet hold closes the thought.',
        (
            [3044, 3140, 3208],
            'From the spiral',
            ('The spiral recedes', 'A web gathers', 'Hold the wide field'),
        ),
        (
            [3258, 3333, 3415],
            'The last light',
            ('Read the phrase', 'Keep the outline', 'Return to one point'),
        ),
        'The heart uses the existing light pass on frames 3221 through 3312. Let the bright letters clear while the pink outline is still visible. The last point of light leads back into the flower.',
        ['OP10', 'OP21', 'OP36'],
    ),
    'flower': (
        'A familiar entrance in daylight',
        7,
        'The small light becomes the centre of a flower. A full parking lot and a familiar roof drift into view behind it.',
        ([3415, 3448, 3500], 'Open the flower', ('Point of light', 'First stamens', 'A complete bloom')),
        (
            [3536, 3572, 3617],
            'Back in daylight',
            ('Hold the shape', 'Reveal the entrance', 'Begin the descent'),
        ),
        'Follow the flower from its centre to its outline. Preserve the existing soft background throughout the return. The changing light should reveal the church without a change of focus.',
        ['OP10', 'OP14', 'OP22'],
    ),
    'gestures': (
        'Two greetings at the door',
        7,
        'A glance comes first. People respond at different times while the blossom remains the sharpest object.',
        (
            [3587, 3609, 3633],
            'Begin on the left',
            ('A palm opens', 'A passerby answers', 'One person waits'),
        ),
        (
            [3654, 3661, 3718],
            'Then watch the right',
            ('A second reply', 'Turn toward the porch', 'The bloom moves away'),
        ),
        'Watch each pair separately and then together. Check how hands, bag and hem settle after the turn. Keep the same soft lens on the parked cars and the people from the first daylight frame.',
        ['OP11', 'OP13', 'OP22'],
    ),
    'invitation': (
        'End with the flower',
        7,
        'The invitation is spoken softly. Keep the information clean and let the last image belong to the blossom.',
        (
            [3680, 3718, 3731],
            'First contact',
            ('Hold the verse', 'Approach the ledge', 'The shadow meets the flower'),
        ),
        (
            [3780, 3826, 3887],
            'Come and see',
            ('Read the details', 'Hear the invitation', 'Let the frame fall quiet'),
        ),
        'The lower left belongs to the invitation. Give it steady contrast while the flower settles at the right. Let the words clear before the last frame. Check the final pause with the music.',
        ['OP12', 'OP14', 'OP22'],
    ),
}
SEQUENCE = [
    'scale',
    'origin',
    'OP24',
    'temple',
    'wind',
    'OP26',
    'stone',
    'giza',
    'iron',
    'paris',
    'river',
    'OP29',
    'harbor',
    'OP30',
    'glass',
    'OP31',
    'strip',
    'water',
    'arrival',
    'screen',
    'lift',
    'earth',
    'stars',
    'turn',
    'OP36',
    'heart',
    'flower',
    'gestures',
    'invitation',
]

CHAPTER_FRAMES = (
    (37, 277, 410),
    (661, 838, 1029),
    (1450, 1631, 1713),
    (1849, 1899, 2086),
    (2216, 2299, 2515),
    (2605, 3015, 3258),
    (3500, 3617, 3733),
)
CHAPTER_ACTIONS = (
    ('First light', 'The flower', 'Pangyo'),
    ('The ridge', 'Giza', 'Paris'),
    ('Liberty Island', 'Manhattan', 'Pass the glass'),
    ('The Strip', 'The lake', 'Climb'),
    ('Arrive', 'The screen', 'Rise'),
    ('Earth', 'The spiral', 'The heart'),
    ('Bloom', 'Descend', 'Settle'),
)


# The paired cities occupy one pause on a single line of narration.
PAUSES = {'OP24': '01', 'OP26': '02', 'OP29': '03', 'OP30': '04a', 'OP31': '04b', 'OP36': '05'}
WORDS = {
    'OP24': 'ONE PETAL',
    'OP26': 'MOUNTAINS',
    'OP29': 'SEAS',
    'OP30': 'EAST',
    'OP31': 'WEST',
    'OP36': 'YOU',
}
EYES = {
    'OP24': 'Watch the blossom uncover the title. The bud still crosses the N as the branch falls away.',
    'OP26': 'Follow the ridge uphill. The near leaves cut into the letters before the M slips left.',
    'OP29': 'Read along the horizon. Watch the waves take the feet of the letters. Find the petal below.',
    'OP30': 'Find the spire between A and S. Let the petal take your eye from the E toward the spire.',
    'OP31': 'Follow the petal through the window. Look for the tower through the S and the Sphere near the T.',
    'OP36': 'Find the spiral inside the O. Keep looking there as the outer letters dissolve into the stars.',
}
QUIET = {
    'scale': ([19, 37, 63], ['First light', 'A grain of colour', 'A surface forms'], ['OP01']),
    'wind': ([492, 520, 546], ['Leave the roof', 'The bank', 'Into the hills'], ['OP02', 'OP15']),
    'giza': ([806, 838, 880], ['Sand', 'The pyramids', 'Approach'], ['OP03', 'OP04']),
    'paris': (
        [986, 1029, 1065],
        ['The skyline', 'The Eiffel Tower', 'Under the deck'],
        ['OP04', 'OP05'],
    ),
    'strip': ([1806, 1849, 1886], ['The tower', 'The Strip', 'Turn to water'], ['OP19', 'OP20']),
    'arrival': ([2151, 2193, 2220], ['Leave the city', 'The church road', 'The entrance'], ['OP08']),
    'earth': ([2569, 2605, 2640], ['Street lights', 'Earth at night', 'Pull away'], ['OP09']),
    'stars': ([2756, 2781, 2819], ['Still sky', 'Through the stars', 'First colour'], ['OP09']),
}
REFERENCE = {
    'OP24': (
        'T08.3',
        '3.34 s',
        'The outline of a face cuts into the large letters. Here the blossom does the same work.',
    ),
    'OP26': (
        'T17.1',
        '5.75 s',
        'A statue covers part of the lettering. A green ridge serves the same purpose on the flight above the wall.',
    ),
    'OP29': (
        'T17.1',
        '7:04',
        'A side view shows what lies in front of the title. Use that separation to let the sea hide the lower strokes.',
    ),
    'OP30': (
        'T08.3',
        '4.42 s',
        'The face divides a large word. Use the spire for the first interruption and the moving petal for the second.',
    ),
    'OP31': (
        'T17.2',
        '9:52',
        'The glass affects only the view behind it. Let the edge of the pane carry the change of place.',
    ),
    'OP36': (
        'T19.1',
        '26.5 s',
        'Large lettering frames a smaller word during the pullback. Here the O frames a moving point of light.',
    ),
}
