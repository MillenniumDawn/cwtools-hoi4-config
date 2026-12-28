"""Check that the rules cover everything Config/script_documentation.json lists.

Copy a newer script_documentation.json from the game's documentation folder into
Config, run this from the repository root, and it prints what the rules lack.
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

CONFIG = Path("Config")

# Names the documentation lists that need no rule. A name matches any entry it contains.
IGNORED = {
    "effects": [
        "career_profile_step_missiolini",
        "reseed_division_commander",
        # Listed with an empty description, and no base-game file calls it.
        "store_ref",
    ],
    "triggers": [
        "career_profile",
        "building_count_trigger",
        "resource_count_trigger",
        "ideology_support_trigger",
    ],
    "modifiers": [
        "<ModifierStatValue>_value_factor",
        "module_<EquipmentModule>_design_cost_factor",
    ],
    # The rules have no scope for aces. The others need a country, or a leader, whatever
    # the documentation says.
    "scopes": [
        "is_female in ace",
        "capture_by in any",
        "change_tag_from in any",
        "every_purchase_contract in any",
        "has_rule in any",
        "power_balance",
        "scientist in any",
    ],
}

# The scopes the rules call something else.
SCOPE_NAMES = {
    "COMBATANT": "combat",
    "INDUSTRIAL_ORG": "military_industrial_organization",
    "RAID_INSTANCE": "raid",
    "SPECIAL_PROJECT": "project",
}

# The math functions the documentation lists by symbol.
MATH_SYMBOLS = {">": "greater_than", "<": "less_than"}


def missing_aliases(names, category, rules):
    defined = set(re.findall(rf"alias\[{category}:(.*?)\]", rules))
    return [name for name in names if name not in defined]


def missing_scopes(documented, category, rules):
    """At least one form of a rule has to work in each scope of the documentation."""
    accepted = defaultdict(set)
    forms = rf"^((?:#.*\n)*)alias\[{category}:(.*?)\]"
    for options, name in re.findall(forms, rules, re.MULTILINE):
        scope = re.search(r"^## *scope = (.*)", options, re.MULTILINE)
        accepted[name].update(
            re.findall(r"\w+", scope[1].lower()) if scope else ["any"]
        )
        # A country's rules work on its characters.
        if "country" in accepted[name]:
            accepted[name].add("character")
    return [
        f"{name} in {scope}"
        for name, entry in documented.items()
        for scope in (SCOPE_NAMES.get(s, s.lower()) for s in entry["supported_scope"])
        if name in accepted and not accepted[name] & {scope, "any"}
    ]


def missing_modifiers(modifiers, rules):
    """A modifier needs a rule in each of its categories."""
    missing = set()
    for modifier in modifiers:
        name = modifier.get("name") or modifier["groupname"]
        # `<Building>` and the like stand for any name.
        pattern = ".*".join(re.escape(part) for part in re.split(r"<.*?>", name))
        for category in modifier["categories"]:
            if not re.search(rf"^\t#?{pattern} = {category}$", rules, re.MULTILINE):
                missing.add(f"{name} = {category}")
    return sorted(missing)


def missing_variables(scopes, rules):
    """`value[variable]` lists a variable that takes a target as `name@target`."""
    blocks = re.findall(
        r"^\tvalue\[variable\] = \{.*?^\t\}", rules, re.DOTALL | re.MULTILINE
    )
    lines = re.findall(r"\t\t([^#\n\t]+)", "\n".join(blocks))
    defined = {line.split("@")[0].strip() for line in lines}
    return [name for names in scopes.values() for name in names if name not in defined]


def find_missing(documentation, rules, modifier_rules):
    math = [MATH_SYMBOLS.get(f, f) for f in documentation["script_math_functions"]]
    missing = {
        "effects": missing_aliases(documentation["effects"], "effect", rules),
        "triggers": missing_aliases(documentation["triggers"], "trigger", rules),
        "scopes": missing_scopes(documentation["effects"], "effect", rules)
        + missing_scopes(documentation["triggers"], "trigger", rules),
        "math functions": missing_aliases(math, "mathexpr", rules),
        "modifiers": missing_modifiers(documentation["modifiers"], modifier_rules),
        "variables": missing_variables(documentation["dynamic_variables"], rules),
    }
    return {
        kind: [n for n in names if not any(i in n for i in IGNORED.get(kind, []))]
        for kind, names in missing.items()
    }


def main():
    documentation = json.loads(
        (CONFIG / "script_documentation.json").read_text(encoding="utf-8")
    )
    rules = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(CONFIG.rglob("*.cwt"))
    )
    modifier_rules = (CONFIG / "modifiers.cwt").read_text(encoding="utf-8")

    missing = find_missing(documentation, rules, modifier_rules)
    for kind, names in missing.items():
        for name in names:
            print(f"{kind} without a rule: {name}")
    if any(missing.values()):
        return 1
    print("The rules cover the script documentation.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
