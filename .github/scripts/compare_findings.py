"""Print, as Markdown, how two `cwtools validate --report-type csv` reports differ."""

import csv
import sys
from collections import Counter

EXAMPLES = 20


def read(path):
    with open(path, encoding="utf-8", newline="") as report:
        return Counter(
            (
                row["code"],
                row["file"],
                int(row["line"]),
                row["severity"],
                row["message"],
            )
            for row in csv.DictReader(report)
        )


def by_code(findings):
    counts = Counter()
    for (code, *_), count in findings.items():
        counts[code] += count
    return counts


def examples(title, findings):
    if not findings:
        return
    print(f"\n### {title}\n\n```text")
    for code, file, line, severity, message in sorted(findings.elements())[:EXAMPLES]:
        print(f"{code} {severity} {file}:{line} {' '.join(message.split())}")
    if findings.total() > EXAMPLES:
        print(f"... and {findings.total() - EXAMPLES} more")
    print("```")


def main(before_path, after_path):
    before, after = read(before_path), read(after_path)
    added, removed = after - before, before - after
    print("## Effect on Millennium Dawn\n")
    print(
        f"{before.total()} findings before, {after.total()} after: "
        f"{added.total()} added, {removed.total()} removed."
    )
    if added or removed:
        print("\n| Code | Added | Removed |\n| --- | ---: | ---: |")
        new, gone = by_code(added), by_code(removed)
        for code in sorted(new.keys() | gone.keys()):
            print(f"| {code} | {new[code]} | {gone[code]} |")
    examples("Added", added)
    examples("Removed", removed)


if __name__ == "__main__":
    main(*sys.argv[1:])
