"""Offline checks for the Part I opening. Editorial review remains manual."""
import re
import unittest
from pathlib import Path

PART = Path(__file__).resolve().parents[1] / "part-1"


def check_opening(source):
    row = re.search(r"^\| I\.1 Introduction and objectives \| (\d+) \|$",
                    (PART / "OUTLINE.md").read_text(encoding="utf-8"), re.M)
    if not row:
        raise ValueError("Missing outline budget")
    blocks = re.split(r"^## ", source, flags=re.M)[1:]
    if len(blocks) != 2:
        raise ValueError("Expected two opening slides")
    total = 0
    for number, block in enumerate(blocks, 1):
        key = f"I.1-{number:02}"
        title, body = block.split("\n", 1)
        duration = re.fullmatch(re.escape(key) + r" — ([1-9]\d*) s", title)
        if not duration:
            raise ValueError("Invalid slide ID or time")
        total += int(duration[1])
        fields = re.split(r"^### (.+)$", body, flags=re.M)
        if fields[1::2] != ["Screen", f"Notes {key}", "Objective", "Say", "Transition"]:
            raise ValueError("Missing or mismatched slide fields")
        if any(not fields[i].strip() for i in (2, 6, 8, 10)):
            raise ValueError("Empty slide or notes")
    if total != 60 * int(row[1]):
        raise ValueError("Opening does not match outline budget")


class OpeningTests(unittest.TestCase):
    def test_BB_opening_pairs(self):
        path = PART / "I.1.md"
        self.assertTrue(path.is_file(), "Missing I.1 slide and note pairs")
        check_opening(path.read_text(encoding="utf-8"))

    def test_WB_reject_damage(self):
        pair = ("## I.1-01 — 60 s\n### Screen\nTitle\n### Notes I.1-01\n"
                "### Objective\nGoal\n### Say\nWords\n### Transition\nNext\n")
        valid = pair + pair.replace("-01", "-02")
        check_opening(valid)
        for old, new in [("60 s", "59 s"), ("60 s", "0 s"), ("Words", " "),
                         ("Title", ""), ("Notes I.1-01", "Notes I.1-02"),
                         ("-02", "-01"), ("### Transition", "### Extra")]:
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                check_opening(valid.replace(old, new))
