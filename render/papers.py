"""Draws the sheets that travel through the machine, plus the font used for the engraved labels.

Every name and amount is invented. Usage: python render/papers.py <output directory>
"""
import random
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1])
SOURCE = Path(__file__).parent.parent / "node_modules/@fontsource-variable/radio-canada-big/files"
W, H = 1080, 1440
INK = (38, 32, 30)
PALE = (150, 143, 136)


def font_file():
    target = OUT / "label.ttf"
    font = TTFont(SOURCE / "radio-canada-big-latin-wght-normal.woff2")
    font.flavor = None
    instantiateVariableFont(font, {"wght": 650}).save(target)
    return str(target)


def sheet(kind, seed, paper):
    rng = random.Random(seed)
    image = Image.new("RGB", (W, H), paper)
    d = ImageDraw.Draw(image)
    d.text((80, 62), kind, font=TITLE, fill=INK)
    d.rectangle((80, 292, W - 80, 304), fill=INK)

    def line(y, x0, x1, tone=PALE, h=16):
        d.rounded_rectangle((x0, y, x1, y + h), 6, fill=tone)

    line(350, 80, 80 + rng.randint(260, 420), INK, 20)
    line(396, 80, 80 + rng.randint(200, 360))
    if kind == "Facture":
        total = 0
        for i in range(5):
            y = 520 + i * 98
            amount = rng.randint(14, 480)
            total += amount
            line(y + 14, 80, rng.randint(420, 680))
            d.text((W - 80, y), f"{amount},00", font=BODY, fill=INK, anchor="ra")
            d.rectangle((80, y + 70, W - 80, y + 72), fill=(205, 199, 192))
        d.text((80, 1090), "Total", font=TOTAL, fill=INK)
        d.text((W - 80, 1090), f"{total},00 €", font=TOTAL, fill=INK, anchor="ra")
    elif kind == "Commande":
        for i in range(7):
            y = 510 + i * 104
            d.rounded_rectangle((80, y, 136, y + 56), 8, outline=INK, width=6)
            if rng.random() < 0.6:
                d.line((92, y + 28, 106, y + 44, 130, y + 8), fill=INK, width=8, joint="curve")
            line(y + 20, 176, rng.randint(480, 800))
            d.text((W - 80, y), f"× {rng.randint(1, 24)}", font=BODY, fill=INK, anchor="ra")
    else:
        for block in range(3):
            for i in range(4):
                line(510 + block * 210 + i * 42, 80, W - 80 if i < 3 else rng.randint(380, 800))
        d.rectangle((560, 1300, W - 80, 1304), fill=INK)
        points = [(600 + i * 13, 1240 + rng.randint(-52, 40)) for i in range(26)]
        d.line(points, fill=INK, width=7, joint="curve")
    return image


OUT.mkdir(parents=True, exist_ok=True)
LABEL = font_file()
TITLE = ImageFont.truetype(LABEL, 176)
BODY = ImageFont.truetype(LABEL, 56)
TOTAL = ImageFont.truetype(LABEL, 84)

papers = [(247, 245, 239), (244, 238, 224), (240, 243, 242)]
for name, kind in (("facture", "Facture"), ("commande", "Commande"), ("contrat", "Contrat")):
    for i in range(3):
        sheet(kind, f"{name}{i}", papers[(i + len(name)) % 3]).save(OUT / f"{name}-{i}.png")

blue = Image.new("RGB", (W, H), (16, 58, 205))
d = ImageDraw.Draw(blue)
d.text((80, 62), "À vérifier", font=ImageFont.truetype(LABEL, 178), fill="white")
d.rectangle((80, 292, W - 80, 304), fill="white")
d.text((W / 2, 860), "?", font=ImageFont.truetype(LABEL, 900), fill="white", anchor="mm")
blue.save(OUT / "blue.png")

# Wall planner: the same day crossed out week after week
planner = Image.new("RGB", (1200, 1300), (246, 242, 232))
d = ImageDraw.Draw(planner)
d.text((80, 70), "Planning", font=ImageFont.truetype(LABEL, 170), fill=INK)
days, small = ImageFont.truetype(LABEL, 64), ImageFont.truetype(LABEL, 60)
for c, name in enumerate("LMMJVSD"):
    d.text((160 + c * 147, 370), name, font=days, fill=PALE, anchor="mm")
for n in range(35):
    x, y = 160 + n % 7 * 147, 510 + n // 7 * 155
    if n < 31:
        d.text((x, y), str(n + 1), font=small, fill=INK, anchor="mm")
    if n % 7 == 0:
        rng = random.Random(n)
        for way in (-1, 1):
            j = [rng.randint(-7, 7) for _ in range(4)]
            d.line((x - 52 + j[0], y - 50 * way + j[1], x + 52 + j[2], y + 50 * way + j[3]), fill=(178, 48, 30), width=13)
planner.save(OUT / "planner.png")

# Index cards of the lookup board: blank side, 'nothing found' side, 'someone should look' side
SLIP = (1032, 648)


def slip(paper, ink, word, size):
    image = Image.new("RGB", SLIP, paper)
    draw = ImageDraw.Draw(image)
    if word:
        draw.text((SLIP[0] / 2, SLIP[1] / 2 - 8), word, font=ImageFont.truetype(LABEL, size), fill=ink, anchor="mm")
    else:
        for i, end in enumerate((640, 860, 760)):
            draw.rounded_rectangle((110, 170 + i * 130, end, 200 + i * 130), 12, fill=ink)
    return image


slip((214, 186, 142), (150, 119, 78), "", 0).save(OUT / "slip-blank.png")
slip((248, 246, 240), (92, 84, 78), "Rien", 290).save(OUT / "slip-none.png")
slip((16, 58, 205), "white", "?", 560).save(OUT / "slip-lead.png")
