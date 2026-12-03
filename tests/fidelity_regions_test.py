import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw


path = Path(__file__).resolve().parents[1] / "benchmarks" / "fidelity" / "compare.py"
spec = importlib.util.spec_from_file_location("mirage_fidelity", path)
compare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare)


class FidelityRegionsTest(unittest.TestCase):
    def test_separates_chrome_and_keeps_unsupported_regions_in_denominator(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            canvas = Image.new("RGB", (32, 48), "white")
            canvas.save(root / "reference.png")
            ImageDraw.Draw(canvas).rectangle((0, 0, 31, 7), fill="black")
            canvas.save(root / "candidate.png")
            manifest = {
                "schemaVersion": 1,
                "fixtures": [{
                    "id": "fixture",
                    "regions": [
                        {"id": "top", "kind": "system-chrome", "rectPx": [0, 0, 32, 8]},
                        {"id": "body", "kind": "content", "rectPx": [0, 12, 32, 20]},
                        {"id": "unsupported", "kind": "content", "rectPx": [0, 32, 32, 8]},
                        {"id": "out-of-bounds", "kind": "content", "rectPx": [0, 46, 32, 8]},
                    ],
                    "captures": {
                        "ios": {"status": "captured", "png": "reference.png"},
                        "mirage": {
                            "status": "captured", "png": "candidate.png",
                            "regions": {"unsupported": {"status": "unsupported", "reason": "test adapter"}},
                        },
                    },
                }],
            }
            source = root / "manifest.json"
            source.write_text(json.dumps(manifest))
            compare.run(source, root / "report", None)
            report = json.loads((root / "report/results.json").read_text())
            rows = {
                row.get("region", "full-frame"): row
                for row in report["comparisons"]
                if row["referenceSource"] == "ios" and row["renderer"] == "mirage"
            }
            self.assertEqual(rows["body"]["changedPixels"], 0)
            self.assertEqual(rows["body"]["ssim"], 1.0)
            self.assertEqual(rows["top"]["changedPixels"], 256)
            self.assertEqual(rows["full-frame"]["changedPixels"], 256)
            self.assertEqual(rows["unsupported"]["status"], "unsupported")
            self.assertEqual(rows["unsupported"]["rendererReason"], "test adapter")
            self.assertEqual(rows["out-of-bounds"]["status"], "invalid-region")
            summary = next(
                row for row in report["summaries"]
                if row["referenceSource"] == "ios" and row["renderer"] == "mirage"
                and row["regionKind"] == "content"
            )
            self.assertEqual(summary["sampleCount"], 3)
            self.assertEqual(summary["statusCounts"], {"measured": 1, "unsupported": 1, "invalid-region": 1})


if __name__ == "__main__":
    unittest.main()
