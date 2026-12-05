#!/usr/bin/env python3
"""Generate a LinkedIn post image for UpgradePath (1200x1500, 4:5 portrait —
best-performing aspect ratio in the LinkedIn feed). Dark theme consistent
with the repo's demo.gif and GenOS Team's warm-gold brand accent.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1200, 1500

BG_TOP = (19, 19, 28)
BG_BOTTOM = (13, 13, 20)
GOLD = (201, 169, 110)        # GenOS brand gold
GOLD_SOFT = (168, 140, 92)
WHITE = (240, 242, 247)
GRAY = (158, 164, 178)
DIM = (110, 116, 130)
CARD_BG = (10, 10, 16)
TITLEBAR = (28, 28, 38)
GREEN = (120, 220, 140)
YELLOW = (235, 196, 110)
RED_DOT = (240, 110, 110)
YELLOW_DOT = (240, 200, 110)
GREEN_DOT = (120, 220, 140)

FP = "/usr/share/fonts/truetype/dejavu/"
f_title   = ImageFont.truetype(FP + "DejaVuSans-Bold.ttf", 92)
f_tagline = ImageFont.truetype(FP + "DejaVuSans.ttf", 34)
f_badge   = ImageFont.truetype(FP + "DejaVuSans-Bold.ttf", 22)
f_mono    = ImageFont.truetype(FP + "DejaVuSansMono.ttf", 24)
f_mono_b  = ImageFont.truetype(FP + "DejaVuSansMono-Bold.ttf", 24)
f_feature = ImageFont.truetype(FP + "DejaVuSans-Bold.ttf", 25)
f_pill    = ImageFont.truetype(FP + "DejaVuSans-Bold.ttf", 22)
f_footer_b = ImageFont.truetype(FP + "DejaVuSans-Bold.ttf", 30)
f_footer_s = ImageFont.truetype(FP + "DejaVuSans.ttf", 24)

def vertical_gradient(w, h, top, bottom):
    img = Image.new("RGB", (w, h), top)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        d.line([(0, y), (w, y)], fill=(r, g, b))
    return img

img = vertical_gradient(W, H, BG_TOP, BG_BOTTOM)
d = ImageDraw.Draw(img, "RGBA")

# soft gold glow behind the title area
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse([W/2 - 420, 60, W/2 + 420, 420], fill=(201, 169, 110, 40))
glow = glow.filter(ImageFilter.GaussianBlur(90))
img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
d = ImageDraw.Draw(img, "RGBA")

def center_text(draw, cx, y, text, font, fill):
    w = draw.textlength(text, font=font)
    draw.text((cx - w / 2, y), text, font=font, fill=fill)
    return w

PAD = 70

# --- top badge ---
badge_text = "OPEN SOURCE  ·  MIT LICENSE"
bw = d.textlength(badge_text, font=f_badge)
bx0, by0 = W/2 - bw/2 - 26, 70
bx1, by1 = W/2 + bw/2 + 26, 70 + 46
d.rounded_rectangle([bx0, by0, bx1, by1], radius=23, outline=GOLD, width=2)
d.text((W/2 - bw/2, by0 + 10), badge_text, font=f_badge, fill=GOLD)

# --- title ---
title_y = 150
center_text(d, W/2, title_y, "UpgradePath", f_title, WHITE)

# --- tagline (wrapped, centered) ---
tagline_lines = [
    "Teach your AI coding agent to upgrade",
    "dependencies — without breaking your build.",
]
ty = title_y + 120
for line in tagline_lines:
    center_text(d, W/2, ty, line, f_tagline, GRAY)
    ty += 46

# --- terminal card ---
card_x0, card_y0 = PAD, ty + 50
card_x1, card_y1 = W - PAD, card_y0 + 560
d.rounded_rectangle([card_x0, card_y0, card_x1, card_y1], radius=18, fill=CARD_BG,
                     outline=(50, 50, 64), width=2)
d.rounded_rectangle([card_x0, card_y0, card_x1, card_y0 + 52], radius=18, fill=TITLEBAR)
d.rectangle([card_x0, card_y0 + 26, card_x1, card_y0 + 52], fill=TITLEBAR)  # square off bottom of titlebar
for i, c in enumerate([RED_DOT, YELLOW_DOT, GREEN_DOT]):
    cx = card_x0 + 28 + i * 26
    d.ellipse([cx, card_y0 + 18, cx + 15, card_y0 + 33], fill=c)
title_label = "npm outdated --json | classify_updates.py"
tlw = d.textlength(title_label, font=f_mono)
d.text((W/2 - tlw/2, card_y0 + 14), title_label, font=f_mono, fill=DIM)

lines = [
    ("DEPENDENCY UPDATE CLASSIFICATION", DIM, f_mono),
    ("", None, None),
    ("SAFE TO BATCH TOGETHER", DIM, f_mono),
    ("  [minor] lodash          4.17.15 -> 4.18.1", GREEN, f_mono_b),
    ("", None, None),
    ("MAJOR BUMPS — REVIEW CHANGELOG FIRST", DIM, f_mono),
    ("  [major] express         4.17.1  -> 5.3.0", YELLOW, f_mono_b),
    ("  [major] chalk           4.1.0   -> 6.0.1", YELLOW, f_mono_b),
    ("  [major] eslint          7.32.0  -> 10.16.0", YELLOW, f_mono_b),
    ("", None, None),
    ("Summary: 0 patch, 1 minor, 5 major flagged for review.", WHITE, f_mono),
]
ly = card_y0 + 90
for text, color, font in lines:
    if text:
        d.text((card_x0 + 36, ly), text, font=font, fill=color)
    ly += 38

# --- feature row ---
features = ["Changelog before code", "Safe batch upgrades", "Real test fixtures"]
fy = card_y1 + 48
total_w = sum(d.textlength(f"✓  {t}", font=f_feature) for t in features) + 70 * (len(features) - 1)
fx = W/2 - total_w/2
for t in features:
    label = f"✓  {t}"
    d.text((fx, fy), label, font=f_feature, fill=GOLD)
    fx += d.textlength(label, font=f_feature) + 70

# --- ecosystem pills ---
py = fy + 70
pills = [("npm · yarn · pnpm", True), ("pip · poetry", True), ("Cargo — soon", False), ("Go modules — soon", False)]
pill_gap = 18
widths = []
for label, ready in pills:
    w = d.textlength(label, font=f_pill) + 40
    widths.append(w)
total_pw = sum(widths) + pill_gap * (len(pills) - 1)
px = W/2 - total_pw/2
for (label, ready), w in zip(pills, widths):
    color = GOLD if ready else DIM
    d.rounded_rectangle([px, py, px + w, py + 46], radius=23, outline=color, width=2)
    tw = d.textlength(label, font=f_pill)
    d.text((px + w/2 - tw/2, py + 10), label, font=f_pill, fill=color)
    px += w + pill_gap

# --- call to action (fills the gap, no username/URL on the image itself) ---
cta_y = py + 110
center_text(d, W/2, cta_y, "★ Star it if it saves you a Monday.", f_feature, GOLD)
center_text(d, W/2, cta_y + 42, "PRs for Cargo, Go & Maven/Gradle welcome.", f_footer_s, GRAY)

# --- footer ---
foot_y = H - 110
d.line([(PAD, foot_y - 30), (W - PAD, foot_y - 30)], fill=(45, 45, 58), width=2)
center_text(d, W/2, foot_y, "Built by GenOS Team", f_footer_b, GOLD)
center_text(d, W/2, foot_y + 44, "SKILL.md for Claude Code, Hermes Agent & Cursor  ·  Link in post", f_footer_s, DIM)

img.save("/home/sbasi/projects/upgradepath/assets/linkedin-post.png")
print("saved", img.size)
