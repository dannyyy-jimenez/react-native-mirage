"""Export original Android framebuffer PNGs after confirming each fixture page."""
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
import re
import subprocess
import sys
from threading import Thread
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

PAGES = ("structure", "typography", "components")


class CaptureServer(HTTPServer):
    page = PAGES[0]


class CapturePage(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/page":
            self.send_error(404)
            return
        payload = self.server.page.encode("ascii")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, _format, *_args):
        pass


def adb(*args):
    return subprocess.check_output(["adb", *args], timeout=30)


def accessibility():
    path = "/sdcard/mirage-window.xml"
    # uiautomator may exit successfully without replacing the file when the UI is busy.
    adb("shell", "rm", "-f", path)
    adb("shell", "uiautomator", "dump", path)
    xml = adb("exec-out", "cat", path)
    return xml, list(ET.fromstring(xml).iter("node"))


def label(node):
    return (node.get("text", "") + " " + node.get("content-desc", "")).strip()


def tap(node):
    left, top, right, bottom = map(int, re.findall(r"\d+", node.get("bounds", "")))
    adb("shell", "input", "tap", str((left + right) // 2), str((top + bottom) // 2))


def capture(page, output):
    deadline = time.monotonic() + (130 if page == PAGES[0] else 50)
    print(f"Waiting for native {page} sheet", flush=True)
    reopened = False
    latest_xml = None
    while time.monotonic() < deadline:
        try:
            latest_xml, nodes = accessibility()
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
                print(f"Captured unobstructed {page}", flush=True)
                return {"file": f"{page}.png", "sha256": hashlib.sha256(raw).hexdigest()}
            # Expo's translucent developer overlay dims the fixture background.
            adb("shell", "input", "tap", "590", "275")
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
    if latest_xml:
        (output / "capture-error.xml").write_bytes(latest_xml)
    raise RuntimeError(f"Timed out waiting for an unobstructed {page} fixture")


def main():
    output = Path(sys.argv[1])
    captures = []
    with CaptureServer(("127.0.0.1", 8794), CapturePage) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            for page in PAGES:
                server.page = page
                captures.append(capture(page, output))
        finally:
            server.shutdown()
            thread.join()
    report = {
        "androidRelease": adb("shell", "getprop", "ro.build.version.release").decode().strip(),
        "displaySize": adb("shell", "wm", "size").decode().strip(),
        "displayDensity": adb("shell", "wm", "density").decode().strip(),
        "captures": captures,
    }
    (output / "capture-metadata.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
