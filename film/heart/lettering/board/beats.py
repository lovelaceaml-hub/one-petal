"""Scene and type direction for the two illustrated tabs."""

# Story material stays independent of the lettering recipe.
SHOTS = {
    'scale': (
        'A world smaller than a petal',
        'Let the first sound arrive in a field of colour. There is time to wonder how small this place is.',
        'Start on a soft red point. Let one edge sharpen, then widen the view until the surface breaks into many small facets.',
        'Let “Love made this” reach us through the voice alone. Follow the grain past the small measurement mark as the picture sharpens.',
    ),
    'OP24': (
        'One petal lifts',
        'The journey begins when a single petal separates from the blossom.',
        'Pull away from the pale surface. Find the yellow centre and let a pink edge pull free. Leave the branch behind in the same movement.',
        'Look for the loose petal as soon as the flower fills the screen. Allow one breath between the lift and the view of the temple.',
    ),
    'wind': (
        'The wind carries the camera',
        'The climb turns one small garden into a landscape.',
        'Leave the temple above the roofline and follow the tilt of the horizon. Let the trees go soft as the breeze carries us into the cloud.',
        'Listen for “Love travels far” as the roofs fall away. The pale cloud and the rising lens carry the line into the next view.',
    ),
    'OP26': (
        'Over the Great Wall',
        'For a moment the path of the petal and the curve of the wall are almost the same.',
        'Find the watchtower high on the right. Let the eye follow the wall down the ridge toward the approaching camera. Begin to look at the paving.',
        'Leave enough time to recognise the tower before the turn. The next view needs the direction and speed of the last few bricks.',
    ),
    'giza': (
        'The pyramids come into view',
        'Once the brick path turns to sand, the first clear shape should be a peak.',
        'Lift out of the texture and let the nearest pyramid grow. Keep the petal drifting through the warm, open space between the peaks.',
        'Listen for “deserts” over the open sand. Follow one edge of the peak until the stone closes over the view.',
    ),
    'paris': (
        'Through the Eiffel Tower',
        'A second pointed silhouette completes the change from Giza to Paris.',
        'Enter with the sun to the left and the tower ahead. Pass close to the lattice, drop under the deck and look for the river.',
        'Hear “cities” as the tower comes close. Keep the opening beneath the deck clear so the eye follows the flight down to the water.',
    ),
    'OP29': (
        'From the Seine to open sea',
        'Give the ocean time to feel immense before the island appears.',
        'Stay with the line of the water as the lens rises. Keep the low sun and its reflection on the same side of the frame. Let the petal drift lower.',
        'By the time the voice reaches “seas” the riverbanks should be gone. Listen through the quiet approach to Liberty Island.',
    ),
    'OP30': (
        'Into Lower Manhattan',
        'The last light over the harbour deepens to blue as the first city fills the frame.',
        'Approach the spire from the water. Let the petal pass the lit windows while the building on the right grows large enough to reflect another place.',
        'Hold on the sound of “east”. The next view should begin inside the glass while a little blue still remains.',
    ),
    'OP31': (
        'A new city in the window',
        'A reflection brings the gold of Las Vegas into the blue of Manhattan.',
        'Approach the glass along the same path. Watch for the bright curve of the lake, then move past the last dark window bar and into open air.',
        'Keep the petal near the surface of the pane. The first clear view of the Strip should arrive with “west”.',
    ),
    'strip': (
        'Time on the Strip',
        'Stay beside the lake long enough to see the tower, the moving water and the avenue in a single glance.',
        'Bank slowly. Follow the lit shoreline through the frame. Hold the turn until the nearest jets begin to rise. Let the view open across the roofs.',
        'Listen as the voice names Las Vegas. The balloon, tower and lake should identify the place before the fountain turn.',
    ),
    'arrival': (
        'A light above the entrance',
        'After the bright avenue, a porch light can carry the whole picture.',
        'Follow the road out of the city. Bring the roofline up across the sky. Let the petal lead the eye toward the centre window as the building comes close.',
        'Let “one open door” land on the approach. Watch the light inside the centre window until the film on the monitor begins to change.',
    ),
    'earth': (
        'The city seen from space',
        'The journey turns outward. A street grid becomes a point on the night side of the Earth.',
        'Keep the same direction of travel as the camera climbs. Follow the city lights around the curve of the planet and hold the rim against the black.',
        'Listen for “earth” as the bright rim comes clear. Keep the measurement visible when the globe begins to shrink.',
    ),
    'stars': (
        'Through the star field',
        'The rhythm changes as the distances grow. The next turn needs one steady point to aim for.',
        'Start in the dark. Let stars gather into thin tracks at the edges of the view. Hold the centre long enough for a blue haze to give the next spiral away.',
        'Let the first acceleration follow “every star”. Keep the centre still enough for the distant haze to resolve into a spiral.',
    ),
    'OP36': (
        'One person in the whole sky',
        'The voice brings a thought about the whole Earth back to the person listening.',
        'Follow the centre of the spiral from the right. Ease into its turn. Let the arms recede and hold on the growing darkness around the bright core.',
        'Listen past the last syllable of “too”. Keep the pause clear until the stars begin drawing the heart.',
    ),
}

