"""Check that `alias_name[x] = alias_match_left[x]` names one category on both sides.

Validation reads the left side and completion the right one. A mixed pair
passes every other check, and the editor offers the wrong names. Run this from
the repository root.
"""

import re
import sys
from pathlib import Path

CONFIG = Path("Config")

PAIR = re.compile(r"alias_name\[(.*?)\]\s*=\s*alias_match_left\[(.*?)\]")


def main():
    failed = False
    for path in sorted(CONFIG.rglob("*.cwt")):
        lines = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            for validated, offered in PAIR.findall(line.partition("#")[0]):
                if validated != offered:
                    print(
                        f"{path}:{number}: checks names of {validated}"
                        f" and offers those of {offered}"
                    )
                    failed = True
    if failed:
        return 1
    print("Every alias pair names one category.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
