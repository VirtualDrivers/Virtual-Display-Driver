"""Recognize only the tested FL default theme, 100% scaling. Fail closed."""
import zlib

from engine import Stopped

# Green channel of a vertical strip down the middle of a default FL control.
FADERS = ((236,201,204,217,232,245,255,255,236,226,217,64,148,187,178,113,92,96,118,138,159,179,205),
          (179,148,152,163,175,186,202,216,179,170,162,47,109,136,128,72,54,58,76,94,112,129,152))
STEPS = ((124,104,104,34,67,109,99,97,96,93,92,89,87,84,81,81,57),
         (117,98,96,27,60,100,91,90,88,87,85,83,80,78,74,75,50))


def locate(png, size, xy, fader):
    # Input is produced in-process by win32.png, RGB/no filter/one IDAT.
    width,height = size
    stride = width*3+1
    if png[37:41] != b'IDAT':
        raise Stopped('截图编码异常')
    raw = zlib.decompress(png[41:-16])
    if len(raw) != stride*height:
        raise Stopped('截图尺寸异常')
    x,y = xy
    refs = FADERS if fader else STEPS
    above = 11 if fader else 7
    def matches(col, row):
        if col<0 or col>=width or row<above or row+len(refs[0])-above>height:
            return False
        i = (row-above)*stride + col*3+2
        line = raw[i:i+stride*len(refs[0]):stride]
        for ref in refs:
            scale = max(line)/max(ref)
            if not .91<=scale<=1.08 and not (not fader and 1.74<=scale<=2.12):
                continue
            if max(abs(v-r*scale) for v,r in zip(line,ref)) <= 13:
                return True
        return False
    for dy in (0,1,-1,2,-2,3,-3,4,-4,5,-5):
        if all(matches(x+d,y+dy) for d in (-1,0,1)):
            return (x,y+dy)
    raise Stopped('未匹配到默认外观的控件，请在 100% 缩放下点按控件中心')
