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


def render_g02_svg() -> bytes:
    lines = _svg_header("G02 — Money versus wealth")
    lines.append(_text(960, 90, "G02 — Money versus wealth", size=44, weight="700"))
    lines.append(_text(960, 145, "Money is one kind of asset, not the whole of wealth.",
                       size=34, fill="#374151"))

    # The enclosing box represents assets before subtracting debts.
    lines.append(_box(100, 205, 1720, 695, fill="#ffffff", stroke_width=5))
    lines.append(_text(960, 275, "Assets with economic value", size=44, weight="700"))
    lines.append(_text(960, 325, "Things you own or have a financial claim to",
                       size=34, fill="#374151"))

    # Money is included in assets rather than opposed to wealth.
    lines.append(_box(150, 365, 765, 480, fill="#e8f0fb", stroke="#0f172a"))
    lines.append(_text(532, 440, "Money", size=48, weight="700"))
    lines.append(_text(532, 503, "Generally accepted for payment", size=36))
    lines.append(_text(532, 553, "and used to quote prices", size=36))
    lines.append(_line(210, 605, 855, 605, stroke_width=2))
    lines.append(_text(532, 680, "Currency (notes and coins)", size=36))
    lines.append(_text(532, 750, "Spendable bank deposits", size=36))

    # Other assets can have value without being generally accepted money.
    lines.append(_box(1005, 365, 765, 480))
    lines.append(_text(1388, 440, "Other assets", size=48, weight="700"))
    lines.append(_text(1388, 503, "Valuable, but not generally", size=36))
    lines.append(_text(1388, 553, "used to make payments", size=36))
    lines.append(_line(1065, 605, 1710, 605, stroke_width=2))
    lines.append(_text(1388, 670, "Homes and real estate", size=36))
    lines.append(_text(1388, 735, "Shares in businesses", size=36))
    lines.append(_text(1388, 800, "Gift cards (restricted use)", size=36))

    lines.append(_text(960, 990, "Net wealth = total value of assets − debts.",
                       size=40, weight="700"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g02() -> bytes:
    text = """# G02 — Money versus wealth

## Section

Part I — I.2 Money versus wealth

## Purpose

Distinguish money from other assets, distinguish currency from money more
broadly, and introduce net wealth.

## Talk track

- “Money is an asset, but not every asset is money.”
- “Currency here means circulating notes and coins. Spendable bank deposits
  are another familiar form of money, even though they are recorded electronically.”
- “A home or shares in a business can have substantial economic value without
  being generally accepted as payment at a grocery store.”
- “A merchant gift card represents a restricted claim on the issuer;
  it is prepaid purchasing power, not generally accepted money.”
- “To estimate net wealth, subtract debts from the value of assets.
  Owning a home with a mortgage is different from owning it free of debt.”

## Diagram reading order

1. Read the enclosing assets box.
2. Compare the money and other assets boxes; both are inside assets.
3. Use the examples to distinguish currency from other money and
   generally accepted money from restricted purchasing power.
4. Finish with the net wealth formula.

## Caveats

- The boxes are conceptual; their areas do not represent quantities, proportions
  of anyone's wealth, investment recommendations or relative merits.
- Money can serve as a store of value imperfectly; other assets can also store
  value without serving as everyday money.
- Some assets take time or incur costs to sell. Asset values can change;
  gift cards depend on issuer terms and solvency.
- The division is illustrative rather than an exhaustive formal classification.
  Currency can have broader meanings in other contexts.
"""
    return text.encode("utf-8")


def _artifacts() -> tuple[tuple[str, bytes], ...]:
    return (
        ("G01.svg", render_g01_svg()),
        ("G01-notes.md", notes_g01()),
        ("G02.svg", render_g02_svg()),
        ("G02-notes.md", notes_g02()),
    )


def regenerate(root: Path) -> tuple[Path, ...]:
    diagrams = root / "diagrams"
    diagrams.mkdir(parents=True, exist_ok=True)

    outputs = []
    for filename, content in _artifacts():
        path = diagrams / filename
        path.write_bytes(content)
        outputs.append(path)
    return tuple(outputs)


def check(root: Path) -> None:
    for filename, expected in _artifacts():
        actual = (root / "diagrams" / filename).read_bytes()
        if actual != expected:
            raise ValueError(f"diagrams/{filename} is not deterministic or not up to date")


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
