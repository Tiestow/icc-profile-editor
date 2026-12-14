"""Fail closed and distinguish advisory findings from incomplete scans."""

import json
import subprocess
import sys

failed = False
for path in sys.argv[1:]:
    result = subprocess.run(
        [
            "pip-audit",
            "--strict",
            "--disable-pip",
            "--no-deps",
            "-r",
            path,
            "-f",
            "json",
        ],
        stdout=subprocess.PIPE,
    )
    try:
        packages = json.loads(result.stdout)["dependencies"]
        if not packages or any("skip_reason" in p for p in packages):
            raise ValueError
        findings = [(p["name"], v["id"]) for p in packages for v in p["vulns"]]
        if findings:
            failed = True
            print(f"::error::{path} has known vulnerabilities {findings}")
        elif result.returncode:
            raise ValueError
        else:
            print(f"{path} passed advisory checks for {len(packages)} packages")
    except (ValueError, TypeError, KeyError):
        failed = True
        print(f"::error::{path} advisory service unavailable or scan incomplete")
sys.exit(int(failed))
