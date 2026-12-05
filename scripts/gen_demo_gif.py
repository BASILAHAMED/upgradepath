#!/usr/bin/env python3
"""Generate assets/demo.gif: a terminal-recording-style GIF built entirely
from REAL output captured by actually running UpgradePath's npm-upgrade
scripts against its own test fixture (see demo_output.txt, captured via
`npm outdated --json | python3 scripts/classify_updates.py` in a real
npm install of the fixture). No output here is invented.
"""
from PIL import Image, ImageDraw, ImageFont
import textwrap

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_SIZE = 16
LINE_H = 23
PAD_X = 22
PAD_TOP = 52
WIDTH = 760

BG = (24, 24, 34)
TITLEBAR = (38, 38, 50)
FG = (223, 227, 235)
PROMPT = (126, 231, 135)
CMD = (255, 255, 255)
DIM = (140, 146, 160)
YELLOW = (240, 200, 110)
GREEN = (120, 220, 140)
RED = (240, 110, 110)
CYAN = (110, 200, 240)

font = ImageFont.truetype(FONT_PATH, FONT_SIZE)
font_b = ImageFont.truetype(FONT_BOLD, FONT_SIZE)

# (text, color, bold?) -- None text = blank line
CMD1 = "cd skills/npm-upgrade/test-fixtures"
CMD2 = "npm outdated --json | python3 ../scripts/classify_updates.py"

SCRIPT = [
    ("prompt", "", None),
    ("cmd", "", None),
    ("blank", "", None),
    ("line", "========================================================================", DIM),
    ("line", "DEPENDENCY UPDATE CLASSIFICATION", FG),
    ("line", "========================================================================", DIM),
    ("blank", "", None),
    ("line", "SAFE TO BATCH TOGETHER (patch + minor \u2014 backward compatible by semver)", DIM),
    ("line", "------------------------------------------------------------------------", DIM),
    ("line", "  [minor] lodash                              4.17.15 -> 4.18.1", GREEN),
    ("blank", "", None),
    ("line", "MAJOR BUMPS \u2014 UPGRADE EACH SEPARATELY, REVIEW CHANGELOG BEFORE UPGRADING", DIM),
    ("line", "------------------------------------------------------------------------", DIM),
    ("line", "  [major] axios        0.21.1 -> 1.22.0   (pre-1.0.0 \u2014 extra caution)", YELLOW),
    ("line", "  [major] chalk        4.1.0  -> 6.0.1", YELLOW),
    ("line", "  [major] eslint       7.32.0 -> 10.16.0", YELLOW),
    ("line", "  [major] express      4.17.1 -> 5.3.0", YELLOW),
    ("line", "  [major] mkdirp       0.5.1  -> 3.0.1    (pre-1.0.0 \u2014 extra caution)", YELLOW),
    ("blank", "", None),
    ("line", "  >>> For every package above: read its CHANGELOG/release notes", CYAN),
    ("line", "  >>> between the current and target version, and grep this", CYAN),
    ("line", "  >>> codebase for usage of its exports BEFORE upgrading.", CYAN),
    ("line", "  >>> See references/breaking-change-detection.md.", CYAN),
    ("blank", "", None),
    ("line", "========================================================================", DIM),
    ("line", "Summary: 0 patch, 1 minor, 5 major, 0 downgrade, 0 unparseable.", FG),
    ("line", "========================================================================", DIM),
]

PROMPT_CHAR = "$ "
total_content_lines = len(SCRIPT) - 2
HEIGHT = PAD_TOP + 40 + LINE_H * (total_content_lines + 6)

def new_canvas():
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, WIDTH, 40], fill=TITLEBAR)
    for i, c in enumerate([RED, YELLOW, GREEN]):
        d.ellipse([18 + i * 22, 14, 18 + i * 22 + 12, 26], fill=c)
    title = "GenOS Team — upgradepath — zsh"
    tw = d.textlength(title, font=font)
    d.text(((WIDTH - tw) / 2, 11), title, font=font, fill=DIM)
    return img, d

frames = []
durations = []

def draw_typed_line(d, y, cmd_full, typed_chars, cursor_on, trailing_cursor_only=False):
    d.text((PAD_X, y), PROMPT_CHAR, font=font_b, fill=PROMPT)
    px = PAD_X + d.textlength(PROMPT_CHAR, font=font_b)
    shown = cmd_full[:typed_chars]
    d.text((px, y), shown, font=font_b, fill=CMD)
    px += d.textlength(shown, font=font_b)
    if cursor_on:
        d.rectangle([px + 2, y + 2, px + 10, y + FONT_SIZE + 2], fill=CMD)
    return y + LINE_H

def render_state(cmd1_chars, cmd2_chars, revealed_lines, cursor_on):
    img, d = new_canvas()
    y = PAD_TOP
    # first command line (cd ...) -- fully shown once cmd1 typing phase is done
    y = draw_typed_line(d, y, CMD1, cmd1_chars, cursor_on and cmd2_chars is None and cmd1_chars < len(CMD1))
    if cmd2_chars is not None:
        y += LINE_H * 0.4
        y = draw_typed_line(d, y, CMD2, cmd2_chars, cursor_on and cmd2_chars < len(CMD2))
    y += LINE_H * 0.6
    for idx in range(revealed_lines):
        kind, text, color = SCRIPT[idx + 2]
        if kind == "blank":
            y += LINE_H
            continue
        d.text((PAD_X, y), text, font=font, fill=color or FG)
        y += LINE_H
    if cursor_on and revealed_lines >= total_content_lines:
        y += LINE_H * 0.3
        draw_typed_line(d, y, "", 0, True)
    return img

# 1. type the first command (cd into the fixture dir)
for i in range(0, len(CMD1) + 1, 2):
    frames.append(render_state(i, None, 0, True))
    durations.append(16)
for blink in range(2):
    frames.append(render_state(len(CMD1), None, 0, blink % 2 == 0))
    durations.append(160)

# 2. type the second command (the real pipe we actually ran)
for i in range(0, len(CMD2) + 1, 2):
    frames.append(render_state(len(CMD1), i, 0, True))
    durations.append(16)

# 3. brief pause after command typed
for blink in range(3):
    frames.append(render_state(len(CMD1), len(CMD2), 0, blink % 2 == 0))
    durations.append(220)

# 4. reveal output lines progressively (this is the REAL captured output)
for n in range(1, total_content_lines + 1):
    frames.append(render_state(len(CMD1), len(CMD2), n, False))
    durations.append(55)

# 5. hold on final frame with blinking cursor for a few beats
for blink in range(5):
    frames.append(render_state(len(CMD1), len(CMD2), total_content_lines, blink % 2 == 0))
    durations.append(450)

frames[0].save(
    "/home/sbasi/projects/upgradepath/assets/demo.gif",
    save_all=True,
    append_images=frames[1:],
    duration=durations,
    loop=0,
    optimize=False,
)
print(f"wrote {len(frames)} frames, size {frames[0].size}")
