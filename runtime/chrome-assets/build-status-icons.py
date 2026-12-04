"""Rasterize Mirage's modeled status icons from original geometric primitives."""
from math import cos, sin
from pathlib import Path

from PIL import Image, ImageDraw

SUPERSAMPLE = 8


def scale(coordinates):
    return tuple(round(value * SUPERSAMPLE) for value in coordinates)


def save_icon(name, mask, size):
    icon = Image.new("RGBA", size)
    icon.putalpha(mask.resize(size, Image.Resampling.LANCZOS))
    icon.save(Path(__file__).with_name(name))


def wifi():
    size = (66, 51)
    mask = Image.new("L", scale(size))
    draw = ImageDraw.Draw(mask)

    def arc(y, x_radius, y_radius, sweep, width):
        points = []
        for step in range(65):
            angle = sweep * (step / 32 - 1)
            points.append(scale((33 + x_radius * sin(angle), y - y_radius * cos(angle))))
        draw.line(points, fill=255, width=round(width * SUPERSAMPLE), joint="curve")
        radius = width * SUPERSAMPLE / 2
        for x, y in (points[0], points[-1]):
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=255)

    arc(45, 36, 36, 0.75, 8)
    arc(44, 21.5, 19.5, 0.71, 8.25)
    dot = [scale(point) for point in ((26, 39.5), (33, 35.5), (40, 39.5), (33, 46.5))]
    draw.polygon(dot, fill=255)
    draw.line([*dot, dot[0]], fill=255, width=round(3.25 * SUPERSAMPLE), joint="curve")
    save_icon("wifi-ios.png", mask, size)


def battery():
    size = (8, 17)
    mask = Image.new("L", scale(size))
    draw = ImageDraw.Draw(mask)
    draw.pieslice(scale((-4.9, 1.4, 6.9, 15.4)), 270, 90, fill=255)
    save_icon("battery-ios.png", mask, size)


if __name__ == "__main__":
    wifi()
    battery()
