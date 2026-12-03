"""Render saved terminal output (experiment/results/demo/*.txt) as a terminal-window PNG.
The text is drawn exactly as it was saved; only lines can be selected (start/end) to fit the page.
Long lines are wrapped at WRAP columns, like a narrower terminal window would do.
Usage: python render_terminal.py <in.txt> <out.png> [first_line] [last_line] [wrap_cols]"""
import sys
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
lines = open(src, encoding="utf-8").read().rstrip("\n").expandtabs(8).split("\n")
a = int(sys.argv[3]) if len(sys.argv) > 3 else 1
b = int(sys.argv[4]) if len(sys.argv) > 4 else len(lines)
lines = lines[a - 1:b]
WRAP = int(sys.argv[5]) if len(sys.argv) > 5 else 200
rows = []                                # (text, is_command)
for l in lines:
    cmd = l.startswith("$ ")
    while len(l) > WRAP:
        rows.append((l[:WRAP], cmd)); l = l[WRAP:]
    rows.append((l, cmd))

S = 2                                    # draw at 2x for sharp print
FS, PAD, BAR = 13 * S, 14 * S, 26 * S
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", FS)
bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", FS)
cw = font.getbbox("M")[2]; lh = int(FS * 1.35)
cols = max(len(r[0]) for r in rows) + 1
W = PAD * 2 + cw * cols; H = BAR + PAD * 2 + lh * len(rows)
img = Image.new("RGB", (W, H), (30, 30, 30))
d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, BAR], fill=(56, 56, 56))
for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
    x = 12 * S + i * 18 * S; y = BAR // 2
    d.ellipse([x - 5 * S, y - 5 * S, x + 5 * S, y + 5 * S], fill=c)
title = "Terminal - scaling-lab experiment"
d.text(((W - font.getlength(title)) / 2, (BAR - FS) / 2 - S), title, font=font, fill=(200, 200, 200))
y = BAR + PAD
for l, cmd in rows:
    if l.startswith("$ "):
        d.text((PAD, y), "$", font=bold, fill=(110, 200, 110))
        d.text((PAD + 2 * cw, y), l[2:], font=bold, fill=(235, 235, 235))
    elif cmd:
        d.text((PAD, y), l, font=bold, fill=(235, 235, 235))
    else:
        d.text((PAD, y), l, font=font, fill=(210, 210, 210))
    y += lh
img.save(out)
print(out, img.size)
