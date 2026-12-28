"""Compare Config/script_documentation.json with the game's documentation.

The JSON is what tests/test_check_script_documentation.py checks the rules
against. It goes stale when the game's documentation markdown changes and
nobody copies it in again. Pass the documentation directory, or let this find
Millennium Dawn's resources/documentation or a Hearts of Iron IV install.
Run it from the repository root.
"""

import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / "Config" / "script_documentation.json"

FILES = {
    "effects": "effects_documentation.md",
    "triggers": "triggers_documentation.md",
    "modifiers": "modifiers_documentation.md",
    "dynamic_variables": "dynamic_variables_documentation.md",
    "script_math_functions": "script_math_functions.md",
}

SPAN = re.compile(r"</?span[^>]*>")
HEADING = re.compile(r"^(#{2,3}) (.+)$", re.MULTILINE)


def documentation_dir():
    """The directory the user named, or the first copy this machine has."""
    if len(sys.argv) > 2:
        sys.exit("usage: python3 tests/test_check_game_documentation.py [directory]")
    if len(sys.argv) == 2:
        path = Path(sys.argv[1])
        if not (path / FILES["effects"]).is_file():
            sys.exit(f"{path} has no {FILES['effects']}")
        return path
    if named := os.environ.get("HOI4_DOCUMENTATION"):
        path = Path(named)
        if not (path / FILES["effects"]).is_file():
            sys.exit(f"{path} has no {FILES['effects']}")
        return path
    steam = Path.home() / ".local/share/Steam/steamapps/common/Hearts of Iron IV"
    candidates = [
        ROOT / "game-documentation" / "resources" / "documentation",
        ROOT.parent / "Millennium-Dawn" / "resources" / "documentation",
        steam / "documentation",
    ]
    for path in candidates:
        if (path / FILES["effects"]).is_file():
            return path
    print("No game documentation found, so script_documentation.json was not compared.")
    print("Pass the documentation directory, or set HOI4_DOCUMENTATION.")
    raise SystemExit(0)


def comma_list(value):
    if not value:
        return []
    return [part.strip() for part in value.split(",")]


def sections(text, level):
    marks = "#" * level
    found = [match for match in HEADING.finditer(text) if match.group(1) == marks]
    for index, match in enumerate(found):
        end = found[index + 1].start() if index + 1 < len(found) else len(text)
        title = SPAN.sub("", match.group(2)).strip()
        yield title, text[match.end() : end]


def field(body, label):
    match = re.search(rf"^\* {re.escape(label)}:[ \t]*(.*)$", body, re.MULTILINE)
    if not match:
        return None
    return match.group(1).strip()


def normalize_description(text):
    """Drop the export wrapper. Indent and blank lines are not part of the text."""
    text = text.strip("\n")
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        text = text[1:-1]
    if text.startswith("![MD]\n"):
        text = text.removeprefix("![MD]\n")
    elif text.startswith("![MD]"):
        text = text.removeprefix("![MD]").lstrip("\n")
    lines = []
    blank = False
    for line in text.splitlines():
        if line.strip() == "```":
            continue
        line = line.strip()
        if not line:
            if blank or not lines:
                continue
            blank = True
        else:
            blank = False
        lines.append(line)
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def description_body(body):
    """The documentation under the scope lines, with nothing but the description."""
    lines = []
    started = False
    for line in body.splitlines():
        if not started:
            if line.startswith("* Supported "):
                continue
            if not line.strip():
                continue
            started = True
        lines.append(line)
    return normalize_description("\n".join(lines))


def scoped_entries(text):
    entries = {}
    for title, body in sections(text, 2):
        scopes = field(body, "Supported Scopes")
        if scopes is None:
            continue
        targets = field(body, "Supported Targets")
        description = description_body(body)
        if title in entries:
            sys.exit(f"{title} is documented twice")
        entries[title] = {
            "scopes": comma_list(scopes),
            "targets": comma_list(targets),
            "description": description,
        }
    return entries


def modifier_entries(text):
    entries = defaultdict(list)
    for title, body in sections(text, 2):
        number = re.search(r"^\* Number with (\d+) decimal places$", body, re.MULTILINE)
        boolean = re.search(r"^\* Boolean$", body, re.MULTILINE)
        if boolean:
            decimals = None
        elif number:
            decimals = int(number.group(1))
        else:
            continue
        members = field(body, "**Modified types**")
        entries[title].append(
            {
                "type": "bool" if boolean else "number",
                "decimals": decimals,
                "categories": comma_list(field(body, "**Categories**")),
                "desc": field(body, "**Description**") or "",
                "members": comma_list(members),
            }
        )
    return entries


def variable_entries(text):
    entries = {}
    for title, body in sections(text, 2):
        prefix = "Dynamic variables for scope "
        if not title.startswith(prefix):
            continue
        scope = title.removeprefix(prefix)
        pending_name = None
        pending = None
        for name, section in sections(body, 3):
            if name in {"Example", "Examples"} and pending is not None:
                pending = f"{pending}\n### {name}{section}"
                continue
            if pending_name:
                entries[f"{scope}.{pending_name}"] = variable_description(pending)
            pending_name, pending = name, section
        if pending_name:
            entries[f"{scope}.{pending_name}"] = variable_description(pending)
    return entries


