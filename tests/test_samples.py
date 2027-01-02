"""Validate the sample mod and compare every finding with its `# expect` comments.

Usage: python3 tests/test_samples.py [path to the cwtools CLI]
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "tests" / "samples"
EXPECT = re.compile(r"# expect((?: CW\d+)+)\s*$")


def expected_findings():
    expected = Counter()
    script = (
        p
        for p in (SAMPLES / "mod").rglob("*")
        if p.suffix in {".txt", ".gui", ".gfx", ".asset"}
    )
    for path in sorted((*script, *(SAMPLES / "mod" / "map").glob("*.map"))):
        file = path.relative_to(ROOT).as_posix()
        before = expected.total()
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if match := EXPECT.search(line):
                expected.update((file, number, code) for code in match[1].split())
            elif "# expect" in line:
                sys.exit(f"{file}:{number}: write it as `# expect CW263`")
        # A file that the rules never check looks the same as a file with no mistakes.
        if expected.total() == before:
            sys.exit(f"{file}: add at least one mistake with an `# expect` comment")
    return expected


def reported_findings(cwtools):
    with tempfile.TemporaryDirectory() as temp:
        config, report = Path(temp, "empty.toml"), Path(temp, "report.json")
        config.touch()
        subprocess.run(
            [cwtools, "validate", "--quiet", "--game", "hoi4"]
            + ["--directory", SAMPLES / "mod"]
            + ["--vanilla", SAMPLES / "vanilla", "--no-vanilla-cache"]
            + ["--rules", ROOT / "Config", "--config", config, "--fail-on", "none"]
            + ["--report-type", "json-detailed", "--output-file", report],
            # The report names files relative to the workspace on GitHub, else to this.
            cwd=ROOT,
            check=True,
        )
        rows = json.loads(report.read_text(encoding="utf-8"))["diagnostics"]
    findings, messages = Counter(), {}
    for row in rows:
        key = (row["file"], row.get("startLine", 1), row["code"])
        findings[key] += 1
        messages[key] = row["message"]
    return findings, messages


def main():
    expected = expected_findings()
    reported, messages = reported_findings(sys.argv[1] if sys.argv[1:] else "cwtools")
    problems = [
        (key, f"{key[2]} is not expected here: {messages[key]}")
        for key in (reported - expected).elements()
    ] + [
        (key, f"{key[2]} is expected here but was not reported")
        for key in (expected - reported).elements()
    ]
    for (file, line, _), text in sorted(problems):
        print(f"{file}:{line}: {text}")
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::error file={file},line={line}::{text}")
    if problems:
        sys.exit(f"{len(problems)} differences from the samples")
    print(f"All {expected.total()} expected findings were reported, and no others.")


if __name__ == "__main__":
    main()
