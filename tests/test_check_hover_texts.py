r"""Check the `###` texts above the rules, which the editor shows on hover.

Every effect and trigger needs one. Its lines go from top to bottom, and a new
line is a new `###` line, not `\n`. Run this from the repository root.
"""

import re
import sys
from pathlib import Path

CONFIG = Path("Config")

# Aliases that are not an effect or trigger of the game.
IGNORED = {
    "effect:AND",
    "effect:NOT",
    "effect:OR",
    "effect:scope_field",
    "effect:<scripted_effect>",
    "trigger:scope_field",
    "trigger:<scripted_trigger>",
}


def rules_with_text(lines):
    """Yield the line number of each rule, the rule and the `###` lines above it."""
    text = []
    for number, line in enumerate(lines, 1):
        line = line.strip()
        if line.startswith("###"):
            text.append(line)
        elif line and not line.startswith("#"):
            yield number, line, text
            text = []


def is_upside_down(text):
    """An example that closes a block before it opens one is written bottom to top."""
    depth = 0
    for line in text:
        depth += line.count("{") - line.count("}")
        if depth < 0:
            return True
    return False


def problems(lines):
    for number, rule, text in rules_with_text(lines):
        alias = re.match(r"alias\[((?:effect|trigger):.*?)\]", rule)
        if alias and not text and alias[1] not in IGNORED:
            yield number, f"{alias[1]} has no ### text"
        if is_upside_down(text):
            yield number, "the ### text above is upside down"
        if any(r"\n" in line for line in text):
            yield number, r"the ### text above has a literal \n"


def main():
    failed = False
    for path in sorted(CONFIG.rglob("*.cwt")):
        for number, problem in problems(path.read_text(encoding="utf-8").splitlines()):
            print(f"{path}:{number}: {problem}")
            failed = True
    if failed:
        return 1
    print("Every effect and trigger has a readable text.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
