"""Branded thank-you insert with a one-time coupon: half-letter (5.5 x 8.5 in) at 300 dpi, the business's navy/gold/parchment, its crest (BUSINESS_CREST).
Usage: make_insert.py --name <First> --code <CODE> [--percent 30] [--items "<item names>"] [--signer <name>] --out <file.pdf>
Business name, site, crest and default signer come from skill-config (BUSINESS_NAME, BUSINESS_SITE, BUSINESS_CREST, SIGNER).
Writes the PDF and <file>-preview.png (quarter size) beside it."""
import argparse
import os
import sys
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--name", required=True); ap.add_argument("--code", required=True); ap.add_argument("--percent", type=int, default=30)
ap.add_argument("--first-order", action="store_true", help="first-time buyer wording")
ap.add_argument("--items", default=""); ap.add_argument("--signer", default=value("SIGNER", missing="{SIGNER}")); ap.add_argument("--out", required=True)
a = ap.parse_args()
CODE, OUT = a.code, a.out
DPI = 300
W, H = int(5.5 * DPI), int(8.5 * DPI)
NAVY, GOLD, INK, PARCH = (22, 45, 110), (176, 136, 52), (45, 35, 25), (247, 240, 224)
F = "/usr/share/fonts/opentype/urw-base35/"
def font(name, size): return ImageFont.truetype(F + name, size)

img = Image.new("RGB", (W, H), PARCH)
d = ImageDraw.Draw(img)

# double gold/navy border
m = 45
d.rectangle([m, m, W - m, H - m], outline=NAVY, width=10)
d.rectangle([m + 22, m + 22, W - m - 22, H - m - 22], outline=GOLD, width=4)

# crest cropped from the branding art
crest = Image.open(value("BUSINESS_CREST", missing="{BUSINESS_CREST}")).crop((80, 28, 380, 330))
cw = 700
crest = crest.resize((cw, int(cw * crest.height / crest.width)), Image.LANCZOS)
cx = (W - cw) // 2
img.paste(crest, (cx, 120))
y = 120 + crest.height + 45

def center(text, f, y, fill=INK):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)
    return y + f.size + int(f.size * 0.35)

def rule(y, width=700):
    d.line([((W - width) / 2, y), ((W + width) / 2, y)], fill=GOLD, width=4)
    r = 12; d.polygon([(W / 2, y - r), (W / 2 + r, y), (W / 2, y + r), (W / 2 - r, y)], fill=NAVY)

y = center(f"Thank You, {a.name}!", font("C059-Bold.otf", 96), y, NAVY)
y += 20; rule(y); y += 60

body = font("C059-Roman.otf", 44)
REPEAT = ("It means a great deal to have you come back to us again and again. "
          "Every piece is picked out and packed with care, and knowing it is "
          "going to a collector who keeps choosing us makes it all worth it.")
FIRST = ("Thank you for your first order with us. Every piece is picked out and "
         "packed with care, and we are glad this one is going to you. We would "
         "love to see you again.")
para = ((FIRST if a.first_order else REPEAT)
        + (f" We hope {a.items} find a proud place on your table." if a.items else " We hope it finds a proud place on your table."))
def wrap(text, f, maxw):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = word
    return lines + [cur]
for line in wrap(para, body, W - 2 * 190):
    y = center(line, body, y)
y += 70

# coupon box
bx0, bx1 = 170, W - 170
by0 = y; by1 = y + 560
d.rounded_rectangle([bx0, by0, bx1, by1], radius=30, fill=NAVY)
d.rounded_rectangle([bx0 + 16, by0 + 16, bx1 - 16, by1 - 16], radius=22, outline=GOLD, width=4)
yy = by0 + 50
yy = center("A GIFT FOR YOU", font("C059-Bold.otf", 46), yy, GOLD)
yy = center(f"{a.percent}% OFF", font("C059-Bold.otf", 150), yy - 5, PARCH)
yy = center("your next order at our shop", font("C059-Italic.otf", 44), yy - 15, PARCH)
code_f = font("C059-Bold.otf", 70)
tw = d.textlength(CODE, font=code_f)
pad = 34
d.rectangle([(W - tw) / 2 - pad, yy + 5, (W + tw) / 2 + pad, yy + 5 + code_f.size + 40], fill=PARCH, outline=GOLD, width=4)
d.text(((W - tw) / 2, yy + 22), CODE, font=code_f, fill=NAVY)
y = by1 + 75

small = font("C059-Roman.otf", 38)
y = center("Enter the code at checkout on", small, y)
y = center(value("BUSINESS_SITE", missing="{BUSINESS_SITE}"), font("C059-Bold.otf", 46), y, NAVY)
y = center("One use. Just for you.", font("C059-Italic.otf", 36), y + 5)
y += 45; rule(y, 500); y += 55
center(f"{a.signer}  ·  {value('BUSINESS_NAME', missing='{BUSINESS_NAME}')}", font("C059-Italic.otf", 42), y, NAVY)

img.save(OUT, "PDF", resolution=DPI)
img.resize((W // 4, H // 4)).save(OUT.replace(".pdf", "-preview.png"))
print(OUT)
