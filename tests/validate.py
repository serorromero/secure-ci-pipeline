#!/usr/bin/env python3
"""Offline validation: workflow structure, Dockerfile basics, honesty rules.

Runs anywhere with PyYAML; no network, no Docker, no cloud account.
"""

import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAILURES = []


def check(condition, message):
    if condition:
        print(f"ok   {message}")
    else:
        FAILURES.append(message)
        print(f"FAIL {message}")


def load_yaml(path):
    with open(path) as fh:
        return yaml.safe_load(fh)


def triggers(workflow):
    # PyYAML parses the bare key `on` as boolean True (YAML 1.1).
    return workflow.get("on", workflow.get(True, {}))


# --- reusable workflow structure -------------------------------------------
pipeline = load_yaml(ROOT / ".github/workflows/secure-pipeline.yml")
call = triggers(pipeline).get("workflow_call", {})
check("image-name" in call.get("inputs", {}), "reusable workflow takes an image-name input")
check(call["inputs"]["push"]["type"] == "boolean", "push input is boolean (publish is opt-in)")
check(pipeline.get("permissions") == {"contents": "read"},
      "top-level permissions are contents:read only")

jobs = pipeline.get("jobs", {})
for job in ("secret-scan", "iac-scan", "build-scan-sign"):
    check(job in jobs, f"pipeline has a {job} job")
check(set(jobs["build-scan-sign"].get("needs", [])) == {"secret-scan", "iac-scan"},
      "image build waits for secret and IaC scans")
perms = jobs["build-scan-sign"].get("permissions", {})
check(perms.get("id-token") == "write" and perms.get("packages") == "write",
      "publish job holds exactly the signing/push permissions it needs")

steps_text = (ROOT / ".github/workflows/secure-pipeline.yml").read_text()
for tool in ("gitleaks", "checkov", "trivy", "sbom-action", "cosign sign", "cosign attest"):
    check(tool in steps_text, f"pipeline runs {tool}")
check("soft_fail: true" not in steps_text, "no soft-fail gates in the pipeline")

# --- caller workflow ---------------------------------------------------------
ci = load_yaml(ROOT / ".github/workflows/ci.yml")
check(ci["jobs"]["pipeline"]["uses"].endswith("secure-pipeline.yml"),
      "this repo's CI calls the reusable pipeline")
check("main" in str(ci["jobs"]["pipeline"]["with"]["push"]),
      "publishing is gated to pushes on main")

# --- Dockerfile --------------------------------------------------------------
dockerfile = (ROOT / "Dockerfile").read_text()
check("USER app" in dockerfile, "image runs as a non-root user")
check("HEALTHCHECK" in dockerfile, "image defines a healthcheck")
from_line = next(l for l in dockerfile.splitlines() if l.startswith("FROM "))
check(":latest" not in from_line and ":" in from_line, "base image is pinned, not :latest")

# --- honesty rules -----------------------------------------------------------
readme = (ROOT / "README.md").read_text()
check("Portfolio demonstration project" in readme, "README carries the portfolio disclaimer")
check("not affiliated with any employer" in readme, "README disclaims employer affiliation")

banned = ["centurion", "accenture", "jpmorgan", "alsco", "clearance", "top secret"]
offenders = []
for path in ROOT.rglob("*"):
    if path.is_dir() or path == pathlib.Path(__file__) or ".git" in path.parts:
        continue
    try:
        text = path.read_text(errors="strict").lower()
    except (UnicodeDecodeError, OSError):
        continue
    for word in banned:
        if word in text:
            offenders.append(f"{path.relative_to(ROOT)}: {word}")
check(not offenders, f"no employer or sensitive wording anywhere {offenders or ''}")

print()
if FAILURES:
    print(f"{len(FAILURES)} check(s) failed")
    sys.exit(1)
print("All validation checks passed.")
