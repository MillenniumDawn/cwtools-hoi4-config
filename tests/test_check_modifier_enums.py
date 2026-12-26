"""Check that the modifier enums in Config/modifiers.cwt match its modifiers.

Variables such as `modifier@army_morale` read the three enums at the end of that
file. After changing a modifier, run this from the repository root with `--write`
to rebuild them.
"""

import re
import sys
from pathlib import Path

MODIFIERS = Path("Config/modifiers.cwt")

# Which enum a category goes to. Every other category goes to GENERAL.
ENUM_OF_CATEGORY = {
    "unit_leader": "leader_modifiers_enum",
    "army": "unit_modifiers_enum",
}
GENERAL = "general_modifiers_enum"


def rebuild(text):
    enums = {name: {} for name in (GENERAL, *ENUM_OF_CATEGORY.values())}
    for name, category in re.findall(r"^\t([^ #\t]+) = (\w+)", text, re.MULTILINE):
        if name.startswith("enum["):
            continue
        # A dict keeps the order and drops the repeats.
        enums[ENUM_OF_CATEGORY.get(category, GENERAL)][name.lower()] = None

    for enum, names in enums.items():
        start = f"\tenum[{enum}] = {{\n"
        head, rest = text.split(start)
        tail = rest[rest.index("\t}") :]
        text = head + start + "".join(f"\t\t{name}\n" for name in names) + tail
    return text


def main():
    current = MODIFIERS.read_text(encoding="utf-8")
    rebuilt = rebuild(current)
    if "--write" in sys.argv[1:]:
        MODIFIERS.write_text(rebuilt, encoding="utf-8", newline="\n")
    elif current != rebuilt:
        print(f"The enums in {MODIFIERS} are out of date.")
        print(f"Run: python3 {sys.argv[0]} --write")
        return 1
    print("The modifier enums are up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
