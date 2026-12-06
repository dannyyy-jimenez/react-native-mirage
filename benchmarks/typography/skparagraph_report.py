# SPDX-License-Identifier: MIT
"""Build a portable index into the A/B/C evidence archive."""

from collections import Counter
import json
import shutil
from pathlib import Path
from statistics import mean


LABELS = {"latest-main": "Integrated main · native inputs unchanged", "a-default": "A · Default Fantom", "b-policy": "B · Platform policy",
          "c-skparagraph": "C0 · SkParagraph", "android-padding": "Android font padding",
          "font-leading": "Registered-font leading", "ios-width": "iOS measurement width",
          "hybrid": "Script-selective dispatch", "registered-font-route": "Script and registered-font dispatch",
          "integrated": "Registered-font route and metric policies", "production": "Production candidate", "native": "Native reference",
          "raster-control": "Stock raster", "group-clip": "Grouped rounded clipping",
          "image-coverage": "Image edge coverage", "combined": "Both raster policies"}


def load(path):
    return json.loads(path.read_text()) if path.is_file() else {}



def summaries(output, modes):
    suites = {}
    for platform in ("ios", "android"):
        for suite in ("Frozen", "Multilingual"):
            rows = []
            for mode in modes:
                root = output / mode
                if suite == "Frozen":
                    report = load(root / "frozen" / platform / "comparison/results.json")
                    scores = [row["updated"] for row in report.get("rows", [])]
                    exact_lines = None
                else:
                    report = load(root / f"paragraph-{platform}" / "native-comparison.json")
                    cases = report.get("cases", [])
                    scores = [row["comparison"] for row in cases]
                    exact_lines = sum(row.get("lineBreaksEqual") is True for row in cases) if cases else None
                counts = Counter(row["status"] for row in scores)
                measured = [row for row in scores if row["status"] == "measured"]
                lpips = [row["lpips"]["value"] for row in measured
                         if row.get("lpips", {}).get("status") == "measured"]
                rows.append({"mode": mode, "counts": counts, "total": len(scores),
                             "ssim": mean(row["ssim"] for row in measured) if measured else None,
                             "lpips": mean(lpips) if lpips else None, "exactLines": exact_lines})
            suites[f"{suite} {platform}"] = rows
    return suites

