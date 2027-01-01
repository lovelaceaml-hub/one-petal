"""Finish the flight over the two West renders, leaving the old route available."""
import cv2
from heart import invitation, route

NEAR_FOCUS = (1692, 1715, 68.)
THROUGH = (1697, 1718, .55)
EVENING = (1937, 1974)


def match_twilight(i, picture):
    """Restore the approach's masked sky grade as the lake leaves the frame."""
    mix = route.smooth(i, *EVENING)
    if mix == 0:
        return picture
    graded = invitation.twilight(picture, i, route.WD/'flight/tissue')
    if mix == 1:
        return graded
    return cv2.addWeighted(picture, 1-mix, graded, mix, 0)


def window(i, near, far):
    # The frame is still in focus when the city first appears. Move
    # focus to the far city before the rails grow large enough to obscure
    # the fountains. Keep the near colour and its coverage paired.
    radius = NEAR_FOCUS[2]*route.smooth(i,*NEAR_FOCUS[:2])
    transmission = THROUGH[2]*route.smooth(i,*THROUGH[:2])
    return route.glass(i,near,far,extra_radius=radius,transmission=transmission)


def frame(i):
    if not 1464<=i<2004:
        raise ValueError('Outside the West city pass')
    if 1692<i<1722:
        near=route.plate('port/prints',i,True)
        far=route.plate('boulevard',i)
        return route.grade(route.tissue(i,window(i,near,far)),i)
    return match_twilight(i, route.frame(i))


def travel(a,b):
    if not 1464<=a<=b<=2004:
        raise ValueError('Outside the West city pass')
    try:
        for i in range(a,b):
            yield i, frame(i)
    finally:
        route.clear()
