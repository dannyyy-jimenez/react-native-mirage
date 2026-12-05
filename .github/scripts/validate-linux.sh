#!/usr/bin/env bash
set -euo pipefail

out=$(realpath -m -- "${1:?expected validation output directory}")
mkdir -p "$out"
python="${MIRAGE_PYTHON:-python3}"
status=0

check() {
  local name=$1
  shift
  if ! "$@" 2>&1 | tee "$out/$name.log"; then
    printf '::error::%s failed\n' "$name"
    status=1
  fi
}

check canonical-provenance "$python" - "$out" <<'PYTHON'
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

output = Path(sys.argv[1])
runtime = {}
for config in ("DEBUG", "RELEASE"):
    native = output / f"build-metadata-{config}.txt"
    runtime[config.lower()] = {
        "metadata": native.read_text(),
        "sha256": hashlib.sha256(native.read_bytes()).hexdigest(),
    }
report = {
    "mirageCommit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
    "system": platform.platform(),
    "cpu": subprocess.check_output(["lscpu"], text=True),
    "node": subprocess.check_output(["node", "--version"], text=True).strip(),
    "python": sys.version,
    "runtimeBuilds": runtime,
    "frozenMilestone0": "b4e36efc19a6c5447d506617102dcbc78d112cb2",
    "previousIntegration": "34698940dd42366c2cdd3d85f860a92760982f13",
    "flags": {"publicFidelity": "retained fast Release", "chrome": "transparent",
              "textPolicy": "original", "coldAndWarmPerformance": "separate scenarios"},
}
(output / "canonical-environment.json").write_text(json.dumps(report, indent=2) + "\n")
PYTHON
check viewport-tests node --test tests/device-render.test.mjs
check preview-encoding env MIRAGE_BASELINE_RELEASE_DIR="$MIRAGE_FANTOM_DEBUG_DIR" node --test tests/preview-encoding.test.mjs
check persistent-protocol node --test tests/persistent-session.test.mjs
for fixture in simple primitives device; do
  check "$fixture-first" scripts/render.sh "$out/$fixture.png" "$fixture"
  check "$fixture-repeat" scripts/render.sh "$out/$fixture-repeat.png" "$fixture"
done

check external-render env MIRAGE_RENDER_MODE=component MIRAGE_PIXEL_DENSITY=1 \
  MIRAGE_COMPONENT_SIZE=160x80 scripts/render.sh "$out/external-component.png" \
  tests/fixtures/external-component
check external-pixels "$python" - "$out/external-component.png" <<'PY'
import sys
from PIL import Image

with Image.open(sys.argv[1]) as image:
    rgba = image.convert("RGBA")
    assert rgba.size == (160, 80), rgba.size
    assert rgba.getpixel((1, 1)) == (21, 71, 105, 255)
    assert any(color == (255, 255, 255, 255) for color in rgba.getdata())
PY

cp artifacts/iphone-16-pro-native-ios27.png "$out/ios-reference.png"
"$python" - "$out" <<'PY'
import json
import sys
from pathlib import Path

output = Path(sys.argv[1])
fixtures = []
for name in ("simple", "primitives", "device"):
    expected = (f"{name}.png", f"{name}-repeat.png")
    missing = [path for path in expected if not (output / path).is_file()]
    captures = {
        "mirage": {
            "status": "failed",
            "reason": "Missing capture(s): " + ", ".join(missing),
        } if missing else {
            "status": "captured",
            "png": expected[0],
            "repeats": [expected[1]],
        }
    }
    if name == "device":
        captures["ios"] = {"status": "captured", "png": "ios-reference.png"}
    fixtures.append({"id": name, "captures": captures})
(output / "captures.json").write_text(json.dumps({"schemaVersion": 1, "fixtures": fixtures}, indent=2))
PY

check fidelity "$python" benchmarks/fidelity/compare.py "$out/captures.json" "$out/fidelity"
check milestone-zero "$python" - "$out" <<'PYTHON'
import sys
from pathlib import Path
sys.path.insert(0, "benchmarks/fidelity")
from compare import run

out = Path(sys.argv[1])
import json
cases = []
for name, historical in (("simple", "simple"), ("primitives", "primitives"), ("device", "iphone-16-pro")):
    cases.append({"id": name, "captures": {
        "fantom": {"status": "captured", "png": str(Path(f"artifacts/{historical}.png").resolve())},
        "mirage": {"status": "captured", "png": f"{name}.png"},
    }})
manifest = out / "milestone-zero-captures.json"
manifest.write_text(json.dumps({"schemaVersion": 1, "fixtures": cases}))
run(manifest, out / "milestone-zero-comparison", None)
PYTHON
check fidelity-gates "$python" - "$out/fidelity/results.json" <<'PY'
import json
import sys
from pathlib import Path

report = json.loads(Path(sys.argv[1]).read_text())
renders = [capture for capture in report["captures"] if capture["source"] == "mirage"]
assert len(renders) == 3
for capture in renders:
    assert capture["status"] == "captured", capture
    assert capture["determinism"]["identical"] is True, capture

comparison = next(row for row in report["comparisons"]
                  if row["fixture"] == "device" and row["referenceSource"] == "ios"
                  and row["renderer"] == "mirage")
assert comparison["status"] == "measured", comparison
print(f"Device SSIM against the checked-in iOS reference: {comparison['ssim']:.4f}")
PY

node - "$out/benchmark-config.json" <<'NODE'
const fs = require('node:fs');
const files = ['metro-cold', 'render-process', 'render-concurrent', 'render-warm', 'device-density'];
const scenarios = files.flatMap(file => {
  const {scenarios} = JSON.parse(fs.readFileSync(`benchmarks/${file}.json`, 'utf8'));
  return scenarios.map(scenario => ({
    ...scenario,
    samples: Math.max(2, scenario.concurrency ?? 1),
    buildConfiguration: file === 'metro-cold' ? scenario.buildConfiguration
      : 'Mirage reusable workflow Debug Fantom runtime; see build-metadata-DEBUG.txt',
  }));
});
fs.writeFileSync(process.argv[2], JSON.stringify({scenarios}, null, 2) + '\n');
NODE
check benchmarks node benchmarks/run.mjs "$out/benchmark-config.json" "$out/benchmark-results.json"
check persistent-device env MIRAGE_PREVIEW_ENCODING=baseline \
  node benchmarks/run.mjs benchmarks/persistent-device.json "$out/persistent-device.json"
node - "$out/fast-preview-config.json" <<'NODE'
const fs = require('node:fs');
const {scenarios} = JSON.parse(fs.readFileSync('benchmarks/persistent-device.json', 'utf8'));
const release = scenarios.filter(scenario => scenario.argv.at(-1) === 'release');
if (!release.length) throw new Error('No Release persistent benchmark scenarios');
for (const scenario of release) scenario.name += ', fast preview';
fs.writeFileSync(process.argv[2], JSON.stringify({scenarios: release}, null, 2) + '\n');
NODE
check fast-preview env MIRAGE_PREVIEW_ENCODING=fast \
  node benchmarks/run.mjs "$out/fast-preview-config.json" "$out/fast-preview.json"
check persistent-reload-recovery env MIRAGE_VERIFY_RELOAD_FAILURE=1 \
  node benchmarks/session-incremental.cjs "$out/reloaded.png" 2
check persistent-lifecycle node benchmarks/run.mjs benchmarks/persistent-lifecycle.json "$out/persistent-lifecycle.json"
check persistent-pool node benchmarks/run.mjs benchmarks/persistent-pool.json "$out/persistent-pool.json"

exit "$status"