# Each line describes a direction change or an edit that the picture labels leave out.
TRANSITIONS = {
    'origin': (
        'Move from one point of light into the folds of the surface. Let its repeating pattern become familiar before the frame opens.',
        'Keep the shade of pink continuous as the texture becomes the edge of the flower. Look for the first gap between the petal and the branch.',
    ),
    'temple': (
        'Leave the branch in the foreground as the glass facade appears behind it. The petal crosses the open space between them.',
        'Wait for the entrance to settle before the voice names the temple. Start climbing on the first change in the roof angle.',
    ),
    'stone': (
        'Follow the wall until the path runs almost straight through the picture. Tilt down until no sky remains beside the paving.',
        'Carry the motion across the cut to the sand. Let its finer texture register, then pitch up far enough to find the first pyramid.',
    ),
    'iron': (
        'Move close enough for the blocks to lose their familiar outline. Let the last sloping edge sweep across the lens.',
        'Keep the petal on its course as the distant tower appears. Aim for the opening below the deck so the steel passes close on both sides.',
    ),
    'river': (
        'Move under the deck and follow the river down the middle of the frame. Let the banks slip away while the water still has a direction.',
        'Keep the ripples moving as the lens turns up. Give the bright reflection a moment to settle before revealing the far horizon.',
    ),
    'harbor': (
        'Scan the haze above the water until the island separates from the skyline. Hold the low angle long enough for the pedestal to gain height.',
        'Let the torch meet the rising strings. Carry the eye past the island toward the lights on the shore and the ferry crossing the dark water.',
    ),
    'glass': (
        'Stay with the petal as the office corner moves across the spire. Look into the glass for the first patch of warmer colour.',
        'Carry the curve of the lake through the reflection. Wait for the last bar to slide past before opening the view across the Strip.',
    ),
    'water': (
        'Let the jets rise above the dark lake while the camera turns. Stay close enough to see the first water fall.',
        'Release the shoreline and cross the roof. Keep the horizon moving at one speed as the city grid comes into view.',
    ),
    'screen': (
        'Bring the camera toward the entrance at window height. Let the petal leave the central pane before asking the eye to settle there.',
        'Watch the television change from one church exterior to another. Keep the room still enough for the small movement to register.',
    ),
    'lift': (
        'Begin with the room still visible. Let the porch rise into the foreground and carry the camera over the roof.',
        'Keep one bright cluster of streets in sight as the city falls away. Use that light to find the curved night side of the Earth.',
    ),
    'turn': (
        'Watch the tracks at the edge shorten into points. Let the first coloured dust collect into a curve on the right.',
        'Ease the bright centre toward the middle. Give the arms time to turn around it before the next line begins.',
    ),
    'heart': (
        'Move away from the spiral until separate points of light read as a web. Hold the wide field as its two upper curves gather.',
        'Let the voice finish the sentence inside the heart. Follow the narrowing outline down to the central light that becomes the next flower.',
    ),
    'flower': (
        'Match the last point of light to the centre of the flower. Move back far enough to show its whole outline before it starts to fall.',
        'Bring up the daylight behind the blossom. The roof and full parking lot remain soft as the flower moves down across them.',
    ),
    'gestures': (
        'Watch the coral sleeve at the left. The first hand opens before the second person answers. Begin to look right as the left pair continues.',
        'One visitor slows and looks back. The companion catches up. Let the two turn toward the porch at slightly different times.',
    ),
    'invitation': (
        'Let the verse finish while the bloom is still moving. Watch the shadow draw close under the petals as they meet the ledge.',
        'Keep the entrance soft while the invitation is on screen. Let the last words disappear and hold the blossom for the end of the music.',
    ),
}

