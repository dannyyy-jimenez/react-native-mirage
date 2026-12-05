"""Verify and save the original public paragraph framebuffer on Android."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from PIL import Image


repo = Path(__file__).resolve().parents[3]
shared_path = repo / "reference/android/capture.py"
FIXTURE_SOURCES = (
    "fixtures/typography/paragraph/index.js",
    "fixtures/typography/paragraph/cases.json",
    "reference/typography/paragraph/App.js",
)
spec = importlib.util.spec_from_file_location("android_capture", shared_path)
android = importlib.util.module_from_spec(spec)
spec.loader.exec_module(android)

SIZE = (1206, 2622)
BACKGROUND = (242, 245, 249)
MARKER = (24, 105, 76)
APP_REGION = (0, 225, 1206, 2412)


def screenshot():
    raw = android.adb("exec-out", "screencap", "-p")
    with Image.open(io.BytesIO(raw)) as image:
        if image.format != "PNG" or image.size != SIZE:
            raise RuntimeError(f"Unexpected Android framebuffer: {image.format} {image.size}")
        return raw, image.convert("RGB")


def fixture_visible(image):
    return image.getpixel((1, 1300)) == BACKGROUND and image.getpixel((72, 252)) == MARKER


def main():
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    metro = output / "metro.log"
    deadline = time.monotonic() + 180
    reopened = False
    latest_xml = b""
    print("Waiting for font registration and all native paragraph callbacks", flush=True)
    while time.monotonic() < deadline:
        log = metro.read_text() if metro.is_file() else ""
        events = {}
        for line in log.splitlines():
            if "MIRAGE_PARAGRAPH " in line:
                value = json.JSONDecoder().raw_decode(line.partition("MIRAGE_PARAGRAPH ")[2])[0]
                events.setdefault(value["id"], set()).add(value["kind"])
        has_callbacks = len(events) == 10 and all(kinds == {"layout", "lines"} for kinds in events.values())
        if has_callbacks and "MIRAGE_PARAGRAPH_PROFILE " in log:
            raw, frame = screenshot()
            if fixture_visible(frame):
                next_raw, next_frame = screenshot()
                if fixture_visible(next_frame) and frame.crop(APP_REGION).tobytes() == next_frame.crop(APP_REGION).tobytes():
                    (output / "android.png").write_bytes(raw)
                    (output / "android.log").write_text("\n".join(
                        line for line in log.splitlines()
                        if "MIRAGE_PARAGRAPH " in line or "MIRAGE_PARAGRAPH_PROFILE " in line
                    ) + "\n")
                    report = {
                        "pngSha256": hashlib.sha256(raw).hexdigest(),
                        "repeatedPngSha256": hashlib.sha256(next_raw).hexdigest(),
                        "repeatedAppContentExact": True,
                        "displaySize": android.adb("shell", "wm", "size").decode().strip(),
                        "displayDensity": android.adb("shell", "wm", "density").decode().strip(),
                        "osRelease": android.adb("shell", "getprop", "ro.build.version.release").decode().strip(),
                        "callbacksSha256": hashlib.sha256((output / "android.log").read_bytes()).hexdigest(),
                        "sourceSha256": {
                            name: hashlib.sha256((repo / name).read_bytes()).hexdigest()
                            for name in FIXTURE_SOURCES
                        },
                    }
                    (output / "android-capture-metadata.json").write_text(json.dumps(report, indent=2) + "\n")
                    print("Captured the unobstructed Android paragraph sheet", flush=True)
                    return
            else:
                # Expo's translucent menu dims these markers.
                android.adb("shell", "input", "tap", "590", "275")
        try:
            latest_xml, nodes = android.accessibility()
            consent = next((node for node in nodes if android.label(node) in {"Continue", "Got it", "Allow"}), None)
            if consent is not None:
                android.tap(consent)
            elif not reopened and any("Enter URL manually" in android.label(node) for node in nodes):
                android.adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d",
                            "exp://127.0.0.1:8793/--/", "host.exp.exponent")
                reopened = True
        except (subprocess.SubprocessError, ET.ParseError):
            pass
        time.sleep(2)
    (output / "capture-error.png").write_bytes(android.adb("exec-out", "screencap", "-p"))
    if latest_xml:
        (output / "capture-error.xml").write_bytes(latest_xml)
    raise RuntimeError("Timed out waiting for the unobstructed native paragraph fixture")


if __name__ == "__main__":
    main()
