"""Generate deterministic conceptual diagrams as standalone SVG."""
from __future__ import annotations

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DIAGRAMS = ROOT / "diagrams"
WIDTH = 1920
HEIGHT = 1080


def _svg_header(title: str) -> list[str]:
    return [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title desc">',
        f'  <title id="title">{title}</title>',
        '  <desc id="desc">Audience-facing conceptual diagram for the Bitcoin presentation.</desc>',
        '  <rect x="0" y="0" width="1920" height="1080" fill="#ffffff"/>',
    ]


def _text(x: int, y: int, text: str, size: int = 32, weight: str = "400",
          anchor: str = "middle", fill: str = "#111111") -> str:
    return (
        f'  <text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" '
        f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
        f'fill="{fill}">{text}</text>'
    )


def _box(x: int, y: int, w: int, h: int, fill: str = "#f4f7fb",
         stroke: str = "#1f2937", rx: int = 24, ry: int = 24,
         stroke_width: int = 4) -> str:
    return (
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" ry="{ry}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"/>'
    )


def _line(x1: int, y1: int, x2: int, y2: int, stroke: str = "#4b5563",
          stroke_width: int = 4) -> str:
    return (
        f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{stroke}" stroke-width="{stroke_width}"/>'
    )


def render_g01_svg() -> bytes:
    lines: list[str] = _svg_header("G01 — Three functions of money")

    # Title
    lines.append(_text(960, 90, "G01 — Three functions of money", size=44, weight="700"))
    lines.append(_text(960, 135, "Money is useful because it performs three different jobs.", size=24, weight="400", fill="#374151"))

    # Central node
    lines.append(_box(760, 430, 400, 180, fill="#e8f0fb", stroke="#0f172a", stroke_width=5))
    lines.append(_text(960, 505, "Money", size=42, weight="700"))
    lines.append(_text(960, 550, "A tool for exchange,", size=24, weight="400", fill="#374151"))
    lines.append(_text(960, 580, "pricing, and saving", size=24, weight="400", fill="#374151"))

    # Left node
    lines.append(_line(760, 520, 470, 300))
    lines.append(_box(150, 180, 420, 240))
    lines.append(_text(360, 255, "Medium of Exchange", size=34, weight="700"))
    lines.append(_text(360, 315, "Used to buy and sell", size=26))
    lines.append(_text(360, 360, "Example: pay a grocery bill", size=24, fill="#374151"))

    # Top-right node
    lines.append(_line(1160, 500, 1440, 290))
    lines.append(_box(1330, 170, 450, 240))
    lines.append(_text(1555, 245, "Unit of Account", size=34, weight="700"))
    lines.append(_text(1555, 305, "Prices are quoted in it", size=26))
    lines.append(_text(1555, 350, "Example: bread costs 3 dollars", size=24, fill="#374151"))

    # Bottom-right node
    lines.append(_line(1135, 580, 1450, 770))
    lines.append(_box(1320, 700, 480, 240))
    lines.append(_text(1560, 775, "Store of Value", size=34, weight="700"))
    lines.append(_text(1560, 835, "Can carry purchasing power over time", size=24))
    lines.append(_text(1560, 880, "Example: save for next month", size=24, fill="#374151"))

    # Footer
    lines.append(_text(960, 1020, "A good money usually serves all three functions, but not always equally well.", size=22, fill="#4b5563"))

    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g01() -> bytes:
    text = """# G01 — Three functions of money

## Section

Part I — I.2 Money versus wealth

## Purpose

Explain that money has three distinct functions:

1. medium of exchange
2. unit of account
3. store of value

## Talk track

- “Money is not just cash in your pocket; it is a social tool that performs jobs.”
- “A medium of exchange helps us trade without barter.”
- “A unit of account gives us a common way to quote prices.”
- “A store of value helps us move purchasing power through time.”
- “An object can perform one function better than another. The three functions are related but not identical.”

## Diagram reading order

1. Start with the center: Money
2. Move to medium of exchange
3. Move to unit of account
4. Finish with store of value

## Caveats

- The diagram is conceptual, not a ranking.
- A thing may serve these functions imperfectly.
- Predictable supply is not the same as stable purchasing power.
"""
    return text.encode("utf-8")


def regenerate(root: Path) -> tuple[Path, ...]:
    diagrams = root / "diagrams"
    diagrams.mkdir(parents=True, exist_ok=True)

    g01_svg = diagrams / "G01.svg"
    g01_notes = diagrams / "G01-notes.md"

    g01_svg.write_bytes(render_g01_svg())
    g01_notes.write_bytes(notes_g01())
    return (g01_svg, g01_notes)


def check(root: Path) -> None:
    expected_svg = render_g01_svg()
    expected_notes = notes_g01()

    actual_svg = (root / "diagrams" / "G01.svg").read_bytes()
    actual_notes = (root / "diagrams" / "G01-notes.md").read_bytes()

    if actual_svg != expected_svg:
        raise ValueError("diagrams/G01.svg is not deterministic or not up to date")
    if actual_notes != expected_notes:
        raise ValueError("diagrams/G01-notes.md is not deterministic or not up to date")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    if args.check:
        check(ROOT)
    else:
        regenerate(ROOT)


if __name__ == "__main__":
    main()
