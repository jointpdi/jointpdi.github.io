"""Draw the three normal-curve figures for Module 6 as SVG (replacing Adobe Stock images).

Usage: python3 -I curves.py <out_dir>
"""
import math
import os
import sys

out = sys.argv[1]
os.makedirs(out, exist_ok=True)

W, H = 680, 320
X0, X1 = 60, 620          # x range of the plot (pixels) for z in [-3.5, 3.5]
BASE, TOP = 250, 50       # baseline and peak height
ZMAX = 3.5
INK = '#333333'
BLUE = '#1b5eab'
LIGHT = '#d7e4f5'
MID = '#a9c4ea'
FONT = 'font-family="Inter Tight, Helvetica, Arial, sans-serif"'


def px(z):
    return X0 + (z + ZMAX) / (2 * ZMAX) * (X1 - X0)


def py(z):
    return BASE - (BASE - TOP) * math.exp(-z * z / 2)


def curve_points(a=-ZMAX, b=ZMAX, n=200):
    return [(px(a + (b - a) * i / n), py(a + (b - a) * i / n)) for i in range(n + 1)]


def area(a, b, fill):
    pts = curve_points(a, b)
    d = f'M{px(a):.1f},{BASE} ' + ' '.join(f'L{x:.1f},{y:.1f}' for x, y in pts) + f' L{px(b):.1f},{BASE} Z'
    return f'<path d="{d}" fill="{fill}"/>'


def outline():
    pts = curve_points()
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-width="3"/>'


def axis(ticks=True):
    s = f'<line x1="{X0 - 10}" y1="{BASE}" x2="{X1 + 10}" y2="{BASE}" stroke="{INK}" stroke-width="1.5"/>'
    if ticks:
        for z in range(-3, 4):
            lab = 'mean' if z == 0 else (f'{z:+d} SD')
            s += f'<line x1="{px(z):.1f}" y1="{BASE}" x2="{px(z):.1f}" y2="{BASE + 6}" stroke="{INK}"/>'
            s += f'<text x="{px(z):.1f}" y="{BASE + 24}" text-anchor="middle" font-size="14" fill="#555" {FONT}>{lab}</text>'
    return s


def vline(z, dash=True, color=INK, top=None):
    y = py(z) if top is None else top
    da = ' stroke-dasharray="5,4"' if dash else ''
    return f'<line x1="{px(z):.1f}" y1="{BASE}" x2="{px(z):.1f}" y2="{y:.1f}" stroke="{color}" stroke-width="1.5"{da}/>'


def text(x, y, s, size=16, weight='600', color=INK, anchor='middle'):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}" {FONT}>{s}</text>'


def svg(body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">'
            f'<title>{title}</title><rect width="{W}" height="{H}" fill="#ffffff"/>{body}</svg>\n')


# 1. The normal curve: mean = median = mode at the peak, mirror-image sides
b = area(-ZMAX, ZMAX, LIGHT) + outline() + axis(ticks=False)
b += vline(0, dash=False, color=INK)
b += text(px(0), TOP - 14, 'mean = median = mode', 16)
b += text(px(-2.6), 198, 'mirror-image side', 14, '400', '#555')
b += text(px(2.6), 198, 'mirror-image side', 14, '400', '#555')
open(os.path.join(out, 'normal-curve.svg'), 'w').write(svg(b, 'The normal curve'))

# 2. 68% within one standard deviation: 34% on each side
b = area(-ZMAX, ZMAX, '#f3f6fb') + area(-1, 1, MID) + outline() + axis()
b += vline(-1) + vline(1) + vline(0, dash=False)
b += text(px(-0.5), BASE - 45, '34%', 20, '700', BLUE) + text(px(0.5), BASE - 45, '34%', 20, '700', BLUE)
b += f'<line x1="{px(-1):.1f}" y1="{TOP - 12}" x2="{px(1):.1f}" y2="{TOP - 12}" stroke="{BLUE}" stroke-width="1.5"/>'
b += f'<line x1="{px(-1):.1f}" y1="{TOP - 18}" x2="{px(-1):.1f}" y2="{TOP - 6}" stroke="{BLUE}" stroke-width="1.5"/>'
b += f'<line x1="{px(1):.1f}" y1="{TOP - 18}" x2="{px(1):.1f}" y2="{TOP - 6}" stroke="{BLUE}" stroke-width="1.5"/>'
b += text(px(0), TOP - 22, '68% within one standard deviation of the mean', 15, '600', BLUE)
open(os.path.join(out, 'normal-curve-68.svg'), 'w').write(svg(b, '68 percent within one standard deviation'))

# 3. Low, average (typical), high
b = area(-ZMAX, -1, LIGHT) + area(1, ZMAX, LIGHT) + area(-1, 1, MID) + outline() + axis(ticks=False)
b += vline(-1, top=TOP - 4) + vline(1, top=TOP - 4)
b += text(px(-1.65), BASE - 14, 'low', 17, '700') + text(px(1.65), BASE - 14, 'high', 17, '700')
b += text(px(0), BASE - 60, 'average', 17, '700', BLUE)
b += text(px(0), BASE - 40, '(about two-thirds)', 14, '400', BLUE)
b += text(px(0), BASE + 26, 'within one standard deviation of the mean', 14, '400', '#555')
open(os.path.join(out, 'normal-curve-typical.svg'), 'w').write(svg(b, 'Low, average, and high'))
print('wrote 3 figures to', out)
