"""Draw an original Wi-Fi symbol for the modeled iOS device preset."""
from pathlib import Path

from PIL import Image, ImageDraw

# Paint a generic Wi-Fi glyph at 4x the output density for smooth edges.
UPSAMPLE = 4
mask = Image.new("L", (66 * UPSAMPLE, 51 * UPSAMPLE))
draw = ImageDraw.Draw(mask)


def scaled(bounds):
    return tuple(round(value * UPSAMPLE) for value in bounds)


def arc(radius, stroke):
    from math import cos, radians, sin

    start, end = 222, 318
    x, y = 33, 44
    outer = radius + stroke / 2
    draw.arc(scaled((x - outer, y - outer, x + outer, y + outer)),
             start, end, fill=255, width=round(stroke * UPSAMPLE))
    for angle in (start, end):
        cx = x + radius * cos(radians(angle))
        cy = y + radius * sin(radians(angle))
        r = stroke / 2
        draw.ellipse(scaled((cx - r, cy - r, cx + r, cy + r)), fill=255)


arc(36, 8)
arc(20, 8)
draw.rounded_rectangle(scaled((26, 35, 40, 46)), radius=4 * UPSAMPLE, fill=255)
mask = mask.resize((66, 51), Image.Resampling.LANCZOS)
icon = Image.new("RGBA", mask.size, (0, 0, 0, 0))
icon.putalpha(mask)
icon.save(Path(__file__).with_name("wifi-ios.png"))