def render_index(output, summary):
    scenes = {}
    timing = load(output / "timing-summary.json").get("rows", [])
    paragraph_cases = load(Path("fixtures/typography/paragraph/cases.json")).get("cases", [])
    persisted = {"device": "Device control", "same-font-ios": "Matched font · iOS",
                 "same-font-android": "Matched font · Android", "custom-weights": "Named Lato weights · iOS",
                 "paragraph-ios": "Multilingual paragraph · iOS", "paragraph-android": "Multilingual paragraph · Android",
                 "milestone-zero-device": "Frozen Milestone 0 device"}

    if "ios-width" in summary["captures"]:
        persisted["ios-width-control"] = "iOS intrinsic-width diagnostic"

    def path(relative):
        target = output / relative
        if target.is_file() and target.resolve().is_relative_to(output.resolve()):
            return target.relative_to(output).as_posix()
        return None

    def score(relative, row):
        result = {**row, "heatmap": path(relative / row["heatmap"]) if row.get("heatmap") else None}
        if "changedPixelFraction" not in result and result.get("totalPixels"):
            result["changedPixelFraction"] = result["changedPixels"] / result["totalPixels"]
        return result

    for name, title in persisted.items():
        fixture = "device" if name == "milestone-zero-device" else name
        reference_row = summary.get("paragraphReferences", {}).get(name, {})
        native_png = path(Path("native") / f"{name}.png")
        scene = {"title": title, "native": {"png": native_png,
                 "status": "captured" if native_png else "unmeasured", "reason": reference_row.get("reason")},
                 "variants": {}, "cases": [case["id"] for case in paragraph_cases] if name.startswith("paragraph-") else []}
        if name == "milestone-zero-device":
            scene["native"]["label"] = "Milestone 0 Fantom"
        for mode, captures in summary["captures"].items():
            relative = Path(mode) / fixture
            info = captures.get(fixture, {"status": "failed"})
            paragraph = load(output / relative / "native-comparison.json")
            if paragraph.get("cases") and not scene["cases"]:
                scene["cases"] = [row["case"] for row in paragraph["cases"]]
            metric = paragraph.get("reference") if paragraph else info.get("milestone0" if name == "milestone-zero-device" else "native")
            metrics = {row["case"]: score(relative, {
                **row["comparison"], "rendererCoverage": row["rendererCoverage"], "cohort": row.get("cohort"),
                "lineBreaksEqual": row["lineBreaksEqual"], "nativeGeometry": row["nativeGeometry"],
                "mirageGeometry": row["mirageGeometry"], "baselineDeviation": row.get("baselineDeviation"),
                "lineCountDelta": row.get("lineCountDelta"),
                "ink": row.get("ink"), "inkBoundsConvention": paragraph.get("inkBoundsConvention"),
                "coverageReason": row.get("coverageReason"),
                "exactFaceControl": {**row["exactFaceControl"], "comparison": score(relative, row["exactFaceControl"]["comparison"])}
                if row.get("exactFaceControl") else None,
            }) for row in paragraph.get("cases", [])}
            scene["variants"][mode] = {
                "png": path(relative / "first.png"), "status": info["status"], "reason": info.get("reason"),
                "comparison": score(relative, metric) if metric else {},
                "caseMetrics": metrics, "diagnostics": info.get("diagnostics", []),
            }
        scenes[name] = scene

    for platform in ("ios", "android"):
        for mode in summary["captures"]:
            relative = Path(mode) / "frozen" / platform
            manifest = load(output / relative / "captures/captures.json")
            fidelity = load(output / relative / "comparison/results.json")
            for fixture in manifest.get("fixtures", []):
                label = fixture["id"]
                key = f"frozen-{platform}-{label}"
                scene = scenes.setdefault(key, {
                    "title": f"Frozen {platform} · {label}", "variants": {},
                    "native": {"status": "unmeasured"}, "cases": [],
                })
                native, capture = (fixture["captures"].get(key, {}) for key in (platform, "mirage"))
                if native.get("png") and not scene["native"].get("png"):
                    native_png = path(relative / "captures" / native["png"])
                    if native_png:
                        scene["native"] = {"png": native_png, "status": "captured"}
                metrics = {
                    row["region"]: score(relative / "comparison", {**row["updated"], "cohort": row["cohort"]})
                    for row in fidelity.get("rows", []) if row["fixture"] == label
                }
                scene["cases"] = [r["id"] for r in fixture["regions"] if r["kind"] == "content"]
                scene["variants"][mode] = {
                    "status": capture.get("status", "unmeasured"), "reason": capture.get("reason"),
                    "png": path(relative / "captures" / capture["png"]) if capture.get("png") else None,
                    "caseMetrics": metrics,
                }
    effects = load(output / "effects/effects.json")
    for name, suite in effects.get("suites", {}).items():
        relative = Path("effects") / name
        variants = {}
        for mode, variant in suite["variants"].items():
            key = "raster-control" if mode == "control" else mode
            metrics = {row["case"]: score(relative, row) for row in suite["cases"] if row["mode"] == mode}
            variants[key] = {"status": variant["status"], "png": path(relative / f"{mode}.png"),
                             "comparison": variant.get("fullScreen", {}), "caseMetrics": metrics}
        scenes[f"effects-{name}"] = {
            "title": f"Native raster · {name}", "native": {"png": path(relative / "native.png"), "status": "captured"},
            "variants": variants, "modes": list(variants),
            "cases": list(dict.fromkeys(row["case"] for row in suite["cases"])),
        }

    registry = []
    if "integrated" in summary["captures"]:
        root = Path.cwd().resolve()
        folder = output / "research-evidence"
        registry_path = (root / "benchmarks/production/registry.json" if "production" in summary["captures"]
                         else Path(__file__).with_name("research_registry.json"))
        for experiment in load(registry_path).get("experiments", []):
            files = []
            for relative in experiment.get("evidence", []):
                source = (root / relative).resolve()
                if not source.is_file() or not source.is_relative_to(root):
                    continue
                target = folder / source.relative_to(root)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                files.append({"name": source.name, "url": path(target.relative_to(output))})
            registry.append({**experiment, "evidence": files})

    payload = json.dumps({"labels": LABELS, "modes": list(summary["captures"]), "scenes": scenes, "timing": timing, "registry": registry,
                          "summaries": summaries(output, summary["captures"]) if registry else {}}, ensure_ascii=False).replace("<", "\\u003c")
    template = Path(__file__).with_name("skparagraph_report.html").read_text()
    (output / "report.html").write_text(template.replace("/* EVIDENCE_DATA */", payload, 1))
