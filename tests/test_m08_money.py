"""Offline checks for Part I, section I.2."""
import re
import unittest
from pathlib import Path

PART = Path(__file__).resolve().parents[1] / "part-1"


def check_money(source):
    outline = (PART / "OUTLINE.md").read_text(encoding="utf-8")
    row = re.search(r"^\| I\.2 Money versus wealth \| (\d+) \|$", outline, re.M)
    if not row:
        raise ValueError("Missing I.2 budget")
    blocks = re.split(r"^## ", source, flags=re.M)[1:]
    if len(blocks) != 5:
        raise ValueError("Expected five I.2 slide pairs")
    total = 0
    for number, block in enumerate(blocks, 1):
        key = f"I.2-{number:02}"
        title, body = block.split("\n", 1)
        duration = re.fullmatch(re.escape(key) + r" — ([1-9]\d*) s", title)
        if not duration:
            raise ValueError(f"Invalid ID or time for {key}")
        total += int(duration[1])
        fields = re.split(r"^### (.+)$", body, flags=re.M)
        expected = ["Screen", f"Notes {key}", "Objective", "Say", "Transition", "Sources"]
        if fields[1::2] != expected or fields[0].strip() or fields[4].strip():
            raise ValueError(f"Missing or mismatched fields for {key}")
        if any(not fields[i].strip() for i in (2, 6, 8, 10, 12)):
            raise ValueError(f"Empty field for {key}")
        if not re.search(r"\bLO-I-0[12]\b", fields[6]):
            raise ValueError(f"Missing I.2 objective for {key}")
        if "](https://" not in fields[12]:
            raise ValueError(f"Missing external reference for {key}")
    if total != 60 * int(row[1]):
        raise ValueError("I.2 time differs from approved outline")


class MoneyTests(unittest.TestCase):
    def test_BB_money_pairs(self):
        check_money((PART / "I.2.md").read_text(encoding="utf-8"))

    def test_WB_reject_damage(self):
        valid = "".join(
            f"## I.2-{n:02} — 60 s\n### Screen\nTitle\n### Notes I.2-{n:02}\n"
            "### Objective\nLO-I-01\n### Say\nWords\n### Transition\nNext\n"
            "### Sources\n[Example](https://example.org)\n"
            for n in range(1, 6)
        )
        check_money(valid)
        for old, new in [("60 s", "59 s"), ("60 s", "0 s"), ("Words", " "),
                         ("Notes I.2-01", "Notes I.2-02"), ("Title", ""),
                         ("I.2-05", "I.2-04"), ("### Say", "### Other"),
                         ("LO-I-01", "LO-I-03"), ("https://", "")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                check_money(valid.replace(old, new, 1))
