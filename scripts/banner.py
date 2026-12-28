#!/usr/bin/env python3
"""Draws the moving banners for the GitHub profile. The words are outlines, because GitHub loads no fonts.

    nix shell --impure --expr 'with import <nixpkgs> {}; python3.withPackages (p: [ p.fonttools p.brotli ])' \
      -c python3 scripts/banner.py <inter-tight.woff2>
"""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

OUT = Path(__file__).resolve().parents[1] / 'profile'
INK, PAPER, ORANGE = '#121212', '#ffffff', '#ff5e00'
FONTS = {}


def font(weight):
    if weight not in FONTS:
        FONTS[weight] = instancer.instantiateVariableFont(TTFont(sys.argv[1]), {'wght': weight})
    return FONTS[weight]


def text(words, x, y, size, weight, tracking=0.0):
    """An SVG path for one line of words, with the font's own kerning left to the tracking."""
    face = font(weight)
    glyphs, cmap, scale = face.getGlyphSet(), face.getBestCmap(), size / face['head'].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=lambda n: f'{n:.1f}'.rstrip('0').rstrip('.'))
    for letter in words:
        name = cmap[ord(letter)]
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
        x += glyphs[name].width * scale + tracking * size
    return pen.getCommands()


# Ten blocks, on a stage 100 wide and 76 high. Each system puts the same ten somewhere else: (x, y, width, height).
SYSTEMS = [
    ('Hotels', 'One system for hotels and groups', [  # a booking calendar
        (0, 0, 14, 76), (18, 0, 38, 16), (60, 0, 40, 16), (18, 20, 22, 16), (44, 20, 56, 16),
        (18, 40, 50, 16), (72, 40, 28, 16), (18, 60, 16, 16), (38, 60, 24, 16), (66, 60, 16, 16)]),
    ('Pharma', 'One system for medicine companies', [  # shelves of stock
        (0, 30, 100, 4), (0, 0, 16, 30), (20, 10, 26, 20), (50, 4, 12, 26), (66, 14, 34, 16),
        (0, 46, 30, 26), (34, 52, 16, 20), (54, 42, 20, 30), (0, 72, 100, 4), (78, 56, 16, 16)]),
    ('Apparel', 'One system for garment factories', [  # a cutting plan, packed tight
        (0, 0, 46, 24), (0, 28, 22, 48), (26, 28, 20, 28), (50, 0, 24, 44), (78, 0, 22, 20),
        (78, 24, 22, 32), (50, 48, 24, 28), (26, 60, 8, 16), (38, 60, 8, 16), (78, 60, 16, 16)]),
    ('Deliveries', 'Follow every parcel to the door', [  # figures that climb
        (0, 0, 46, 8), (0, 12, 28, 4), (0, 60, 9, 16), (13, 52, 9, 24), (26, 56, 9, 20),
        (39, 42, 9, 34), (52, 46, 9, 30), (65, 30, 9, 46), (78, 34, 9, 42), (84, 10, 16, 16)]),
]
TONES = ['#2b2b2b', PAPER, '#8d8b86', '#5a5956', '#3b3b3a', '#d9d7d1', '#454543', '#ffffff', '#6f6d69', ORANGE]
LOOP, EASE = 18, 'cubic-bezier(.72,0,.12,1)'
MARK = 'M2.3 264V-19.7H124.6Q156.2 -19.7 179.9 -7.3Q203.6 5.2 216.8 27.9Q230.1 50.5 230.1 80.8Q230.1 111.3 216.5 133.5Q203 155.6 178.7 167.7Q154.3 179.8 121.9 179.8H48.8V120H106.3Q120 120 129.7 115.2Q139.4 110.3 144.6 101.6Q149.7 92.8 149.7 80.8Q149.7 68.4 144.6 59.8Q139.4 51.1 129.7 46.5Q120 42 106.3 42H79.2V264Z'


def draw(width, height, mark, lines, size, first, left, stage, label, sizes):
    sx, sy, unit = stage
    css, shapes, share = [], [], 100 / len(SYSTEMS)
    for block, tone in enumerate(TONES):
        boxes = [';'.join(f'{side}:{value:.1f}px' for side, value in zip(
            ('x', 'y', 'width', 'height'), (sx + x * unit, sy + y * unit, w * unit, h * unit)))
            for x, y, w, h in (places[block] for _, _, places in SYSTEMS)]
        # Each system holds, then its blocks leave one after another, the orange one last, and all arrive together.
        steps = [f'{i * share:g}%,{i * share + 16 + block * .3:.1f}%{{{box}}}' for i, box in enumerate(boxes)] + [f'100%{{{boxes[0]}}}']
        x, y, w, h = SYSTEMS[0][2][block]
        start = (sx + x * unit, sy + y * unit, w * unit, h * unit)
        css.append(f'@keyframes b{block}{{{"".join(steps)}}}.b{block}{{animation:b{block} {LOOP}s {EASE} infinite}}')
        shapes.append('<rect class="b%d" x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%d" fill="%s"/>' % (block, *start, 4 if block != 9 else 0, tone))
    names = []
    for i, (name, about, _) in enumerate(SYSTEMS):
        a, b = i * share, i * share + 16
        if i == 0:
            frames = f'0%,{b}%{{opacity:1}}{b + 2}%,97%{{opacity:0}}100%{{opacity:1}}'
        else:
            frames = f'0%,{a - 3:g}%{{opacity:0}}{a:g}%,{b:g}%{{opacity:1}}{b + 2:g}%,100%{{opacity:0}}'
        css.append(f'@keyframes n{i}{{{frames}}}.n{i}{{animation:n{i} {LOOP}s linear infinite}}')
        lx, ly = label
        names.append(f'<g class="n{i}" opacity="{int(i == 0)}"><path fill="{PAPER}" d="{text(name, lx, ly, sizes[0], 600, -.02)}"/>'
                     f'<path fill="#a3a19c" d="{text(about, lx, ly + sizes[1] * 1.55, sizes[1], 450, -.005)}"/></g>')
    mx, my, ms = mark
    # The square rolls into the mark from three squares to the right, through half a turn, as it does on the website.
    css.append(f'@keyframes roll{{from{{transform:translateX(132px) rotate(180deg);opacity:0}}40%{{opacity:1}}}}.sq{{transform-box:fill-box;transform-origin:center;animation:roll 1.4s .3s cubic-bezier(.16,1,.3,1) both}}')
    css.append('@media (prefers-reduced-motion:reduce){*{animation:none!important}}')
    headline = ''.join(text(line, left, first + i * size * .96, size, 700, -.035) for i, line in enumerate(lines))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Pamaron. {" ".join(lines)}">'
            f'<style>{"".join(css)}</style><rect width="{width}" height="{height}" rx="20" fill="{INK}"/>'
            f'<g transform="translate({mx} {my}) scale({ms})"><g transform="translate(-14 4) scale(.95)"><path fill="{PAPER}" d="{MARK}"/></g><rect class="sq" x="172" y="172" width="44" height="44" fill="{ORANGE}"/></g>'
            f'<path fill="{PAPER}" d="{headline}"/>{"".join(names)}{"".join(shapes)}</svg>\n')


LINES = ['How malleable', 'is your', 'software?']
(OUT / 'banner.svg').write_text(draw(1280, 560, (64, 64, .36), LINES, 88, 318, 60, (706, 64, 5.1), (706, 494), (24, 18)))
(OUT / 'banner-phone.svg').write_text(draw(720, 1090, (48, 48, .4), LINES, 92, 262, 44, (48, 500, 6.24), (48, 1022), (32, 25)))
