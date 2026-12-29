"""Mix the lettering in the original 10-bit Rec.709 picture.

The compositor renders display-referred BGR. Convert its *change* back to
video range. Untouched samples, including chroma, never make a colour-space
round trip. Coordinates are left-sited horizontally and centred vertically.
"""
import cv2
import numpy as np

HEIGHT, WIDTH = 1080, 1920
# ITU-R BT.709 nonconstant luminance. B, G, R in full range, output in
# ten-bit limited range codes, before adding the offsets of the source.
_Y = np.array([.0722, .7152, .2126])
_M = np.array([876 * _Y, 448 * (np.array([1, 0, 0]) - _Y) / (1 - _Y[0]),
               448 * (np.array([0, 0, 1]) - _Y) / (1 - _Y[2])], np.float32)
_DATATYPES = {'u8': np.uint8, 'f32': np.float32, 'u16': np.uint16}
X_TAPS = np.array([.25, .5, .25], np.float32)
Y_TAPS = np.array([.5, .5], np.float32)


def read_rgb(frame, mode):
    # Same colour matrix and upsampler as recut.picture.Reader.
    data = frame.reformat(format='bgr48le', src_colorspace='ITU709',
                          interpolation='BICUBIC').to_ndarray()
    if mode == 'u8':
        return cv2.convertScaleAbs(data, alpha=1 / 257.)
    if mode == 'f32':
        return np.multiply(data, np.float32(1 / 257.), dtype=np.float32)
    if mode == 'u16':
        return data
    raise ValueError('Unsupported input format')


def changed(original, result, mode):
    """Return a signed full-scale BGR delta, without aliasing the renderer."""
    if not isinstance(result, np.ndarray) or result.shape != original.shape:
        raise ValueError('Expected a BGR image with the input dimensions')
    if original.dtype != _DATATYPES[mode]:
        raise ValueError('Wrong compositor input precision')
    supported = (np.uint16, np.float32) if mode == 'u16' else (np.uint8, np.float32)
    if result.dtype not in supported:
        raise ValueError('Unexpected compositor output precision')
    upper = 65535 if mode == 'u16' else 255
    if result.dtype == np.float32:
        # Permit rounding noise near black and white, never a NaN.
        ok, _ = cv2.checkRange(result, minVal=-.002, maxVal=upper + .002)
        if not ok:
            raise ValueError('Non-finite or out of range compositor output')
    delta = cv2.subtract(result, original, dtype=cv2.CV_32F)
    delta *= np.float32(1 / upper)
    return delta


def _add(plane, delta, upper):
    """Clamp edits to legal range, keeping any existing extended codes."""
    y = np.rint(delta).astype(np.int16)
    before = plane.view(np.int16)
    y += before
    np.maximum(y, np.minimum(before, 64), out=y)
    np.minimum(y, np.maximum(before, upper), out=y)
    count = int(np.count_nonzero(y != before))
    plane[:] = y
    return count


def mix(native, delta):
    """Modify the writable native YUV image. Return the changed sample counts."""
    h, w, depth = delta.shape
    if (h % 2 or w % 2 or depth != 3 or delta.dtype != np.float32 or
            native.dtype != np.uint16 or native.shape != (h * 3 // 2, w) or
            not native.flags.c_contiguous):
        raise ValueError('Expected planar 10-bit 4:2:0 and full-frame float32 delta')
    # Mask out tiny GPU rounding errors for box detection only. Convolution
    # requires one neighbour at the left and right, so pad to even pixels.
    mask = cv2.inRange(delta, (-1.e-5,)*3, (1.e-5,)*3)
    x, y, sx, sy = cv2.boundingRect(cv2.bitwise_not(mask))
    if not sx or not sy:
        return (0, 0, 0)
    x0, x1 = max(0, (x - 1) & ~1), min(w, (x + sx + 2) & ~1)
    y0, y1 = y & ~1, (y + sy + 1) & ~1
    roi = np.s_[y0:y1, x0:x1]
    sub = np.s_[y0//2:y1//2, x0//2:x1//2]
    converted = cv2.transform(delta[roi], _M)
    dy, dcb, dcr = cv2.split(converted)
    counts = [_add(native[:h][roi], dy, 940)]
    chroma = native[h:].reshape(2, h // 2, w // 2)
    for plane, d in zip(chroma, (dcb, dcr)):
        samples = cv2.sepFilter2D(d, -1, X_TAPS, Y_TAPS, anchor=(1, 0),
                                  borderType=cv2.BORDER_REPLICATE)
        counts.append(_add(plane[sub], samples[::2, ::2], 960))
    return tuple(counts)


def print_frame(frame, i, compositor=None, mode='u8'):
    if (frame.format.name != 'yuv420p10le' or frame.width != WIDTH or
            frame.height != HEIGHT or frame.colorspace != 1 or frame.color_range != 1):
        raise ValueError('Wrong picture format or colour tags')
    native = np.require(frame.to_ndarray(), requirements=('C', 'W'))
    if compositor is None:
        return native, (0, 0, 0)
    base = read_rgb(frame, mode)
    result = compositor(i, base.copy())
    if result is None:
        return native, (0, 0, 0)
    return native, mix(native, changed(base, result, mode))
