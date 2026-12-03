"""Export original Android framebuffer PNGs after confirming each fixture page."""
import hashlib
import io
import json
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

PAGES = ("structure", "typography", "components")


def adb(*args):
    return subprocess.check_output(["adb", *args], timeout=30)


def accessibility():
    adb("shell", "uiautomator", "dump", "/sdcard/mirage-window.xml")
    xml = adb("exec-out", "cat", "/sdcard/mirage-window.xml")
    return list(ET.fromstring(xml).iter("node"))


def label(node):
    return (node.get("text", "") + " " + node.get("content-desc", "")).strip()


def advance(nodes):
    button = next(node for node in nodes if "Next fidelity page" in label(node)
                  or label(node) == "Next page")
    tap(button)


def tap(node):
    left, top, right, bottom = map(int, re.findall(r"\d+", node.get("bounds", "")))
    adb("shell", "input", "tap", str((left + right) // 2), str((top + bottom) // 2))


def capture(page, output):
    deadline = time.monotonic() + (130 if page == PAGES[0] else 50)
    reopened = False
    while time.monotonic() < deadline:
        try:
            nodes = accessibility()
        except (subprocess.SubprocessError, ET.ParseError):
            time.sleep(2)
            continue
        if any("Fidelity / " + page in label(node) for node in nodes):
            raw = adb("exec-out", "screencap", "-p")
            with Image.open(io.BytesIO(raw)) as image:
                if image.format != "PNG" or image.size != (1206, 2622):
                    raise RuntimeError(f"Unexpected Android screenshot: {image.format} {image.size}")
                background = image.convert("RGB").getpixel((1, 1300))
            if background == (243, 246, 251):
                (output / f"{page}.png").write_bytes(raw)
                if page != PAGES[-1]:
                    advance(nodes)
                return {"file": f"{page}.png", "sha256": hashlib.sha256(raw).hexdigest()}
            # Expo's translucent developer overlay dims the fixture background.
            adb("shell", "input", "tap", "590", "275")
        elif page != PAGES[0] and any(
            "Fidelity / " + PAGES[PAGES.index(page) - 1] in label(node) for node in nodes
        ):
            advance(nodes)
        else:
            consent = next((node for node in nodes if label(node) in {"Continue", "Got it", "Allow"}), None)
            if consent is not None:
                tap(consent)
            elif page == PAGES[0] and not reopened and any("Enter URL manually" in label(node) for node in nodes):
                adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d",
                    "exp://127.0.0.1:8793/--/", "host.exp.exponent")
                reopened = True
        time.sleep(2)
    (output / "capture-error.png").write_bytes(adb("exec-out", "screencap", "-p"))
    raise RuntimeError(f"Timed out waiting for an unobstructed {page} fixture")


def main():
    output = Path(sys.argv[1])
    captures = [capture(page, output) for page in PAGES]
    report = {
        "androidRelease": adb("shell", "getprop", "ro.build.version.release").decode().strip(),
        "displaySize": adb("shell", "wm", "size").decode().strip(),
        "displayDensity": adb("shell", "wm", "density").decode().strip(),
        "captures": captures,
    }
    (output / "capture-metadata.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
