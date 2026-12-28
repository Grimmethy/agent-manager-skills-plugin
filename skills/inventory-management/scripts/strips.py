"""Cut-apart label strips for intake pieces: letter page, 2 columns by 8 rows (16 labels), same fields as the old 4x6 label.
Usage: python3 strips.py OUT.pdf CODE[:photo_seq] ...   Reads the running inventory app; never prints.
Business name and logo come from $LABEL_NAME and $LABEL_LOGO, else from this machine's skill-config; without a logo file none is drawn."""
import io, json, os, re, pathlib, subprocess, sys, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageOps
D, W, H, N, COLS = 300, 2550, 3300, 8, 2
MX, MY = 120, 120
SH = (H - 2 * MY) // N
CW = (W - 2 * MX) // COLS
BASE = "http://127.0.0.1:7460"
def cfg(name):
    """A machine value from skill-config (principle P-22); empty when this machine has none."""
    try: return subprocess.run([os.path.expanduser("~/.local/bin/skill-config"), "get", name], capture_output=True, text=True, timeout=20).stdout.strip()
    except OSError: return ""

LOGO = os.environ.get("LABEL_LOGO") or cfg("BUSINESS_LOGO")
NAME = (os.environ.get("LABEL_NAME") or cfg("BUSINESS_NAME")).rsplit(" ", 1)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"
font = lambda s, b=True: ImageFont.truetype(F % ("-Bold" if b else ""), s)
get = lambda p: urllib.request.urlopen(BASE + p, timeout=20).read()

def fit(d, text, size, width, bold=True, low=24):
    while size > low and d.textlength(text, font=font(size, bold)) > width: size -= 2
    return font(size, bold)

def wrap(d, text, f, width, lines):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: out.append(cur); cur = w
    out.append(cur)
    if len(out) > lines: out = out[:lines]; out[-1] = out[-1][:-1] + "…"
    return out

def public(notes):
    """Leave out any sentence about where a piece came from or what it cost: a strip may go out with a sale."""
    keep = [x for x in re.split(r"(?<=\.)\s+", notes or "") if x and not re.search(r"trade|room|cost|paid|owner|mark\b", x, re.I)]
    return " ".join(keep) or "-"

def strip(page, d, i, code, seq):
    it = json.loads(get("/api/item/" + urllib.parse.quote(code)))
    y, x = MY + (i // COLS) * SH, MX + (i % COLS) * CW
    pad, box = 14, SH - 60
    if it["photos"]:
        seqs = [p["seq"] for p in it["photos"]]
        ph = Image.open(io.BytesIO(get(f"/photo/{urllib.parse.quote(code)}/{seq if seq in seqs else seqs[0]}"))).convert("RGB")
        page.paste(ImageOps.fit(ph, (box, box), Image.LANCZOS), (x + pad, y + 30))
    else: d.rectangle([x + pad, y + 30, x + pad + box, y + 30 + box], outline="black", width=2); d.text((x + pad + 30, y + SH // 2 - 20), "No photo yet", font=font(32, False), fill="black")
    lw = 190; lx = x + CW - lw - 14
    if os.path.isfile(LOGO):
        lg = Image.open(LOGO).convert("RGBA"); lg.thumbnail((170, 130), Image.LANCZOS)
        page.paste(lg, (lx + (lw - lg.width) // 2, y + 26), lg)
    for t, yy, z in zip(NAME, (y + 160, y + 188), (24, 22)):
        f = fit(d, t, z, lw, low=16); d.text((lx + (lw - d.textlength(t, font=f)) / 2, yy), t, font=f, fill="black")
    tx = x + pad + box + 24; tw = lx - tx - 14; full = x + CW - 20 - tx
    d.text((tx, y + 26), it["code"], font=fit(d, it["code"], 52, tw), fill="black")
    names = wrap(d, it["name"], font(38), tw, 2)
    for k, l in enumerate(names): d.text((tx, y + 92 + k * 44), l, font=font(38), fill="black")
    price = f"${it['msrp']:.2f}" if it["msrp"] is not None else "-"
    d.text((tx, y + 184), f"Models: {it['mini_count'] or '-'}   Qty: {it['quantity']}", font=font(29), fill="black")
    d.text((tx, y + 220), f"Retail: {price}", font=font(29), fill="black")
    f = font(24, False)
    for k, l in enumerate(wrap(d, "Notes: " + public(it["notes"]), f, full, 3)): d.text((tx, y + 262 + k * 32), l, font=f, fill="black")

def cut(d, rows):
    g = (130, 130, 130)
    for r in range(rows + 1):
        for x in range(0, W, 40): d.line([x, MY + r * SH, x + 20, MY + r * SH], fill=g, width=3)
    for y in range(MY, MY + rows * SH, 40): d.line([W // 2, y, W // 2, y + 20], fill=g, width=3)

def main(out, args):
    pages = []
    for s in range(0, len(args), N * COLS):
        p = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(p); part = args[s:s + N * COLS]
        for i, a in enumerate(part): c, _, q = a.partition(":"); strip(p, d, i, c, int(q or 1))
        cut(d, -(-len(part) // COLS)); pages.append(p)
    pages[0].save(out, save_all=True, append_images=pages[1:], resolution=D)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2:])