def variable_description(section):
    lines = []
    started = False
    for line in section.splitlines():
        if not started:
            if line.startswith("* description:"):
                started = True
                lines.append(line.split(":", 1)[1].removeprefix(" "))
            continue
        if line.startswith("* "):
            break
        lines.append(line)
    return normalize_description("\n".join(lines))


def math_entries(text):
    entries = {}
    for title, body in sections(text, 2):
        if title == "Table of Content" or title.startswith("Script "):
            continue
        if not body.strip():
            continue
        entries[title] = normalize_description(body)
    return entries


def stored_scoped(entries):
    return {
        name: {
            "scopes": entry["supported_scope"],
            "targets": entry["supported_target"],
            "description": normalize_description(entry["description"]),
        }
        for name, entry in entries.items()
    }


def stored_modifiers(entries):
    grouped = defaultdict(list)
    for entry in entries:
        grouped[entry.get("name") or entry["groupname"]].append(
            {
                "type": entry["type"],
                "decimals": entry.get("decimal_places"),
                "categories": entry["categories"],
                "desc": entry.get("desc", ""),
                "members": entry.get("modifiers", []),
            }
        )
    return grouped


def stored_variables(entries):
    return {
        f"{scope}.{name}": normalize_description(value["description"])
        for scope, names in entries.items()
        for name, value in names.items()
    }


def stored_math(entries):
    return {name: normalize_description(text) for name, text in entries.items()}


def brief(value):
    text = json.dumps(value, ensure_ascii=False)
    if len(text) <= 180:
        return text
    return text[:180] + "..."


def compare_maps(kind, documented, stored):
    problems = []
    for name in sorted(set(documented) | set(stored)):
        if name not in stored:
            problems.append(f"{kind}: {name} is in the game documentation only")
            continue
        if name not in documented:
            problems.append(f"{kind}: {name} is in script_documentation.json only")
            continue
        left, right = documented[name], stored[name]
        if left == right:
            continue
        if not isinstance(left, dict) or not isinstance(right, dict):
            problems.append(
                f"{kind}: {name} is {brief(left)} in the game documentation "
                f"and {brief(right)} in script_documentation.json"
            )
            continue
        fields = sorted(set(left) | set(right))
        changed = [
            field_name
            for field_name in fields
            if left.get(field_name) != right.get(field_name)
        ]
        for field_name in changed:
            problems.append(
                f"{kind}: {name} {field_name} is {brief(left.get(field_name))} "
                f"in the game documentation and {brief(right.get(field_name))} "
                f"in script_documentation.json"
            )
    return problems


def compare_groups(kind, documented, stored):
    problems = []
    for name in sorted(set(documented) | set(stored)):
        left = sorted(documented.get(name, []), key=canonical)
        right = sorted(stored.get(name, []), key=canonical)
        if left == right:
            continue
        if not left or not right or len(left) != len(right):
            problems.append(
                f"{kind}: {name} has {len(left)} entries in the game documentation "
                f"and {len(right)} in script_documentation.json"
            )
            continue
        for index, (game, saved) in enumerate(zip(left, right, strict=True), 1):
            label = name if len(left) == 1 else f"{name} #{index}"
            for field_name in sorted(set(game) | set(saved)):
                if game.get(field_name) == saved.get(field_name):
                    continue
                problems.append(
                    f"{kind}: {label} {field_name} is {brief(game.get(field_name))} "
                    f"in the game documentation and {brief(saved.get(field_name))} "
                    f"in script_documentation.json"
                )
    return problems


def canonical(entry):
    return json.dumps(entry, sort_keys=True, ensure_ascii=False)


def main():
    directory = documentation_dir()
    saved = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    text = {
        kind: (directory / name).read_text(encoding="utf-8")
        for kind, name in FILES.items()
    }

    problems = []
    problems += compare_maps(
        "effects", scoped_entries(text["effects"]), stored_scoped(saved["effects"])
    )
    problems += compare_maps(
        "triggers", scoped_entries(text["triggers"]), stored_scoped(saved["triggers"])
    )
    problems += compare_groups(
        "modifiers",
        modifier_entries(text["modifiers"]),
        stored_modifiers(saved["modifiers"]),
    )
    problems += compare_maps(
        "variables",
        variable_entries(text["dynamic_variables"]),
        stored_variables(saved["dynamic_variables"]),
    )
    problems += compare_maps(
        "math functions",
        math_entries(text["script_math_functions"]),
        stored_math(saved["script_math_functions"]),
    )
    for problem in problems:
        print(problem)
    if problems:
        sys.exit(f"{len(problems)} differences from {directory}")
    print(f"script_documentation.json matches the game documentation in {directory}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
