"""Capture the original Android typography specimen framebuffer."""

import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "android"))
from capture import accessibility, adb, label, tap


def main(output):
    deadline = time.monotonic() + 140
    latest_xml = None
    while time.monotonic() < deadline:
        try:
            latest_xml, nodes = accessibility()
        except (subprocess.SubprocessError, ET.ParseError):
            time.sleep(2)
            continue
        labels = {label(node) for node in nodes}
        if {"ligatures", "mixed-direction", "no-font-padding"} <= labels:
            raw = adb("exec-out", "screencap", "-p")
            with Image.open(io.BytesIO(raw)) as image:
                if image.format != "PNG" or image.size != (1206, 2622):
                    raise RuntimeError(f"Unexpected Android screenshot: {image.format} {image.size}")
                background = image.convert("RGB").getpixel((1, 1300))
            if background == (243, 246, 251):
                (output / "android.png").write_bytes(raw)
                (output / "capture-metadata.json").write_text(json.dumps({
                    "androidRelease": adb("shell", "getprop", "ro.build.version.release").decode().strip(),
                    "density": adb("shell", "wm", "density").decode().strip(),
                    "pngSha256": hashlib.sha256(raw).hexdigest(),
                }, indent=2) + "\n")
                print("Captured unobstructed native Android typography", flush=True)
                return
            adb("shell", "input", "tap", "590", "275")
        elif "Pixel Launcher isn't responding" in labels:
            close_launcher = next((node for node in nodes if label(node) == "Close app"), None)
            if close_launcher is not None:
                tap(close_launcher)
        else:
            consent = next((node for node in nodes if label(node) in {"Continue", "Got it", "Allow"}), None)
            if consent is not None:
                tap(consent)
        time.sleep(2)
    (output / "capture-error.png").write_bytes(adb("exec-out", "screencap", "-p"))
    if latest_xml:
        (output / "capture-error.xml").write_bytes(latest_xml)
    raise RuntimeError("Timed out waiting for the native Android typography specimen")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
