#!/usr/bin/env python3
"""Draws PAMARON, lettered as on the website's home page, out of small letters.

Each cell takes the character that covers the same part of it, as the website's blog pictures do.
The characters are outlines, because GitHub loads no fonts.

    nix shell --impure --expr 'with import <nixpkgs> {}; python3.withPackages (p: [ p.fonttools p.brotli p.pillow ])' \
      -c python3 scripts/wordmark.py <inter-tight.woff2> <plex-mono-500.woff2>
"""
import io
import sys
from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / 'profile'
COLUMNS, SIZE, ADVANCE, LINE = 156, 10, 6, 9
EDGES, FULL = " .,:;'`-_~\"^=+*!/\\|()<>LTYJ7", '#'
SX, SY = 6, 9  # Samples in each cell.
ABOVE, BELOW = 26, 12  # Space around the word. A README's own line breaks leave far too much or too little.
# The top half is solid, and the bottom half fades into the page.
FADE = ('<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset=".42" stop-color="{colour}"/>'
        '<stop offset=".72" stop-color="{colour}" stop-opacity=".42"/><stop offset="1" stop-color="{colour}" stop-opacity=".04"/></linearGradient>')


def plain(font):
    """The font as Pillow can read it."""
    font.flavor, data = None, io.BytesIO()
    font.save(data)
    data.seek(0)
    return data


def word():
    """The home page's wordmark: Inter Tight at 500, a little looser, so no two letters touch."""
    face = instancer.instantiateVariableFont(TTFont(sys.argv[1]), {'wght': 500})
    pen = ImageFont.truetype(plain(face), 320)
    canvas, x = Image.new('L', (2400, 420)), 40.0
    for letter in 'PAMARON':
        ImageDraw.Draw(canvas).text((x, 330), letter, font=pen, fill=255, anchor='ls')
        x += pen.getlength(letter) - 2
    return canvas.crop(canvas.getbbox())


def samples(image):
    small = image.resize((SX, SY), Image.Resampling.BOX)
    return [value / 255 for value in small.tobytes()]


mono = TTFont(sys.argv[2])
pen = ImageFont.truetype(plain(mono), 100)
shapes = {}
for letter in EDGES:
    cell = Image.new('L', (60, 90))
    ImageDraw.Draw(cell).text((0, 72), letter, font=pen, fill=255, anchor='ls')
    shapes[letter] = samples(cell.resize((SX * 4, SY * 4), Image.Resampling.BOX))

name = word()
rows = round(COLUMNS * ADVANCE * name.height / name.width / LINE)
name = name.resize((COLUMNS * SX, rows * SY), Image.Resampling.BOX)
lines = []
for row in range(rows):
    line = ''
    for column in range(COLUMNS):
        part = samples(name.crop((column * SX, row * SY, (column + 1) * SX, (row + 1) * SY)))
        cover = sum(part) / len(part)
        if cover > .8:
            line += FULL
        elif cover < .06:
            line += ' '
        else:
            # A letter is thin, so it stands for a part twice as full as itself.
            line += min(EDGES, key=lambda c: sum((min(1, s * 2) - p) ** 2 for s, p in zip(shapes[c], part)))
    lines.append(line.rstrip())
print('\n'.join(lines))

glyphs, cmap, scale = mono.getGlyphSet(), mono.getBestCmap(), SIZE / mono['head'].unitsPerEm
path = SVGPathPen(glyphs, ntos=lambda n: f'{n:.1f}'.rstrip('0').rstrip('.'))
for row, line in enumerate(lines):
    for column, letter in enumerate(line):
        if letter != ' ':
            glyphs[cmap[ord(letter)]].draw(TransformPen(path, (scale, 0, 0, -scale, column * ADVANCE, row * LINE + 7.6)))
for theme, colour in {'light': '#1f2328', 'dark': '#f0f6fc'}.items():
    (OUT / f'pamaron-{theme}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {-ABOVE} {COLUMNS * ADVANCE} {ABOVE + rows * LINE + BELOW}" role="img" aria-label="Pamaron">{FADE.format(colour=colour)}<path fill="url(#fade)" d="{path.getCommands()}"/></svg>\n')
