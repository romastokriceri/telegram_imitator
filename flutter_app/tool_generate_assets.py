"""Generate channel avatar and Telegram-like wallpaper."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

root = Path(__file__).resolve().parent
assets = root / "assets"
assets.mkdir(exist_ok=True)

# --- avatar ---
size = 512
avatar = Image.new("RGB", (size, size), (8, 28, 22))
draw = ImageDraw.Draw(avatar)
draw.rectangle((size // 2, 0, size, size), fill=(176, 42, 48))
draw.ellipse((70, 90, 250, 290), fill=(28, 70, 58))
draw.ellipse((300, 120, 470, 320), fill=(210, 70, 70))
try:
    font = ImageFont.truetype("arialbd.ttf", 54)
    small = ImageFont.truetype("arialbd.ttf", 42)
except OSError:
    font = ImageFont.load_default()
    small = font
draw.text((256, 360), "LONG", fill="white", anchor="mm", font=font)
draw.text((256, 420), "SHORT", fill="white", anchor="mm", font=small)
avatar.save(assets / "channel_avatar.png")

# --- wallpaper ---
w, h = 750, 1624
bg = Image.new("RGB", (w, h), (213, 230, 196))
layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
pen = ImageDraw.Draw(layer)
color = (255, 255, 255, 55)

coords = [
    (40, 80), (180, 40), (320, 120), (480, 60), (620, 140),
    (90, 260), (250, 220), (410, 300), (560, 240), (680, 310),
    (30, 420), (190, 480), (340, 400), (500, 460), (640, 390),
    (70, 620), (230, 580), (390, 650), (540, 590), (690, 670),
    (50, 780), (210, 840), (360, 760), (520, 820), (660, 750),
    (80, 960), (240, 920), (400, 990), (560, 930), (700, 1010),
    (40, 1140), (200, 1100), (350, 1180), (510, 1120), (650, 1200),
    (90, 1320), (250, 1280), (410, 1350), (570, 1290), (690, 1370),
    (60, 1480), (220, 1520), (380, 1460), (530, 1540), (670, 1470),
]

def doodle(x, y, kind):
    if kind == 0:
        pen.ellipse((x, y, x + 28, y + 22), outline=color, width=2)
        pen.polygon([(x + 28, y + 8), (x + 40, y + 4), (x + 28, y + 16)], outline=color)
    elif kind == 1:
        pen.rounded_rectangle((x, y, x + 26, y + 20), radius=4, outline=color, width=2)
        pen.ellipse((x + 8, y + 6, x + 18, y + 14), outline=color, width=2)
    elif kind == 2:
        pen.ellipse((x, y, x + 22, y + 22), outline=color, width=2)
        pen.arc((x + 18, y + 4, x + 36, y + 18), 200, 40, fill=color, width=2)
    else:
        pen.line((x, y + 16, x + 18, y), fill=color, width=2)
        pen.ellipse((x + 16, y - 4, x + 28, y + 8), outline=color, width=2)

for i, (x, y) in enumerate(coords):
    doodle(x, y, i % 4)

soft = layer.filter(ImageFilter.GaussianBlur(0.4))
bg = Image.alpha_composite(bg.convert("RGBA"), soft).convert("RGB")
bg.save(assets / "bg.jpg", quality=88)
print("wrote", assets / "channel_avatar.png")
print("wrote", assets / "bg.jpg")
