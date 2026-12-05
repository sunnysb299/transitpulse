"""Generate synthetic test photos (fictional data) so the engine can be tested before
we have real ones. Real photos from Penn Station / street signs should replace these."""
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).parent / "samples"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
JP = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"

ROWS = [  # time, destination, line, train, track, status
    ("6:34", "NEW YORK - SECAUCUS", "NJT", "3292", "4", "BOARDING"),
    ("6:36", "MONTCLAIR STATE U", "NJT", "6271", "2", "ON TIME"),
    ("6:38", "WASHINGTON DC", "AMTK", "175", "12", "ON TIME"),
    ("6:40", "PORT JEFFERSON", "LIRR", "6612", "19", "ON TIME"),
    ("6:42", "TRENTON", "NJT", "3863", "9", "ON TIME"),
    ("6:45", "BOSTON SOUTH", "AMTK", "2168", "7", "DELAYED 15"),
    ("6:47", "DOVER", "NJT", "6631", "1", "ON TIME"),
    ("6:49", "RONKONKOMA", "LIRR", "2040", "17", "ON TIME"),
    ("6:52", "LONG BRANCH", "NJT", "3279", "", "ON TIME"),
    ("6:55", "PHILADELPHIA", "AMTK", "651", "11", "ON TIME"),
    ("6:58", "BABYLON", "LIRR", "2742", "20", "LATE 5"),
    ("7:01", "SUMMIT", "NJT", "6643", "3", "ON TIME"),
    ("7:05", "HUNTINGTON", "LIRR", "1612", "16", "ON TIME"),
    ("7:15", "TRENTON", "NJT", "3865", "", "ON TIME"),
]


def board(path: Path, blur: float = 0.0, tilt: float = 0.0):
    W, H = 1600, 1000
    img = Image.new("RGB", (W, H), (8, 8, 20))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(MONO, 34)
    fh = ImageFont.truetype(MONO, 30)
    d.rectangle([0, 0, W, 60], fill=(20, 40, 120))
    d.text((20, 14), "DEPARTURES      TIME  DESTINATION            LINE  TRAIN  TRACK  STATUS", font=fh, fill=(255, 255, 255))
    y = 80
    for t, dest, ln, tr, trk, st in ROWS:
        col = (255, 200, 40) if "DELAY" not in st and "LATE" not in st else (255, 80, 80)
        d.text((20, y), f"{t:>5}  {dest:<22} {ln:<5} {tr:<6} {trk or '--':<5} {st}", font=f, fill=col)
        y += 64
    d.text((20, H - 50), "Track posted approx. 10 min before departure", font=fh, fill=(180, 180, 180))
    if tilt:
        img = img.rotate(tilt, expand=True, fillcolor=(40, 40, 40))
    # Photo-like: crowd foreground noise band and slight softness
    img = img.filter(ImageFilter.GaussianBlur(0.6 + blur))
    px = img.load()
    rnd = random.Random(1)
    for _ in range(40000):
        x, yy = rnd.randrange(img.width), rnd.randrange(img.height)
        v = rnd.randrange(60)
        r, g, b = px[x, yy]
        px[x, yy] = (min(255, r + v), min(255, g + v), min(255, b + v))
    img.save(path, quality=88)


def parking(path: Path):
    W, H = 700, 1300
    img = Image.new("RGB", (W, H), (120, 130, 140))
    d = ImageDraw.Draw(img)
    d.rectangle([335, 0, 365, H], fill=(70, 70, 70))  # pole
    big, mid = ImageFont.truetype(SANS, 52), ImageFont.truetype(SANS, 38)
    panels = [
        ((255, 255, 255), (200, 0, 0), ["NO", "PARKING", "7AM-10AM", "MON-FRI"]),
        ((255, 255, 255), (20, 110, 40), ["2 HOUR", "METERED", "PARKING", "10AM-7PM", "MON-SAT"]),
        ((255, 255, 255), (200, 0, 0), ["NO STANDING", "4PM-7PM", "MON-FRI"]),
    ]
    y = 40
    for bg, fg, lines in panels:
        h = 70 + 58 * len(lines)
        d.rectangle([90, y, 610, y + h], fill=bg, outline=(30, 30, 30), width=4)
        yy = y + 30
        for i, t in enumerate(lines):
            fnt = big if i == 0 else mid
            w = d.textlength(t, font=fnt)
            d.text(((W - w) / 2, yy), t, font=fnt, fill=fg)
            yy += 58
        y += h + 30
    img = img.rotate(-3, expand=True, fillcolor=(150, 170, 190)).filter(ImageFilter.GaussianBlur(0.8))
    img.save(path, quality=88)


def japanese_exit(path: Path):
    W, H = 1400, 420
    img = Image.new("RGB", (W, H), (230, 230, 230))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=(250, 210, 0))
    f1, f2 = ImageFont.truetype(JP, 110), ImageFont.truetype(JP, 80)
    d.text((60, 60), "出口  A3", font=f1, fill=(0, 0, 0))
    d.text((60, 220), "新宿御苑方面", font=f2, fill=(0, 0, 0))
    d.polygon([(1150, 140), (1300, 210), (1150, 280)], fill=(0, 0, 0))
    d.rectangle([1020, 185, 1160, 235], fill=(0, 0, 0))
    img = img.rotate(2, expand=True, fillcolor=(90, 90, 90)).filter(ImageFilter.GaussianBlur(0.7))
    img.save(path, quality=88)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    board(OUT / "board_clear.jpg")
    board(OUT / "board_tilted.jpg", tilt=6)
    board(OUT / "board_blurry.jpg", blur=7)
    parking(OUT / "parking_stack.jpg")
    japanese_exit(OUT / "tokyo_exit_a3.jpg")
    print("wrote", sorted(p.name for p in OUT.glob("*.jpg")))
