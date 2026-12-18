#!/usr/bin/env python3
"""Generate CycloneDX 1.5 container SBOM (OS dpkg + Python packages) from qemws-eda:sprint1."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


CONTAINER_PROBE = r"""
import datetime, importlib.metadata as md, json, subprocess
pkgs = subprocess.check_output(["dpkg-query", "-W", "-f=${Package}\t${Version}\n"], text=True).splitlines()
py_pkgs = [(d.metadata["Name"], d.version) for d in md.distributions()]
comps = []
for row in pkgs:
    if "\t" in row:
        name, ver = row.split("\t", 1)
        comps.append({"type": "operating-system", "name": name, "version": ver, "purl": f"pkg:deb/ubuntu/{name}@{ver}"})
for name, ver in sorted(py_pkgs, key=lambda x: x[0].lower()):
    comps.append({"type": "library", "name": name, "version": ver, "purl": f"pkg:pypi/{name.lower()}@{ver}"})
sbom = {
    "bomFormat": "CycloneDX",
    "specVersion": "1.5",
    "version": 1,
    "metadata": {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "component": {"type": "container", "name": "qemws-eda", "version": "sprint1"},
    },
    "components": comps,
}
print(json.dumps(sbom, indent=2))
"""


def main() -> int:
    out_path = Path(__file__).resolve().parent.parent / "hardware" / "pdr_evidence" / "security" / "docker_image_sbom.cdx.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        ["docker", "run", "--rm", "-i", "qemws-eda:sprint1", "python3", "-"],
        input=CONTAINER_PROBE,
        text=True,
        capture_output=True,
        timeout=60,
    )
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        return proc.returncode
    data = json.loads(proc.stdout)
    out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Wrote {out_path} ({len(data['components'])} components)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