# Why the word is here, three concrete steps, the listening check and a reuse idea.
DESIGNS = {
    'OP24': (
        'Let the audience meet the flower before the title. The bud stays in front as the flower opens a space for the name.',
        (
            'Take the veins from the petal at frame 260. Set the words on one line and let the colour of the sky enter the pale strokes.',
            'Track the branch. As the letters recede, ease their tilt toward level. Keep the blossom, bud and loose petal in front.',
            'Hold a clear reading between frames 286 and 314. Let the last twig slip below the words before the temple appears.',
        ),
        'Can the eye pick up the loose petal without searching for it? Watch through the first glimpse of the temple.',
        'For another opening, reveal the subject first and let its movement uncover the title.',
    ),
    'OP26': (
        'The Great Wall gives the word its scale. The path curves past it long before the camera reaches the stone.',
        (
            'Take the trees from the left slope at frame 661. Keep the wall and petal out of the crop.',
            'Project the word and forest through the same four corners. Match the rising line between snow and the green crest.',
            'Let the leaves hide the lower strokes. As the camera climbs, allow the first letter to leave the frame.',
        ),
        'Watch the tree line for a jump as the camera passes. Give the last bricks and the first sand time on their own.',
        'Try a roofline or a line of trees as a moving edge in another landscape.',
    ),
    'OP29': (
        'The word belongs to the open water. The river has to leave the screen first.',
        (
            'Let the banks disappear. Trace the moving horizon across the frame and match its slight tilt.',
            'Sample the live water below the horizon. Turn it upward into the letters so each ripple travels through the strokes.',
            'After frame 1271 lower the word into the water. Break the reflection along the waves and keep the petal above both layers.',
        ),
        'Play the river and sea as one movement. The voice says “seas” once. There should already be open water beneath it.',
        'For a wet street, find the boundary of the puddle before drawing the reflection.',
    ),
    'OP30': (
        'The first half of the city crossing belongs to the blue space above Manhattan.',
        (
            'Track the spire from roof to tip. Use its changing height to scale the word and keep the gap between A and S on that line.',
            'Lift the windows below the letters into the lower strokes. Keep the roofs and the loose pink petal in front.',
            'Show the foot of the E above a roof before the petal crosses. Let the word soften as the camera nears the glass.',
        ),
        'Start with the whole city line. The building should carry the eye to the next word without a fresh camera move.',
        'Carry a short phrase across two views by keeping one moving subject between them.',
    ),
    'OP31': (
        'The second half of the same sentence arrives with warmer light on the other side of the glass.',
        (
            'Use the same pane for the change of city. Apply the window mask once so each rail crosses the light only once.',
            'Track the wheel and scale the word with the tower. Bring the new city’s warmer windows into the strokes.',
            'Let the tower cross the S and the Sphere meet the T. Clear the letters before the fountains take over.',
        ),
        'Listen for “west” at 1:10.893. The view should open as the word arrives. Stay with the avenue when the voice names Las Vegas.',
        'Use a train window or a doorway to pass a thought from one location to another.',
    ),
    'OP36': (
        'After the Earth and the stars, one word brings the thought back to the listener.',
        (
            'Take the pinpoints from frame 2745 and a strip of the outer spiral from frame 2910. Leave out the scale and glare.',
            'Keep the nucleus in the opening of the O. Let the letters shrink with the spiral as points of light cross the strokes.',
            'Dissolve Y and U first. Keep the scale clear. Let the remaining light form a heart around “God is love.”',
        ),
        'Play the last part of the sentence with sound. Let the pause after “too” be long enough to notice the change in scale.',
        'At the end of a wide view, use one spoken word to bring attention back to a person.',
    ),
}
