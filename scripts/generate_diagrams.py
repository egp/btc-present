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


def render_g03_svg() -> bytes:
    lines = _svg_header("G03 — Ownership, custody, possession and control")
    lines.append(_text(960, 90, "G03 — Ownership, custody, possession and control",
                       size=44, weight="700"))
    lines.append(_text(960, 145, "Four different questions about the same asset.",
                       size=34, fill="#374151"))

    # Headings for aligned comparisons.
    lines.append(_text(120, 230, "Concept", size=34, weight="700", anchor="start"))
    lines.append(_text(520, 230, "Key question", size=34, weight="700", anchor="start"))
    lines.append(_text(1185, 230, "Your car at a repair shop", size=34,
                       weight="700", anchor="start"))

    rows = (
        ("Ownership", ("Who has legal ownership", "of the asset?"),
         ("You own the car.",)),
        ("Custody", ("Who is entrusted with", "safekeeping?"),
         ("The shop looks after", "the car.")),
        ("Possession", ("Who physically holds", "the asset?"),
         ("The shop physically", "holds the car.")),
        ("Control", ("Who can actually use,", "move or transfer it?"),
         ("A mechanic with the key", "can move the car.")),
    )

    for i, (label, question, example) in enumerate(rows):
        y = 260 + 165 * i
        lines.append(_box(90, y, 1740, 145,
                          fill="#e8f0fb" if i % 2 == 0 else "#f4f7fb",
                          stroke_width=2, rx=18, ry=18))
        lines.append(_line(485, y + 18, 485, y + 127, stroke_width=2))
        lines.append(_line(1150, y + 18, 1150, y + 127, stroke_width=2))
        lines.append(_text(120, y + 87, label, size=40, weight="700", anchor="start"))
        for j, line in enumerate(question):
            lines.append(_text(520, y + 62 + j * 43, line,
                               size=36, anchor="start"))
        first_y = y + 84 if len(example) == 1 else y + 62
        for j, line in enumerate(example):
            lines.append(_text(1185, first_y + j * 43, line,
                               size=36, anchor="start"))

    lines.append(_text(960, 1000, "Practical control does not establish legal ownership.",
                       size=38, weight="700"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g03() -> bytes:
    text = """# G03 — Ownership, custody, possession and control

## Section

Part I — I.5 Where is wealth stored?

## Purpose

Distinguish four concepts that can apply to the same asset. Use the
familiar example of an owner's car left at a repair shop; then connect
the distinctions to tangible assets and financial records.

## Talk track

- “You still own your car when you leave it at a repair shop.”
- “Custody asks who is entrusted with looking after the car.”
- “Possession asks who physically holds it. The shop has both custody
  and physical possession in this example.”
- “Control asks who can practically use, move or transfer an asset.
  A mechanic with the working key can move the car; that ability
  alone does not give the mechanic ownership or unlimited permission.”
- “These roles can coincide or be divided among different people.
  The ability to act may depend on contracts, permissions or systems.”
- “For real estate, occupancy, legal title and the practical ability
  to enter or use a property are not necessarily the same.”
- “A bank deposit is normally a claim on a bank, not a pile of specific
  banknotes held aside for you. You can request payments subject to
  the account's terms; the bank administers the account and executes
  eligible payments.”
- “With Bitcoin, the ability to authorize a spend is distinct from
  legal entitlement to the funds. We will return to custody and
  signing authority later.”

## Diagram reading order

1. Read ownership and custody: legal rights versus safekeeping.
2. Read possession: physical holding in the car example.
3. Read control: practical ability to act.
4. Emphasize that the terms are related but not interchangeable.

## Caveats

- The repair-shop comparison is illustrative, not a statement about
  the legal terms or liabilities of every repair arrangement.
- Physical possession does not map literally to intangible financial
  claims or distributed ledger records.
- Custody arrangements, ownership rights and practical control can vary.
  A person's ability to authorize a transaction does not by itself
  prove legal ownership.
- The diagram does not describe the attendees' holdings or recommend
  any custody arrangement.
"""
    return text.encode("utf-8")


def render_g04_svg() -> bytes:
    lines = _svg_header("G04 — Centralized versus distributed ledgers")
    lines.append(_text(960, 90, "G04 — Centralized versus distributed ledgers",
                       size=44, weight="700"))
    lines.append(_text(960, 145, "Who checks the records and decides which updates are valid?",
                       size=34, fill="#374151"))

    # Two parallel panels with the same visual scale.
    lines.append(_box(80, 190, 850, 710, fill="#ffffff", stroke_width=3))
    lines.append(_box(990, 190, 850, 710, fill="#ffffff", stroke_width=3))
    lines.append(_text(505, 250, "Centralized ledger", size=42, weight="700"))
    lines.append(_text(1415, 250, "Distributed ledger (Bitcoin)", size=42, weight="700"))

    # All clients connect to one logical authority. Secondary copies are
    # controlled by that institution, not independently authoritative peers.
    for x1, y1, x2, y2 in (
        (250, 410, 370, 460),
        (505, 410, 505, 460),
        (760, 410, 640, 460),
    ):
        lines.append(_line(x1, y1, x2, y2, stroke_width=4))

    for x, label in ((140, "Client A"), (395, "Client B"), (650, "Client C")):
        lines.append(_box(x, 315, 220, 95, stroke_width=3))
        lines.append(_text(x + 110, 375, label, size=36, weight="700"))

    # Dashed connections show copies, not client access or peer validation.
    for x1, y1, x2, y2 in ((390, 600, 305, 690), (620, 600, 705, 690)):
        lines.append(
            f'  <line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            'stroke="#4b5563" stroke-width="4" stroke-dasharray="12 8"/>'
        )
    lines.append(_box(285, 460, 440, 140, fill="#e8f0fb",
                      stroke="#0f172a", stroke_width=5))
    lines.append(_text(505, 515, "Institution", size=40, weight="700"))
    lines.append(_text(505, 565, "Authoritative ledger", size=33))
    lines.append(_text(505, 656, "Copies", size=32, fill="#374151"))

    for x, label, purpose in (
        (140, "Shadow DB", "Replica"),
        (540, "Backup DB", "Recovery copy"),
    ):
        lines.append(_box(x, 690, 330, 120, fill="#f4f7fb", stroke_width=3))
        lines.append(_text(x + 165, 738, label, size=37, weight="700"))
        lines.append(_text(x + 165, 785, purpose, size=32))

    lines.append(_text(505, 860, "Clients rely on the institution's record.",
                       size=34, fill="#374151"))

    # Full nodes exchange information over peer links and validate independently.
    # Links are illustrative; Bitcoin is not a four-node full mesh.
    for x1, y1, x2, y2 in (
        (1375, 380, 1455, 380),
        (1220, 445, 1220, 645),
        (1610, 445, 1610, 645),
        (1375, 710, 1455, 710),
        (1490, 445, 1340, 645),
    ):
        lines.append(_line(x1, y1, x2, y2, stroke_width=4))

    for x, y, label in (
        (1065, 315, "Full node A"), (1455, 315, "Full node B"),
        (1065, 645, "Full node C"), (1455, 645, "Full node D"),
    ):
        lines.append(_box(x, y, 310, 130, fill="#e8f0fb",
                          stroke="#0f172a", stroke_width=3))
        lines.append(_text(x + 155, y + 51, label, size=37, weight="700"))
        lines.append(_text(x + 155, y + 100, "Validates updates", size=32))

    lines.append(_text(1415, 838, "Full nodes independently verify updates",
                       size=34, fill="#374151"))
    lines.append(_text(1415, 876, "and maintain their own ledger views.",
                       size=34, fill="#374151"))

    lines.append(_text(960, 990,
                       "A ledger can have many copies and still be centrally controlled.",
                       size=36, weight="700"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g04() -> bytes:
    text = """# G04 — Centralized versus distributed ledgers

## Section

Part I — I.6 Trust

Part II — II.2 Blockchain and distributed nodes

## Purpose

Contrast a centralized record authority with independent validation
in Bitcoin. The distinction is authority, not merely how many
computers or copies of the records exist.

## Talk track

- “A ledger is a record of transactions or balances.”
- “On the left, the clients rely on the institution to maintain its
  authoritative record. The institution can operate many computers,
  backup systems and internal verification procedures. The dashed
  links show a shadow database (replica) and a backup database
  (recovery copy), both under the same institution's authority.”
- “On the right, Bitcoin full nodes exchange transactions, blocks and
  other network messages. Each independently applies its consensus
  rules and maintains a ledger view of the valid chain it selects.”
- “Full nodes can temporarily have different valid views, for example
  when they have received different blocks. Shared rules and selection
  of the valid chain with the greatest accumulated proof of work
  help the network converge; node count is not a voting mechanism.”
- “The connections show information exchange, not permission to spend.
  A wallet's signing credentials are a separate matter.”
- “Institutional arrangements may provide dispute resolution and
  legal protections. Bitcoin reduces reliance on a central record
  keeper, but introduces other dependencies and responsibilities.”

## Diagram reading order

1. Read the central institution and its authoritative ledger.
2. Trace the three client links to that institution.
3. Follow the dashed links to the shadow and backup databases; these
   are copies under one authority, not independent record authorities.
4. Compare the peer links and independently validating full nodes.
5. Emphasize that many copies alone do not establish decentralization.

## Caveats

- The panels are conceptual, not network censuses or measured topologies.
- Institutions can replicate ledgers; one logical authority need not
  correspond to a single server or physical location. A replica and
  a recovery backup need not have identical freshness or purposes.
  Either may reside off-site or support recovery/failover without
  becoming an independently authoritative peer. The dashed links
  are conceptual copies, not a specific replication protocol.
- Bitcoin nodes need not all connect directly to each other or be
  operated by independent legal entities. Pruned full nodes validate
  the chain without retaining every historical block indefinitely.
- Independent validation does not mean each full node creates blocks,
  that everyone can spend the same funds, or that validation is a
  majority vote by node count. Mining and chain selection follow later.
- The diagram does not imply zero trust, instant network agreement,
  or immunity from outages, censorship attempts or software defects.
"""
    return text.encode("utf-8")


def render_g05_svg() -> bytes:
    lines = _svg_header("G05 — Bitcoin network roles")
    lines.append(_text(960, 90, "G05 — Bitcoin network roles", size=44, weight="700"))
    lines.append(_text(960, 145, "How transaction and block information moves between roles.",
                       size=34, fill="#374151"))

    def arrow(x1, y1, x2, y2):
        # Explicit SVG arrowheads avoid external resources and marker references.
        if y1 == y2 and x1 != x2:
            direction = 1 if x2 > x1 else -1
            base = x2 - 18 * direction
            points = ((x2, y2), (base, y2 - 10), (base, y2 + 10))
        elif x1 == x2 and y1 != y2:
            direction = 1 if y2 > y1 else -1
            base = y2 - 18 * direction
            points = ((x2, y2), (x2 - 10, base), (x2 + 10, base))
        else:
            raise ValueError("G05 arrows must be horizontal or vertical")
        lines.append(_line(x1, y1, x2, y2, stroke_width=4))
        coords = " ".join(f"{x},{y}" for x, y in points)
        lines.append(f'  <polygon points="{coords}" fill="#4b5563"/>')

    # Information flow, not authority or custody. Full nodes are a role
    # performed throughout a peer network, not a central server.
    arrow(505, 450, 740, 450)    # Wallets submit signed transactions.
    arrow(1415, 450, 1180, 450)  # Miners propose blocks to the network.
    arrow(1180, 550, 1415, 550)  # Network relays transactions to miners.
    arrow(960, 605, 960, 740)    # An explorer indexes data from nodes.

    for x, title, body in (
        (65, "Wallets", ("Prepare transactions", "Sign with private keys", "or use a separate signer")),
        (740, "Full node network", ("Independently validate", "transactions and blocks",
                             "Relay eligible data")),
        (1415, "Miners", ("Compete using", "proof of work", "Propose blocks")),
    ):
        lines.append(_box(x, 270, 440, 335, fill="#e8f0fb" if x == 740 else "#f4f7fb",
                          stroke_width=4))
        lines.append(_text(x + 220, 340, title, size=42, weight="700"))
        lines.append(_line(x + 40, 365, x + 400, 365, stroke_width=2))
        for j, line in enumerate(body):
            lines.append(_text(x + 220, 425 + 56 * j, line, size=34))

    lines.append(_text(622, 390, "Signed", size=32, fill="#374151"))
    lines.append(_text(622, 428, "transactions", size=32, fill="#374151"))
    lines.append(_text(1297, 390, "Proposed", size=32, fill="#374151"))
    lines.append(_text(1297, 428, "blocks", size=32, fill="#374151"))
    lines.append(_text(1297, 528, "Transactions", size=32, fill="#374151"))
    lines.append(_text(988, 688, "Ledger data", size=32, anchor="start", fill="#374151"))

    lines.append(_box(680, 740, 560, 190, stroke_width=4))
    lines.append(_text(960, 808, "Block explorers", size=42, weight="700"))
    lines.append(_text(960, 864, "Index and display ledger data", size=34))
    lines.append(_text(960, 906, "for people to inspect", size=34))

    lines.append(_text(960, 1005, "A role is a function, not necessarily a separate machine.",
                       size=36, weight="700"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g05() -> bytes:
    text = """# G05 — Bitcoin network roles

## Section

Part II — II.2 Blockchain and distributed nodes

## Purpose

Distinguish wallets, full nodes, miners and block explorers.
Explain how transaction and block information can flow among them
without introducing a central record keeper.

## Talk track

- “A wallet manages signing access and helps prepare transactions.
  A signing wallet or separate signer uses the necessary private
  keys to authorize a spend. A wallet does not literally hold coins.”
- “A signed transaction may be submitted to one or more nodes. Full
  nodes independently validate transactions and blocks and relay
  eligible information to peers; they maintain their own ledger view.”
- “Miners compete using proof of work. A miner or mining pool can
  assemble a candidate block from eligible transactions and propose
  a block when sufficient proof of work has been found.”
- “A full node still checks a proposed block against its rules;
  miners cannot make invalid transactions valid by doing work.”
- “A block explorer indexes and displays transaction and block data
  obtained from nodes. It is a convenient viewing tool, not a
  replacement for independent validation.”
- “These are functions, not four necessarily separate machines.
  For example, a miner can also operate a full node, and a wallet
  can use its owner's node.”

## Diagram reading order

1. Start at wallets, with signed transactions entering the peer network.
2. Read the full-node validation role.
3. Follow the arrows between nodes and miners: transactions flow
   toward miners, proposed blocks return for independent checks.
4. Follow ledger data to the block explorer.
5. Finish with the distinction between functions and physical machines.

## Caveats

- Arrows show selected information flows, not an exhaustive network
  topology or a mandatory sequence of operations. Full nodes
  exchange data directly with peers, as illustrated in G04.
- Watch-only wallets cannot sign; hardware signers may sign externally.
  Wallets may learn about balances and transactions from nodes or
  service providers; not all wallets provide independent validation.
- Not every consensus-valid unconfirmed transaction is relayed;
  local relay and mempool policies also matter.
- Mining pool participants may perform hashing without individually
  constructing the block template. Nodes validate independently and
  select a valid chain with the greatest cumulative proof of work;
  node count is not a vote.
- Block explorers can be incomplete, stale or incorrect. A display
  alone does not prove validity.
"""
    return text.encode("utf-8")


def render_g06_svg() -> bytes:
    lines = _svg_header("G06 — Blocks and cryptographic hash linkage")
    lines.append(_text(960, 90, "G06 — Blocks and cryptographic hash linkage",
                       size=44, weight="700"))
    lines.append(_text(960, 145, "Each block records the preceding block's hash. Illustrative hashes.",
                       size=34, fill="#374151"))

    def link(x1, y1, x2, y2, broken=False):
        # The arrows indicate the preceding hash value recorded by the next
        # block, not the direction of the stored previous-hash reference.
        if broken:
            mid_x, mid_y = (x1 + x2) // 2, (y1 + y2) // 2
            lines.append(_line(x1, y1, x1 + 45, y1 - 36,
                               stroke="#991b1b", stroke_width=4))
            lines.append(_line(x2 - 45, y2 + 36, x2, y2,
                               stroke="#991b1b", stroke_width=4))
            lines.append(_text(mid_x, mid_y + 18, "×", size=60,
                               weight="700", fill="#991b1b"))
        else:
            lines.append(_line(x1, y1, x2, y2, stroke_width=4))
            lines.append(
                f'  <polygon points="{x2},{y2} {x2-8},{y2+20} {x2-21},{y2+3}" '
                'fill="#4b5563"/>'
            )

    lines.append(_text(100, 210, "Original chain", size=38,
                       weight="700", anchor="start"))
    lines.append(_text(100, 575, "After changing Block B's transactions",
                       size=38, weight="700", anchor="start"))

    for y, altered in ((235, False), (600, True)):
        link(580, y + 228, 720, y + 115)
        link(1200, y + 228, 1340, y + 115, broken=altered)
        blocks = (
            (100, "Block A", "not shown", "Transactions", "4A2F"),
            (720, "Block B", "4A2F", "Transactions changed" if altered else "Transactions",
             "9F20" if altered else "C3D4"),
            (1340, "Block C", "C3D4", "Transactions", "E5F6"),
        )
        for x, label, previous, transactions, current in blocks:
            changed = altered and label == "Block B"
            stale = altered and label == "Block C"
            lines.append(_box(x, y, 480, 270,
                              fill="#fef2f2" if changed else "#f4f7fb",
                              stroke="#991b1b" if changed or stale else "#1f2937",
                              stroke_width=4))
            lines.append(_text(x + 240, y + 60, label, size=40, weight="700"))
            lines.append(_text(x + 240, y + 115, f"Previous hash: {previous}",
                               size=34, weight="700" if stale else "400",
                               fill="#991b1b" if stale else "#111111"))
            lines.append(_text(x + 240, y + 170, transactions, size=34,
                               fill="#991b1b" if changed else "#111111"))
            lines.append(_line(x + 35, y + 190, x + 445, y + 190, stroke_width=2))
            lines.append(_text(x + 240, y + 228, f"Block hash: {current}",
                               size=36, weight="700",
                               fill="#991b1b" if changed else "#111111"))

    lines.append(_text(960, 956, "Mismatch: Block C still records Block B's old hash.",
                       size=36, weight="700", fill="#991b1b"))
    lines.append(_text(960, 1008, "Rewriting a valid chain also requires new proof of work.",
                       size=36, weight="700"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g06() -> bytes:
    text = """# G06 — Blocks and cryptographic hash linkage

## Section

Part II — II.2 Blockchain and distributed nodes

## Purpose

Show how each block records the preceding block's hash and how
changing a block can invalidate linkage to its successor. Preview
why proof of work matters for resistance to rewriting history.

## Talk track

- “A block contains transactions and a header. A cryptographic hash
  is a compact, deterministic digital fingerprint. Bitcoin's block
  hash is computed from its block header, which includes a commitment
  to the transactions (the Merkle root) and the previous block hash.”
- “Read the top row from left to right. Block A's illustrative hash
  4A2F appears in Block B's previous-hash field. Block B's hash C3D4
  appears in Block C's previous-hash field.”
- “In the bottom row, imagine changing the transactions in Block B
  and recomputing the transaction commitment and header hash.
  The new illustrative hash is 9F20 instead of C3D4. Block C has not
  been changed and still records the original C3D4, so the link fails.”
- “A node also checks the transaction commitment and other consensus
  rules. Merely changing stored transaction data without updating
  its commitment would fail validation even before this link check.”
- “Hash linkage exposes the inconsistency; hashing alone does not
  prevent someone from recomputing a chain of hashes. To produce
  a competing valid Bitcoin history, the affected blocks must satisfy
  the rules and proof-of-work requirements. We will explain cumulative
  work and confirmations separately.”

## Diagram reading order

1. Read Block A's hash and Block B's recorded previous hash.
2. Read Block B's hash and Block C's recorded previous hash.
3. Compare the altered Block B in the lower row with the original.
4. Locate the mismatch between its new hash and Block C's old reference.
5. Distinguish hash linkage from proof-of-work resistance to rewriting.

## Caveats

- The short hexadecimal values are illustrative labels, not calculated
  Bitcoin hashes. Actual Bitcoin block hashes are 256-bit values.
  Block A is not necessarily the genesis block; its predecessor is
  outside the illustration.
- The arrows show where a hash value is recorded; the actual stored
  reference in a block is to its predecessor.
- Different data can theoretically share a hash; finding a relevant
  collision or second preimage is computationally infeasible under
  the assumed security of the hash function.
- The lower row illustrates a broken candidate chain, not a valid
  accepted history. Updating the references is not enough to satisfy
  transaction validity, proof of work and chain-selection rules.
- No claim of absolute immutability is made. Confirmations and
  cumulative proof of work affect the risk of reorganization.
"""
    return text.encode("utf-8")


def render_g07_svg() -> bytes:
    lines = _svg_header("G07 — The double-spend problem")
    lines.append(_text(960, 90, "G07 — The double-spend problem", size=44, weight="700"))
    lines.append(_text(960, 145, "Each full node maintains a set of unspent transaction outputs (UTXO set).",
                       size=34, fill="#374151"))
    lines.append(_text(960, 188, "A pays Bob; B pays Carol. Both reference output X (transaction ID + output index).",
                       size=32, fill="#374151"))

    # The arrows show the order of checks and state transitions, not
    # transfers of funds. All changes inside case 1 are tentative.
    cases = (
        (275, "Case 1 — A and B in the same candidate block",
         (
             ("Before the block", "X present in UTXO set", "Available to spend"),
             ("Process payment A", "Remove X from working set", "Add A's spendable outputs"),
             ("Check payment B", "X now absent", "Reject entire block"),
         ),
         "Discard all tentative changes from this candidate block."),
        (600, "Case 2 — Successive blocks on the same chain",
         (
             ("Accept block N with A", "Remove X from UTXO set", "Add A's spendable outputs"),
             ("After block N", "X absent from UTXO set", "A's new outputs recorded"),
             ("Check block N+1 with B", "X still absent", "Reject block N+1"),
         ),
         "Block N remains in this chain; the later block is rejected."),
    )

    for y, heading, steps, outcome in cases:
        lines.append(_text(80, y - 25, heading, size=37, weight="700", anchor="start"))
        for x1, x2 in ((600, 700), (1220, 1320)):
            mid_y = y + 90
            lines.append(_line(x1, mid_y, x2, mid_y, stroke_width=4))
            lines.append(
                f'  <polygon points="{x2},{mid_y} {x2-18},{mid_y-10} '
                f'{x2-18},{mid_y+10}" fill="#4b5563"/>'
            )

        for i, (x, step) in enumerate(zip((80, 700, 1320), steps)):
            heading_text, action, result = step
            rejected = i == 2
            lines.append(_box(x, y, 520, 180,
                              fill="#fef2f2" if rejected else "#e8f0fb",
                              stroke="#991b1b" if rejected else "#1f2937",
                              stroke_width=4))
            lines.append(_text(x + 260, y + 52, heading_text, size=38, weight="700"))
            lines.append(_text(x + 260, y + 104, action, size=34))
            lines.append(_text(x + 260, y + 153, result, size=34,
                               weight="700" if rejected else "400",
                               fill="#991b1b" if rejected else "#111111"))
        lines.append(_text(960, y + 226, outcome, size=34, weight="700"))

    lines.append(_text(960, 950,
                       "Miners propose blocks, but full nodes enforce the spending rule independently.",
                       size=36, weight="700"))
    lines.append(_text(960, 1005,
                       "Competing branches may each contain one spend; nodes choose the valid chain with most cumulative work.",
                       size=32, fill="#374151"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g07() -> bytes:
    text = """# G07 — The double-spend problem

## Section

Part I — I.7 Bitcoin as an alternative

Part II — II.3 Mining and double-spending

## Purpose

Explain not merely that conflicting payments cannot coexist in one
valid history, but how each full node enforces that rule using its
unspent transaction output set (UTXO set).

## Talk track

- “Miners propose blocks, but full nodes enforce the spending rule
  independently.”
- “Alice previously received some Bitcoin. Output X is one specific
  unspent transaction output (UTXO). A would pay Bob; B would pay Carol.
  Both refer to X.”
- “An input identifies the exact earlier output using its transaction
  identifier (TXID) and output index. A full node maintains a UTXO set
  associated with the chain state it is validating, together with the
  output values and spending conditions. It checks each referenced
  output is present, checks authorization and other applicable rules,
  then consumes the inputs and adds the new spendable outputs.”
- “Case 1: a miner proposes a block containing A followed by B.
  The node processes A against a temporary working view of the UTXO
  set. A consumes X, so X is removed and A's new outputs are added.
  When the node checks B, X is no longer present. That makes the
  entire candidate block invalid, not just B. The tentative changes
  from the invalid block are discarded; A is not confirmed by it.”
- “Case 2: a valid block N containing A is already connected. X has
  been removed from the UTXO set and A's new outputs recorded. If a
  later block N+1 extending this chain includes B, its input X is
  missing or spent. That later block is invalid; block N remains
  connected in this history.”
- “Either A or B could be selected on a valid branch. Seeing one first
  does not guarantee confirmation. Two competing branches might
  include different spends; each branch is validated against its
  own predecessor state. A reorganization can undo earlier
  state changes and apply those of the selected valid chain.”
- “Nodes select the valid chain with the greatest cumulative proof of
  work. Confirmations reduce reversal risk but do not guarantee
  absolute finality.”

## Diagram reading order

1. Identify the two competing transactions, both referencing output X.
2. Follow the temporary UTXO state within the same candidate block.
3. Explain why the whole block is rejected when B cannot find X.
4. Follow the persistent UTXO state across accepted block N and the
   subsequent invalid block N+1.
5. Distinguish independent full-node enforcement from mining.
6. Qualify the example: competing branches and reorganizations are
   possible; the rule applies to each valid transaction history.

## Caveats

- The example assumes each payment is otherwise valid and authorized
  and omits fees, change, amounts and unrelated inputs.
- Output X is not the entire wallet balance or a serial number for
  a physical coin. UTXOs are identified by exact transaction outpoints.
- Case 1 assumes A is listed before B in the proposed block. Reversing
  their order would still invalidate a block containing both.
- A missing input cannot be spent regardless of a valid signature.
  Spending conditions and other consensus checks must also pass.
- The same rule applies if a conflicting spend of X appears in any
  later descendant block, not only the immediately following block.
- The diagram does not depict local mempool admission or replacement
  policies for pending payments. Those policies are not consensus
  acceptance of a block. A valid transaction may create multiple
  outputs, and rebroadcasting the identical transaction is distinct
  from creating a conflicting spend.
- No claim is made that the first payment seen must win, pending
  payments are final, or node count is a vote.

## Technical references

- [Bitcoin Developer Guide: Block Chain](https://developer.bitcoin.org/devguide/block_chain.html)
- [Bitcoin Developer Reference: Transactions](https://developer.bitcoin.org/reference/transactions.html)
- [Bitcoin Core: transaction input validation](https://github.com/bitcoin/bitcoin/blob/master/src/consensus/tx_verify.cpp)
- [Bitcoin Core: block connection and validation](https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp)
"""
    return text.encode("utf-8")


def render_g08_svg() -> bytes:
    lines = _svg_header("G08 — Proof of work, chain selection and confirmations")
    lines.append(_text(960, 90, "G08 — Proof of work, chain selection and confirmations",
                       size=44, weight="700"))
    lines.append(_text(960, 145, "Full nodes select the valid chain with the greatest cumulative work.",
                       size=34, fill="#374151"))

    def arrow(x1, y, x2):
        lines.append(_line(x1, y, x2, y, stroke_width=4))
        lines.append(
            f'  <polygon points="{x2},{y} {x2-18},{y-10} {x2-18},{y+10}" '
            'fill="#4b5563"/>'
        )

    # Mining search, block proposal, independent rule enforcement.
    for x1, x2 in ((600, 700), (1220, 1320)):
        arrow(x1, 268, x2)
    for x, title, first, second in (
        (80, "Miners search", "Try many header hashes", "until hash ≤ target"),
        (700, "Miners propose a block", "Successful hash meets target", "Proof is easy to check"),
        (1320, "Full nodes verify", "Check proof of work", "and every consensus rule"),
    ):
        lines.append(_box(x, 185, 520, 165, fill="#e8f0fb" if x == 1320 else "#f4f7fb"))
        lines.append(_text(x + 260, 235, title, size=37, weight="700"))
        lines.append(_text(x + 260, 282, first, size=32))
        lines.append(_text(x + 260, 321, second, size=32))

    lines.append(_text(80, 415,
                       "Competing valid branches — each new block contributes 1 illustrative work unit",
                       size=36, weight="700", anchor="start"))

    # A common ancestor and two illustrative valid branches.
    # The common work cancels when comparing the branches.
    lines.append(_line(330, 612, 435, 552, stroke_width=4))
    lines.append(_line(330, 700, 435, 812, stroke_width=4))
    lines.append(_box(80, 575, 250, 170, fill="#f4f7fb"))
    lines.append(_text(205, 640, "Common", size=37, weight="700"))
    lines.append(_text(205, 690, "block", size=37, weight="700"))

    work_per_block = 1
    branches = (
        ("A", 475, ("A1", "A2", "A3")),
        ("B", 735, ("B1", "B2")),
    )
    totals = {name: len(blocks) * work_per_block for name, _, blocks in branches}
    for name, y, blocks in branches:
        for i, label in enumerate(blocks):
            x = 435 + 355 * i
            if i:
                lines.append(_line(x - 90, y + 77, x, y + 77, stroke_width=4))
            lines.append(_box(x, y, 265, 155,
                              fill="#ecfdf5" if name == "A" else "#f4f7fb",
                              stroke="#166534" if name == "A" else "#1f2937"))
            lines.append(_text(x + 132, y + 52, f"Block {label}", size=36, weight="700"))
            if label == "A1":
                lines.append(_text(x + 132, y + 96, "Payment here", size=32))
                lines.append(_text(x + 132, y + 135, f"+{work_per_block} work unit", size=32))
            else:
                lines.append(_text(x + 132, y + 109, f"+{work_per_block} work unit", size=32))

        selected = totals[name] == max(totals.values())
        lines.append(_box(1490, y, 350, 155,
                          fill="#ecfdf5" if selected else "#f4f7fb",
                          stroke="#166534" if selected else "#1f2937"))
        lines.append(_text(1665, y + 56, f"{totals[name]} work units",
                           size=37, weight="700"))
        lines.append(_text(1665, y + 112, "Selected" if selected else "Valid, not selected",
                           size=34, weight="700" if selected else "400",
                           fill="#166534" if selected else "#111111"))

    confirmations = len(branches[0][2])  # A1 is the containing block.
    lines.append(_text(922, 689,
                       f"Payment: {confirmations} confirmations (its block + {confirmations - 1} following)",
                       size=34, weight="700", fill="#166534"))
    lines.append(_text(960, 1005,
                       "More confirmations reduce reversal risk, but do not guarantee finality.",
                       size=36, weight="700"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g08() -> bytes:
    text = """# G08 — Proof of work, chain selection and confirmations

## Section

Part II — II.3 Mining and double-spending

## Purpose

Explain the mining search, independent validation, cumulative-work
chain selection and the meaning of confirmations.

## Talk track

- “A miner searches for a block header whose cryptographic hash,
  interpreted as a number, is at or below the target. Changing the
  header lets the miner try a different hash. Most attempts fail;
  there is no guaranteed completion time.”
- “A successful hash is inexpensive for another computer to check.
  A smaller target generally requires more attempts. The block
  must also satisfy every other applicable consensus rule; proof
  of work does not make invalid transactions valid.”
- “Two valid blocks may extend the same predecessor, producing
  competing branches. Each full node independently selects the
  valid chain with the greatest cumulative proof of work among
  the chains it knows; this is not a vote by node count.”
- “The diagram assigns one illustrative work unit to each new
  block. The common ancestor's work is shared and cancels in
  the comparison. Branch A adds three units; branch B adds two.
  A is selected in this example; B is valid but not selected.”
- “The example payment appears in block A1. Its containing block
  counts as one confirmation; A2 and A3 add one each, so it has
  three confirmations in the selected chain.”
- “Replacing that confirmed payment would require a competing
  valid history that overtakes the selected chain in cumulative
  work. More confirmations generally make reversal harder under
  the usual security assumptions; they do not guarantee finality.”

## Diagram reading order

1. Trace miner search, block proposal and full-node validation.
2. Start at the shared ancestor and follow the two valid branches.
3. Compare cumulative work added after the common block.
4. Count A1, A2 and A3 to explain the three confirmations.
5. Emphasize that a valid but unselected branch could later gain work.

## Caveats

- The work units are illustrative, not measured hashes, hashrate,
  elapsed time, energy, or actual block-chain work values. A block's
  contribution to chainwork is derived from its proof-of-work target,
  not the actual number of failed hashes or the successful hash's
  exact value. More blocks need not mean more cumulative work.
- The example assumes both branches have passed all consensus
  checks and have the same work per new block. Invalid chains
  are never selected merely because of claimed work.
- Competing branches may temporarily have equal work or be known
  to different nodes. Nodes can temporarily disagree about the tip.
- A transaction outside the selected chain has no confirmations in
  that chain. A reorganization can remove or change confirmations.
- The diagram does not quantify probabilities or prescribe a
  confirmation threshold. Reversal risk depends on network and
  adversarial conditions, among other factors.

## Technical references

- [Bitcoin Developer Guide: Block Chain](https://developer.bitcoin.org/devguide/block_chain.html)
- [Bitcoin Core: proof-of-work target](https://github.com/bitcoin/bitcoin/blob/master/src/pow.h)
- [Bitcoin Core: block connection and validation](https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp)
"""
    return text.encode("utf-8")


def render_g09_svg() -> bytes:
    lines = _svg_header("G09 — Consensus rules and software changes")
    lines.append(_text(960, 90, "G09 — Consensus rules and software changes",
                       size=44, weight="700"))
    lines.append(_text(960, 145, "Publishing software does not automatically change the rules other nodes enforce.",
                       size=34, fill="#374151"))

    def arrow(x1, y, x2, stroke="#4b5563"):
        lines.append(_line(x1, y, x2, y, stroke=stroke, stroke_width=4))
        lines.append(
            f'  <polygon points="{x2},{y} {x2-18},{y-10} {x2-18},{y+10}" '
            f'fill="{stroke}"/>'
        )

    for x1, x2 in ((600, 700), (1220, 1320)):
        arrow(x1, 268, x2)
    for x, title, body1, body2 in (
        (80, "Propose a change", "New consensus rule", "Open for review"),
        (700, "Review and test", "Publish optional software", "No forced adoption"),
        (1320, "Node operators choose", "Run existing or", "changed rules"),
    ):
        lines.append(_box(x, 185, 520, 165, fill="#f4f7fb", stroke_width=4))
        lines.append(_text(x + 260, 235, title, size=38, weight="700"))
        lines.append(_text(x + 260, 282, body1, size=33))
        lines.append(_text(x + 260, 321, body2, size=33))

    lines.append(_text(80, 415,
                       "Hypothetical change: allow more new bitcoin per block",
                       size=36, weight="700", anchor="start"))

    # The identical candidate block is independently checked against
    # two rule sets. This illustrates a rule relaxation (hard fork).
    for x1, y1, x2, y2, head in (
        (530, 625, 700, 562, "700,562 685,580 678,561"),
        (530, 755, 700, 822, "700,822 678,823 685,804"),
    ):
        lines.append(_line(x1, y1, x2, y2, stroke_width=4))
        lines.append(f'  <polygon points="{head}" fill="#4b5563"/>')
    arrow(1220, 562, 1320, stroke="#991b1b")
    arrow(1220, 822, 1320, stroke="#166534")

    lines.append(_box(80, 570, 450, 240, fill="#e8f0fb",
                      stroke="#0f172a", stroke_width=5))
    lines.append(_text(305, 630, "Miner proposes block", size=37, weight="700"))
    lines.append(_text(305, 688, "Subsidy above", size=35))
    lines.append(_text(305, 735, "existing limit", size=35))
    lines.append(_text(305, 780, "Valid proof of work", size=33, weight="700"))

    for y, title, check, result in (
        (475, "Full node: existing rules", "Checks existing subsidy limit",
         "Block exceeds limit"),
        (735, "Full node: changed rules", "Checks changed subsidy limit",
         "Block meets new limit"),
    ):
        lines.append(_box(700, y, 520, 175, fill="#e8f0fb", stroke_width=4))
        lines.append(_text(960, y + 52, title, size=37, weight="700"))
        lines.append(_text(960, y + 103, check, size=33))
        lines.append(_text(960, y + 149, result, size=33))

    lines.append(_box(1320, 475, 520, 175, fill="#fef2f2",
                      stroke="#991b1b", stroke_width=4))
    lines.append(_text(1580, 535, "Block rejected", size=40, weight="700", fill="#991b1b"))
    lines.append(_text(1580, 590, "Even with valid proof of work", size=34))

    lines.append(_box(1320, 735, 520, 175, fill="#ecfdf5",
                      stroke="#166534", stroke_width=4))
    lines.append(_text(1580, 795, "May accept block", size=40, weight="700", fill="#166534"))
    lines.append(_text(1580, 850, "Only if all other rules pass", size=34))

    lines.append(_text(960, 965, "Developers cannot force other nodes to change their rules.",
                       size=37, weight="700"))
    lines.append(_text(960, 1010, "Incompatible rules can lead to separate chains.",
                       size=34, fill="#374151"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g09() -> bytes:
    text = """# G09 — Consensus rules and software changes

## Section

Part II — II.4 Consensus and software changes

Part I — I.7 Bitcoin as an alternative (introductory explanation)

## Purpose

Show why developers cannot unilaterally impose consensus-rule
changes. Distinguish software publication, voluntary adoption
and independent full-node enforcement.

## Talk track

- “Software maintenance can improve performance, portability,
  reliability or other behavior without changing which blocks and
  transactions are valid. Changing monetary consensus rules is
  a different matter.”
- “Developers can propose a new rule, discuss it publicly, review
  and test an implementation and publish software. A published
  version does not automatically change the rules every live node
  enforces. Operators choose the software they run; consensus
  changes may also have activation conditions.”
- “Imagine a hypothetical rule allowing more newly issued Bitcoin
  in a block than the existing subsidy rule permits. A miner
  proposes a block claiming that larger subsidy. Assume the
  proof of work is valid and the block is otherwise well formed.”
- “Full nodes running existing rules independently reject that
  block because the claimed subsidy is too large. This is true
  even if the miner has valid proof of work.”
- “Nodes enforcing the proposed changed rule may accept the block,
  provided its other consensus checks pass. The same candidate
  can therefore be valid under one rule set and invalid under another.”
- “A persistent split can occur if incompatible rule sets attract
  participants and mining support. Publishing code, signaling
  support, or producing work on an invalid branch cannot force
  another node to accept a block rejected by its own rules.”
- “This resistance to unilateral changes helps protect established
  rules but can also make coordinated changes difficult.”

## Diagram reading order

1. Follow the proposal, review and publication process.
2. Explain voluntary software choice and activation.
3. Identify the identical hypothetical candidate block.
4. Compare existing-rule and changed-rule validation outcomes.
5. Emphasize why incompatible rules can produce separate chains.

## Caveats

- The example relaxes an existing monetary rule. It illustrates
  a hard-fork-type change; it is not a claim that such a proposal
  exists or would be adopted or economically successful.
- A block subsidy is newly issued bitcoin, distinct from transaction
  fees. Under existing rules the coinbase reward is bounded by
  the permitted subsidy plus fees; the example assumes fees unchanged
  and the reward exceeds that existing total limit.
- A soft fork instead tightens validity rules so that upgraded
  nodes reject some blocks that older nodes would accept.
  Adoption and enforcement arrangements vary. Not every upgrade
  causes a chain split, and neither the number of nodes nor a
  software release alone determines economic adoption.
- A valid block under changed rules is not necessarily selected:
  nodes also choose among valid chains by cumulative work.
- The example is about independently enforced rules, not a
  guarantee that any particular monetary rule will never change.

## Technical references

- [Bitcoin Developer Guide: Consensus Rule Changes](https://developer.bitcoin.org/devguide/block_chain.html#consensus-rule-changes)
- [Bitcoin Core: block connection and validation](https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp)
"""
    return text.encode("utf-8")


def render_g10_svg() -> bytes:
    lines = _svg_header("G10 — Private keys, public keys and Bitcoin addresses")
    lines.append(_text(960, 90, "G10 — Private keys, public keys and Bitcoin addresses",
                       size=44, weight="700"))
    lines.append(_text(960, 145,
                       "Example: a single-key receiving address using native SegWit key-hash.",
                       size=34, fill="#374151"))

    # Derivation arrows, not payments. This specific address type encodes
    # a public-key hash; other Bitcoin address types differ.
    for x1, x2 in ((505, 740), (1180, 1415)):
        y = 485
        lines.append(_line(x1, y, x2, y, stroke_width=4))
        lines.append(
            f'  <polygon points="{x2},{y} {x2-18},{y-10} {x2-18},{y+10}" '
            'fill="#4b5563"/>'
        )

    for x, title, rows, status, fill, stroke in (
        (65, "Private key", ("Secret number", "Used to sign", "spending transactions"),
         "KEEP SECRET", "#fef2f2", "#991b1b"),
        (740, "Public key", ("Derived from private key", "Used to verify", "digital signatures"),
         "NOT SECRET", "#e8f0fb", "#0f172a"),
        (1415, "Receiving address", ("Encodes a", "public-key hash",
                                     "Payment destination"),
         "SHARE TO RECEIVE", "#ecfdf5", "#166534"),
    ):
        lines.append(_box(x, 300, 440, 380, fill=fill, stroke=stroke, stroke_width=4))
        lines.append(_text(x + 220, 371, title, size=42, weight="700"))
        lines.append(_line(x + 35, 398, x + 405, 398, stroke_width=2))
        for j, row in enumerate(rows):
            lines.append(_text(x + 220, 456 + 49 * j, row, size=34))
        lines.append(_text(x + 220, 635, status, size=33, weight="700", fill=stroke))

    lines.append(_text(622, 410, "Elliptic-curve", size=32, fill="#374151"))
    lines.append(_text(622, 450, "math", size=32, fill="#374151"))
    lines.append(_text(1297, 410, "Hash and", size=32, fill="#374151"))
    lines.append(_text(1297, 450, "encode", size=32, fill="#374151"))

    lines.append(_text(960, 795, "Forward derivation is easy.",
                       size=40, weight="700"))
    lines.append(_text(960, 853,
                       "Recovering the private key from the public key is computationally infeasible",
                       size=35, weight="700"))
    lines.append(_text(960, 900, "with known classical methods.",
                       size=35, weight="700"))
    lines.append(_text(960, 1010, "Share the receiving address — never the private key or recovery words.",
                       size=36, weight="700", fill="#991b1b"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g10() -> bytes:
    text = """# G10 — Private keys, public keys and Bitcoin addresses

## Section

Part II — II.5 Public and private keys

## Purpose

Distinguish the secret authorization credential, its public
verification key and a receiving address. Illustrate derivation
for one common single-key Bitcoin address type.

## Talk track

- “A private key is a secret number in a permitted range. A wallet
  or signing device uses securely generated secret material to
  create or derive private keys. A private key is not a resettable
  website password.”
- “Elliptic-curve mathematics derives the corresponding public
  key from the private key. Creating the public key is easy for
  someone with the private key. Recovering that private key from the
  public key is computationally infeasible with known classical
  methods, assuming sound cryptography and secure key generation.”
- “The private key is used to make a digital signature; the public
  key is used to verify it. Correct signing does not require
  disclosing the private key.”
- “A receiving address is not the same thing as the public key.
  For this native SegWit pay-to-witness-public-key-hash example
  (P2WPKH), hash the public key and encode the witness program in
  the checksummed Bech32 address format.”
- “The payer uses the address to construct an output with the
  corresponding spending condition. Bitcoin remains represented
  by transaction outputs in the ledger; the address is not an
  account containing coins.”
- “Share the intended receiving address when receiving a payment.
  Never share the private key or recovery words. Public information
  alone does not give the ability to create the required signature.”

## Diagram reading order

1. Start with the private key and its secret status.
2. Follow the forward derivation to the public verification key.
3. Follow the hash and encoding step to the example receiving address.
4. Emphasize the computationally one-way relationship and distinct
   roles of signing, verification and receiving.

## Caveats

- This diagram is specifically a single-key native SegWit key-hash
  example. Other address types may encode script hashes, different
  witness programs or an output public key; addresses are not
  universally hashes of a single public key.
- In the depicted P2WPKH case, the witness program is the 20-byte
  HASH160 (RIPEMD-160 of SHA-256) of the serialized public key.
  Bech32 encoding adds a network prefix, witness version and
  checksum. Encoding itself is reversible; it is not encryption.
- Bitcoin private keys are scalars in the secp256k1 group range,
  not arbitrary passwords; wallets may derive multiple keys from
  a single backup. Recovery words can protect or reconstruct
  signing credentials and must be kept secret.
- The public key and address are not signing secrets, but sharing
  or reusing public information can reduce privacy. An address
  should be checked against the intended recipient and network.
- The computational claim assumes current classical cryptographic
  security, not mathematical impossibility or protection against
  every future technology or compromised device.
- No actual keys, recovery material, addresses or transaction
  identifiers are included in the illustration.

## Technical references

- [Bitcoin Developer Guide: Wallets](https://developer.bitcoin.org/devguide/wallets.html)
- [BIP141: Segregated Witness](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki)
- [BIP173: Bech32 addresses](https://github.com/bitcoin/bips/blob/master/bip-0173.mediawiki)
- [BIP350: Bech32m addresses](https://github.com/bitcoin/bips/blob/master/bip-0350.mediawiki)
"""
    return text.encode("utf-8")


def render_g11_svg() -> bytes:
    lines = _svg_header("G11 — Digital signing and signature verification")
    lines.append(_text(960, 90, "G11 — Digital signing and signature verification",
                       size=44, weight="700"))
    lines.append(_text(960, 145, "Single-key native SegWit example (continuing G10)",
                       size=34, fill="#374151"))

    # The wide arrows carry the signed transaction, not private credentials.
    def arrow(x1, y1, x2, y2):
        lines.append(_line(x1, y1, x2, y2, stroke_width=4))
        if x1 == x2:
            points = f"{x2},{y2} {x2-10},{y2-18} {x2+10},{y2-18}"
        else:
            points = f"{x2},{y2} {x2-18},{y2-10} {x2-18},{y2+10}"
        lines.append(f'  <polygon points="{points}" fill="#4b5563"/>')

    arrow(595, 605, 760, 605)
    arrow(1160, 605, 1325, 605)

    # Signing side: the secret and transaction data feed the signing operation.
    lines.append(_box(65, 240, 530, 550, fill="#e8f0fb", stroke="#0f172a"))
    lines.append(_text(330, 300, "Signer", size=42, weight="700"))
    lines.append(_box(90, 335, 230, 125, fill="#fef2f2", stroke="#991b1b"))
    lines.append(_text(205, 385, "Private key", size=34, weight="700"))
    lines.append(_text(205, 426, "Secret", size=32, fill="#991b1b"))
    lines.append(_box(340, 335, 230, 125, fill="#ffffff", stroke="#0f172a"))
    lines.append(_text(455, 385, "Transaction", size=34, weight="700"))
    lines.append(_text(455, 426, "details", size=32))
    arrow(205, 460, 205, 535)
    arrow(455, 460, 455, 535)
    lines.append(_box(100, 535, 460, 135, fill="#ffffff", stroke="#0f172a"))
    lines.append(_text(330, 588, "Create signature", size=37, weight="700"))
    lines.append(_text(330, 635, "using transaction data", size=34))
    lines.append(_text(330, 744, "Private key stays secret.", size=34, weight="700",
                       fill="#991b1b"))

    # The public verification material accompanies the spending transaction.
    lines.append(_box(760, 340, 400, 390, fill="#f4f7fb", stroke="#1f2937"))
    lines.append(_text(960, 400, "Signed transaction", size=38, weight="700"))
    lines.append(_line(790, 430, 1130, 430, stroke_width=2))
    for y, label in ((494, "Transaction details"),
                     (556, "Public key"),
                     (618, "Digital signature")):
        lines.append(_text(960, y, label, size=35))
    lines.append(_text(960, 690, "No private key", size=32, weight="700",
                       fill="#991b1b"))
    lines.append(_text(677, 566, "Send", size=32, fill="#374151"))
    lines.append(_text(1242, 566, "Check", size=32, fill="#374151"))

    # Independent validation: an attacker cannot just supply their own key
    # and signature, because the earlier output fixes the spending condition.
    lines.append(_box(1325, 240, 530, 550, fill="#ecfdf5", stroke="#166534"))
    lines.append(_text(1590, 300, "Independent full node", size=39, weight="700"))
    lines.append(_box(1350, 335, 480, 140, fill="#ffffff", stroke="#166534"))
    lines.append(_text(1590, 386, "Public key matches", size=36, weight="700"))
    lines.append(_text(1590, 433, "the spending condition", size=34))
    lines.append(_box(1350, 520, 480, 140, fill="#ffffff", stroke="#166534"))
    lines.append(_text(1590, 571, "Signature verifies", size=36, weight="700"))
    lines.append(_text(1590, 618, "against transaction data", size=34))
    lines.append(_text(1590, 744, "Both checks must pass.", size=34, weight="700",
                       fill="#166534"))

    lines.append(_text(960, 860, "If either check fails, the node rejects the transaction.",
                       size=38, weight="700", fill="#991b1b"))
    lines.append(_text(960, 923,
                       "Changing a signed payment amount or recipient invalidates the signature.",
                       size=34, fill="#374151"))
    lines.append(_text(960, 1010,
                       "A valid signature is necessary but not sufficient: all other transaction rules must also pass.",
                       size=35, weight="700"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g11() -> bytes:
    text = """# G11 — Digital signing and signature verification

## Section

Part II — II.5 Public and private keys

## Purpose

Show how secret signing credentials authorize a particular spend
while every full node independently checks the authorization
without possessing the secret. Continue the G10 single-key
native SegWit pay-to-witness-public-key-hash (P2WPKH) example.

## Talk track

- “The signer prepares to authorize a particular transaction.
  It uses the private key and a cryptographic digest of the
  transaction data being signed to create a digital signature.
  This is not a picture of a handwritten signature.”
- “The signed transaction includes the transaction details,
  the public key and the signature. The private key is not
  sent to the Bitcoin network. In this example the public key
  and signature are in the input's witness.”
- “How can a full node know that this signature is from the
  appropriate key? It independently retrieves the referenced
  earlier unspent transaction output and checks that the hash
  of the provided public key matches that output's spending
  condition. A signature made using just anyone's private key
  is not sufficient to spend this output.”
- “The node also calculates the appropriate transaction digest
  and verifies the signature using the provided public key.
  It does not need the private key in order to verify the
  signature.”
- “For the usual all-outputs signing mode used in this example,
  changing a payment amount or destination after signing makes
  the original signature fail verification. The altered
  transaction would require new authorization.”
- “Neither the signer nor the miner can exempt a transaction
  from these rules. Each full node independently checks the
  spending authorization, as well as the other consensus rules,
  including the double-spend rules discussed in G07.”

## Diagram reading order

1. The private key and transaction details enter the signing
   operation, on the left.
2. The transaction and its public verification material travel
   to the network; the private key does not.
3. Follow the two distinct authorization checks on the right:
   match the public key to the earlier output's condition,
   then verify the signature against the transaction data.
4. A failing authorization check makes this spend invalid.
   Passing both is necessary, but not sufficient.

## Caveats

- The simple single-key example uses native SegWit P2WPKH
  with an ECDSA signature and SIGHASH_ALL without
  SIGHASH_ANYONECANPAY. The valid witness has the signature
  and public key, and the previous output commits to the
  HASH160 of that key. Different scripts and Taproot
  output types may require different authorization checks.
- Bitcoin signatures commit to data selected by the signature
  hash mode and input type. In this example the signature
  commits to all transaction outputs (including their amounts
  and spending conditions); it does not sign every serialized
  byte of the final transaction. BIP143 defines the digest
  procedure for this witness version. The verifier reconstructs
  that digest from the relevant transaction and previous-output
  data.
- A valid signature demonstrates cryptographic authorization
  under the specified key and rules, not the signer's identity,
  legal title, informed consent or absence of theft. Compromised
  private keys and signing devices can produce valid signatures.
  Verify the intended recipient and amount before signing.
- Other transaction rules still apply, such as the referenced
  output being unspent and input/output value constraints.
  Transaction relay also depends on local policy; successful
  authorization does not guarantee inclusion or confirmation.
- The depiction assumes correct, secure signing; it is not a
  claim that every signing program or device protects its
  secrets. No actual key material or transaction data is shown.

## Technical references

- [Bitcoin Developer Guide: Transactions](https://developer.bitcoin.org/devguide/transactions.html)
- [BIP141: Segregated Witness](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki)
- [BIP143: Transaction Signature Verification for Version 0 Witness Program](https://github.com/bitcoin/bips/blob/master/bip-0143.mediawiki)
"""
    return text.encode("utf-8")


def render_g12_svg() -> bytes:
    # Integer satoshis. These are invented amounts, not a fee recommendation.
    inputs = (60_000, 40_000)
    payments = (50_000, 20_000)
    fee = 1_000
    total_in = sum(inputs)
    total_payments = sum(payments)
    change = total_in - total_payments - fee

    lines = _svg_header("G12 — Transaction inputs, outputs, change and fees")
    lines.append(_text(960, 90, "G12 — Transaction inputs, outputs, change and fees",
                       size=44, weight="700"))
    lines.append(_text(960, 145,
                       "Example: spend complete earlier outputs and return the remainder as change.",
                       size=34, fill="#374151"))

    lines.append(_text(300, 226, "Previous unspent", size=38, weight="700"))
    lines.append(_text(300, 267, "outputs (UTXOs)", size=38, weight="700"))
    lines.append(_text(1620, 247, "New transaction outputs", size=38, weight="700"))

    # Each input spends one previous output in full. Each new output is
    # separately represented. Deliberately no arrow or output box for the fee.
    def arrow(x1, x2, y, label):
        lines.append(_line(x1, y, x2, y, stroke_width=4))
        lines.append(f'  <polygon points="{x2},{y} {x2-18},{y-10} {x2-18},{y+10}" '
                     'fill="#4b5563"/>')
        lines.append(_text((x1 + x2) // 2, y - 24, label, size=32, fill="#374151"))

    for i, (y, value) in enumerate(zip((335, 575), inputs)):
        lines.append(_box(65, y, 470, 155, fill="#f4f7fb", stroke="#1f2937"))
        lines.append(_text(300, y + 55, f"Earlier output {i+1}", size=38, weight="700"))
        lines.append(_text(300, y + 111, f"{value:,} sats", size=40))
        arrow(535, 700, y + 77, f"Input {i+1}")
    lines.append(_text(300, 792, "Both consumed in full.", size=34, weight="700",
                       fill="#991b1b"))

    # The wallet calculates the change from the selected inputs, intended
    # payments and fee. The fee is implicit in the resulting transaction.
    lines.append(_box(700, 300, 520, 435, fill="#e8f0fb", stroke="#0f172a"))
    lines.append(_text(960, 363, "Construct transaction", size=40, weight="700"))
    lines.append(_line(728, 392, 1192, 392, stroke_width=2))
    for y, label, value in (
        (451, "Total inputs", f"{total_in:,} sats"),
        (514, "Total payments", f"−{total_payments:,} sats"),
        (575, "Fee", f"−{fee:,} sats"),
    ):
        lines.append(_text(728, y, label, size=32, anchor="start"))
        lines.append(_text(1192, y, value, size=34, anchor="end"))
    lines.append(_line(728, 603, 1192, 603, stroke_width=2))
    lines.append(_text(728, 672, "Change", size=37, weight="700", anchor="start"))
    lines.append(_text(1192, 672, f"{change:,} sats", size=37, weight="700", anchor="end"))

    for i, (y, label, value) in enumerate((
        (300, "Payment A", payments[0]),
        (455, "Payment B", payments[1]),
        (610, "Spender's change", change),
    )):
        is_change = i == 2
        fill = "#ecfdf5" if is_change else "#f4f7fb"
        stroke = "#166534" if is_change else "#1f2937"
        lines.append(_box(1385, y, 470, 125, fill=fill, stroke=stroke))
        lines.append(_text(1620, y + 45, label, size=37, weight="700"))
        lines.append(_text(1620, y + 94, f"{value:,} sats", size=38))
        arrow(1220, 1385, y + 62, f"Output {i+1}")
    lines.append(_text(1620, 792, "Change is a new unspent output.", size=32,
                       weight="700", fill="#166534"))

    lines.append(_text(960, 881, "Change = total inputs − total payments − fee",
                       size=42, weight="700"))
    lines.append(_text(960, 938,
                       f"{total_in:,} sats − {total_payments:,} sats − {fee:,} sats = {change:,} sats",
                       size=38, weight="700", fill="#166534"))
    lines.append(_text(960, 1010,
                       "After accounting for the payments and the miner's fee, the remaining value becomes change.",
                       size=34, fill="#374151"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g12() -> bytes:
    text = """# G12 — Transaction inputs, outputs, change and fees

## Section

Part II — II.6 Transactions and wallets

## Purpose

Show how a Bitcoin wallet selects complete earlier unspent
transaction outputs (UTXOs) to fund payments and a fee, and
returns the remainder as a new change output. Illustrate
conservation of value using exact integer satoshis.

## Talk track

- “Imagine using two banknotes to pay two bills and receiving
  change. A Bitcoin transaction likewise uses earlier outputs
  in their entirety. An input references a particular earlier
  output and supplies the required spending authorization.”
- “In our example, the wallet selects two unspent outputs:
  60,000 sats and 40,000 sats. The total inputs are 100,000 sats.”
- “The wallet intends to make two payments: 50,000 sats and
  20,000 sats, a total of 70,000 sats. The wallet suggests a fee
  of 1,000 sats. The spender can adjust the fee, causing the
  wallet to recalculate change. With inputs and payments held
  fixed, increasing the fee to 1,100 sats reduces the change to 28,900 sats.”
- “The change is the value that is not paid to the recipients
  or spent on the fee: 100,000 − 70,000 − 1,000 = 29,000 sats.
  The wallet creates a new output for this remainder, typically
  using a fresh address it controls.”
- “The two old outputs are consumed in full. The remainder is
  not an unspent piece of either old output; it is represented
  by a new unspent output under a new spending condition.”
- “In accounting terms, the input value is allocated among
  the two payments, the miner's fee and the change. The
  transaction records three new outputs: the two recipient
  payments and the change. The network can independently
  calculate the fee by subtracting the value of all new
  outputs, including change, from the input total.”
- “The new output total is 99,000 sats. The difference,
  100,000 − 99,000 = 1,000 sats, is the fee. The miner of the
  containing block may claim transaction fees through the
  block's separate coinbase transaction.”
- “The wallet manages these spending credentials and tracks
  outputs; the ledger records the transaction and its outputs.
  No physical coins move between devices.”

## Exact example

| Component | Satoshis |
|---|---:|
| Earlier output 1 | 60,000 |
| Earlier output 2 | 40,000 |
| Total inputs | 100,000 |
| Payment A | 50,000 |
| Payment B | 20,000 |
| Total payments | 70,000 |
| Fee | 1,000 |
| Change | 29,000 |
| Total new outputs (payments plus change) | 99,000 |

- Wallet calculation: change = total inputs − total payments − fee.
- Protocol calculation: fee = total inputs − total new outputs.
- Conservation: 100,000 = 50,000 + 20,000 + 29,000 + 1,000.

## Diagram reading order

1. Start with the two previously unspent outputs on the left.
2. Calculate the total payment and fee, then the remainder.
3. Follow the arrows to the three newly created outputs.
4. Emphasize that the change is itself a new output, and
   that the fee is implicit in the difference of totals.

## Caveats

- The illustration assumes an ordinary valid, non-coinbase
  transaction. If included in an accepted block, the referenced
  unspent outputs are removed from the active-chain UTXO set
  and the new spendable outputs are added. A proposed or relayed
  transaction is not necessarily confirmed.
- The example uses invented amounts, not observed transactions,
  exchange rates or fee recommendations. A satoshi is one
  hundred-millionth of a bitcoin. Fees depend on transaction
  virtual size, fee rate and available block space, not simply
  the amount transferred. A wallet may revise coin selection,
  fee and change together while constructing a transaction.
- An exact match can avoid creating a change output. Depending
  on transaction structure, more than one change output is
  possible. A third party cannot always tell which outputs
  represent payments and which represent change.
- The banknote analogy is only about spending a previous
  denomination in full and returning the remainder. No old
  Bitcoin output is split or partly retained as an unspent
  output; new outputs are created with their own conditions.
- Each input must satisfy its referenced output's conditions,
  and the transaction must pass all other validation rules.
  In particular, the same input cannot be spent twice.
- No actual keys, addresses or transaction identifiers appear.

## Technical references

- [Bitcoin Developer Guide: Transactions — fees and change](https://developer.bitcoin.org/devguide/transactions.html#transaction-fees-and-change)
- [Bitcoin Developer Guide: Block Chain — transaction data](https://developer.bitcoin.org/devguide/block_chain.html)
"""
    return text.encode("utf-8")


def render_g13_svg() -> bytes:
    lines = _svg_header("G13 — Blockchain, wallet software and hardware signer")
    lines.append(_text(960, 90, "G13 — Blockchain, wallet software and hardware signer",
                       size=44, weight="700"))
    lines.append(_text(960, 145,
                       "Example: wallet software with a separate hardware signing device.",
                       size=34, fill="#374151"))

    # Opposing arrows explicitly distinguish observation, authorization
    # and broadcast. Only public information and signing data move between
    # these components; the hardware signer's private keys are not exported.
    def arrow(x1, x2, y, labels):
        lines.append(_line(x1, y, x2, y, stroke_width=4))
        rear = x2 - 18 if x2 > x1 else x2 + 18
        lines.append(f'  <polygon points="{x2},{y} {rear},{y-10} {rear},{y+10}" '
                     'fill="#4b5563"/>')
        for i, label in enumerate(reversed(labels)):
            lines.append(_text((x1 + x2) // 2, y - 28 - 38 * i, label,
                               size=32, fill="#374151"))

    arrow(515, 735, 425, ("Transaction", "data"))
    arrow(735, 515, 635, ("Signed", "transaction"))
    arrow(1185, 1405, 425, ("Unsigned", "transaction"))
    arrow(1405, 1185, 635, ("Signatures",))

    # Ledger and current UTXO state: the latter is maintained by the full node.
    lines.append(_box(65, 250, 450, 510, fill="#f4f7fb", stroke="#1f2937"))
    lines.append(_text(290, 312, "Bitcoin network", size=42, weight="700"))
    lines.append(_text(290, 359, "Full node", size=34, fill="#374151"))
    lines.append(_box(90, 392, 400, 132, fill="#ffffff", stroke="#1f2937"))
    lines.append(_text(290, 441, "Blockchain", size=38, weight="700"))
    lines.append(_text(290, 489, "Transaction history", size=34))
    lines.append(_box(90, 555, 400, 132, fill="#ffffff", stroke="#1f2937"))
    lines.append(_text(290, 604, "UTXO set", size=38, weight="700"))
    lines.append(_text(290, 652, "Tracks unspent outputs", size=32))
    lines.append(_text(290, 725, "Ledger and validation", size=32, weight="700"))

    # This wallet is deliberately watch-only, not a general claim about
    # every software wallet.
    lines.append(_box(735, 250, 450, 510, fill="#e8f0fb", stroke="#0f172a"))
    lines.append(_text(960, 312, "Wallet software", size=42, weight="700"))
    lines.append(_text(960, 359, "Watch-only example", size=34, fill="#374151"))
    lines.append(_line(765, 387, 1155, 387, stroke_width=2))
    for y, label in (
        (442, "Public keys and metadata"),
        (500, "Calculates balance"),
        (558, "Builds transactions"),
        (616, "Broadcasts after signing"),
    ):
        lines.append(_text(960, y, label, size=32))
    lines.append(_text(960, 725, "No private signing keys", size=32, weight="700"))

    # A dedicated signing device protects the credentials and independently
    # displays the proposed payment for the user's review.
    lines.append(_box(1405, 250, 450, 510, fill="#fef2f2", stroke="#991b1b"))
    lines.append(_text(1630, 312, "Hardware signer", size=42, weight="700"))
    lines.append(_text(1630, 359, "Signing device", size=34, fill="#374151"))
    lines.append(_line(1435, 387, 1825, 387, stroke_width=2))
    lines.append(_text(1630, 442, "Protects private keys", size=34, weight="700"))
    lines.append(_text(1630, 500, "Review recipient, amount", size=32))
    lines.append(_text(1630, 548, "and fee on the device", size=32))
    lines.append(_text(1630, 616, "Sign after approval", size=34, weight="700"))
    lines.append(_text(1630, 725, "Private keys stay here", size=32, weight="700",
                       fill="#991b1b"))

    lines.append(_text(960, 849,
                       "The ledger records spendable outputs. The signer holds keys, not bitcoin.",
                       size=37, weight="700"))
    lines.append(_text(960, 923,
                       "The wallet can monitor funds even when the signer is disconnected.",
                       size=36, fill="#374151"))
    lines.append(_text(960, 1010,
                       "Observation does not require private keys. Spending requires authorization.",
                       size=37, weight="700"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g13() -> bytes:
    text = """# G13 — Blockchain, wallet software and hardware signer

## Sections

Part II — II.6 Transactions and wallets; II.7 conceptual
preparation for hardware signing (screenshots deferred under D56).

## Purpose

Distinguish ledger state from wallet records and signing
credentials. Show how wallet software can monitor funds and
prepare transactions while a separate hardware signer
authorizes spending without exporting the private keys.

## Talk track

- “Where are the bitcoins? The blockchain records transactions
  and their spending conditions. A full node independently
  validates its active chain and maintains the resulting
  unspent transaction output (UTXO) set.”
- “Wallet software identifies the outputs it can track using
  its public key information and spending conditions. It uses
  transaction data to display a calculated balance and history.
  Those displays are not themselves the funds.”
- “This example is a watch-only software wallet that uses a
  separate hardware signer. The software can monitor receipts
  and prepare transactions without holding private signing
  keys. Disconnecting the hardware signer does not remove the
  outputs from the ledger.”
- “When spending, the software selects inputs and constructs
  the intended payments, fee and change, as shown in G12.
  It passes transaction details and the needed signing
  metadata to the hardware device.”
- “Review the destination, amount and fee on the device's
  trusted display before approving the signature. The signer
  uses its private keys and returns signatures, not the private
  keys themselves. This is the G11 authorization operation.”
- “The networked wallet finalizes the transaction after all
  required authorizations are present and broadcasts it.
  Full nodes independently check the spending conditions,
  signatures and every other transaction validity rule.”
- “Receiving funds or watching the balance does not inherently
  need a private-key operation. Spending does. A hardware
  signer can remain disconnected while no spending is needed.”
- “The hardware contains signing credentials, not physical or
  digital coins. If the device is lost, recovery depends on
  the relevant backups and wallet configuration, not on
  recovering coins from that device.”

## Diagram reading order

1. The network's full node validates the blockchain and
   maintains the current UTXO set.
2. Transaction data goes to the watch-only wallet.
3. An unsigned transaction and associated signing information
   travel from the wallet to the hardware signer.
4. After approval, signatures return to the wallet.
5. The finalized signed transaction is broadcast to the
   network. Validation and confirmation remain separate.

## Caveats

- The watch-only/hardware-signer division is one wallet
  architecture, not a description of every wallet. A
  full-service software wallet may also manage private signing
  keys and sign locally.
- A synchronized wallet needs appropriate public key and
  script information plus access to relevant transaction
  data. A wallet may use its own full node or a third-party
  server; the trust and privacy implications differ.
  Watch-only data such as extended public keys and output
  descriptors can reveal transaction history and are not
  necessarily information to publish.
- A partially signed Bitcoin transaction (PSBT) can include
  signing metadata as well as the unsigned transaction.
  Depending on the workflow, a signer may return signatures
  within a PSBT or return signed transaction data. The
  diagram abstracts these transport formats.
- A hardware signer is not necessarily air-gapped, and
  its protections depend on the device, software, backups,
  and correct use. Verify payment details and receiving
  addresses against the intended wallet using a trusted
  display when available. Watch-only observation and address
  derivation do not require an ongoing connection to the
  signer once the relevant public information is configured.
- Success in signing is not confirmation of the transaction.
  No actual keys, recovery phrases, production addresses,
  balances, transaction identifiers or device screenshots
  appear. The diagram is illustrative and does not assume
  a live demonstration.

## Technical references

- [Bitcoin Developer Guide: Wallets — signing-only wallets](https://developer.bitcoin.org/devguide/wallets.html#signing-only-wallets)
- [Bitcoin Developer Guide: Transactions](https://developer.bitcoin.org/devguide/transactions.html)
- [BIP174: Partially Signed Bitcoin Transaction Format](https://github.com/bitcoin/bips/blob/master/bip-0174.mediawiki)
"""
    return text.encode("utf-8")


def render_g14_svg() -> bytes:
    from itertools import combinations

    keys = ("A", "B", "C")
    threshold = 2
    pairs = tuple(combinations(keys, threshold))

    lines = _svg_header("G14 — Multisignature authorization and recovery")
    lines.append(_text(960, 90, "G14 — Multisignature authorization and recovery",
                       size=44, weight="700"))
    lines.append(_text(960, 145,
                       "Think of a safe that can be opened using any two of three different keys.",
                       size=34, fill="#374151"))

    # The threshold is a spending condition of the output, not a
    # requirement for three particular hardware devices or people.
    lines.append(_box(65, 220, 870, 580, fill="#f4f7fb", stroke="#1f2937"))
    lines.append(_text(500, 282, "2-of-3 spending condition", size=42, weight="700"))
    lines.append(_text(500, 339, "Three distinct signing keys", size=36, fill="#374151"))

    for x, key in zip((100, 380, 660), keys):
        lines.append(_box(x, 370, 240, 110, fill="#e8f0fb", stroke="#0f172a"))
        lines.append(_text(x + 120, 438, f"Key {key}", size=40, weight="700"))

    lines.append(_text(500, 545, "Any two can authorize a spend", size=36, weight="700"))
    for x, (key1, key2) in zip((100, 380, 660), pairs):
        lines.append(_box(x, 575, 240, 100, fill="#ecfdf5", stroke="#166534"))
        lines.append(_text(x + 120, 637, f"{key1} + {key2}", size=42,
                           weight="700", fill="#166534"))
    lines.append(_text(500, 751, "One key alone is insufficient.", size=36,
                       weight="700", fill="#991b1b"))

    # Recovery status depends on distinct usable keys, not copies or devices;
    # this comparison assumes unavailable keys cannot be restored.
    lines.append(_box(985, 220, 870, 580, fill="#f4f7fb", stroke="#1f2937"))
    lines.append(_text(1420, 282, "Recovery and redundancy", size=42, weight="700"))
    lines.append(_text(1420, 339, "If unavailable keys cannot be recovered", size=34,
                       fill="#374151"))
    for y, unavailable, heading in (
        (370, 1, "One key unavailable"),
        (575, 2, "Two keys unavailable"),
    ):
        remaining = len(keys) - unavailable
        can_authorize = remaining >= threshold
        fill = "#ecfdf5" if can_authorize else "#fef2f2"
        stroke = "#166534" if can_authorize else "#991b1b"
        lines.append(_box(1020, y, 800, 175, fill=fill, stroke=stroke))
        lines.append(_text(1420, y + 49, heading, size=38, weight="700"))
        remainder = "Two usable keys remain" if remaining == 2 else "One usable key remains"
        lines.append(_text(1420, y + 97, remainder, size=34))
        outcome = "Threshold met" if can_authorize else "Not enough keys"
        lines.append(_text(1420, y + 148, outcome, size=36, weight="700", fill=stroke))

    lines.append(_text(960, 860,
                       "Recovery also requires the wallet configuration and spending policy.",
                       size=37, weight="700"))
    lines.append(_text(960, 926,
                       "A lost device is not a lost key if a usable backup can restore it.",
                       size=35, fill="#374151"))
    lines.append(_text(960, 1010,
                       "Anyone controlling two authorized keys can authorize spending.",
                       size=37, weight="700", fill="#991b1b"))
    lines.append("</svg>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def notes_g14() -> bytes:
    text = """# G14 — Multisignature authorization and recovery

## Section

Part II — II.8 Multisignature and inheritance

## Purpose

Illustrate a two-of-three (2-of-3) multisignature spending
condition using a conceptual safe analogy. Explain redundancy,
the distinction between device loss and key loss, recovery
configuration, and the risk of multiple compromised keys.

## Talk track

- “Imagine a safe with three different keys, arranged so any
  two can open it. A Bitcoin output can likewise have a
  spending condition requiring signatures from any two of
  three distinct authorized keys.”
- “Call the keys A, B and C. A and B can authorize a spend,
  as can A and C, or B and C. One key alone is insufficient.
  Two signatures produced using copies of the same key
  do not satisfy this distinct-key threshold.”
- “The keys might be held by one person on separate devices,
  or by different authorized people or organizations. What
  the network verifies is the specified signing condition,
  not the number of devices or the identity of their owners.”
- “Suppose one key becomes permanently unavailable. The other
  two usable signing keys can still meet the threshold if
  the required wallet configuration is available. If two
  keys are permanently unavailable, the one remaining key
  is not enough to authorize a spend under this policy.”
- “Losing a hardware device does not necessarily mean losing
  its signing key. A usable backup, together with any required
  passphrase or other recovery information, may restore that
  key. Backup copies of a key do not create additional distinct
  authorized keys.”
- “Multisignature improves resilience to certain failures and
  compromises, but it does not eliminate risk. Someone who
  compromises one signing key still needs another authorized
  key. Someone who compromises two can meet the spending
  threshold, so security and recovery arrangements both matter.”
- “The wallet configuration matters too. In a conventional
  deterministic multisignature wallet, recovery needs the
  threshold, script type, all cosigner public key information
  and derivation paths, including the public information for
  keys that are unavailable. An appropriate output descriptor
  or equivalent configuration backup helps reconstruct the
  spending conditions.”
- “Inheritance is therefore a planning problem: an authorized
  successor needs a workable, secure route to the necessary
  signing credentials and configuration, not simply possession
  of a hardware wallet. Cryptographic authority to spend is
  distinct from legal entitlement.”

## Diagram reading order

1. Start with the three distinct authorized keys.
2. Read the three possible two-key pairs. Each can meet the
   2-of-3 threshold if both produce valid signatures for the
   intended transaction under the output's spending condition.
3. Compare one permanently unavailable key with two permanently
   unavailable keys; the number of usable keys determines
   whether the threshold can still be met.
4. Distinguish device loss, credential loss, and configuration
   loss. Emphasize that multiple compromised keys are as
   important a concern as multiple missing keys.

## Caveats

- The example is a conventional 2-of-3 multisignature policy,
  such as a P2WSH 2-of-3 script with three distinct public keys.
  It has no alternative recovery branch, timelock path or
  other spending condition. Other wallet policies may behave
  differently.
- A two-key pair satisfies the threshold only when the keys
  correspond to the authorized public keys and their signatures
  are valid for the transaction. All other transaction rules
  must also pass. A third available key allows a choice of
  pairs rather than increasing the required threshold.
- Three devices containing the same key are not three distinct
  keys. Shared seeds, locations, access credentials, or other
  dependencies can also create common failure or compromise
  modes. Separate key sets and thoughtful backup arrangements
  reduce some correlated risks but do not guarantee security.
- Recovery requires enough usable distinct signing credentials
  and the information needed to reconstruct the wallet's
  spending conditions. A public configuration backup may
  contain sensitive wallet metadata; it is not equivalent to
  a private signing key.
- Changing a spending policy does not rewrite already-created
  outputs. A fresh policy normally requires authorizing a
  transaction moving funds to outputs under that policy.
- For inheritance, ensure the planned access arrangements
  match applicable legal requirements. The talk is not
  individualized estate or security advice. No recovery
  service or particular custody arrangement is recommended.
- No actual key material, wallet descriptors, addresses,
  recovery words, private arrangements or production credentials
  are shown. The safe is an analogy, not an illustration of
  a particular physical locking mechanism.

## Technical references

- [Bitcoin Developer Guide: Transactions — multisig](https://developer.bitcoin.org/devguide/transactions.html#multisig)
- [BIP11: M-of-N Standard Transactions](https://github.com/bitcoin/bips/blob/master/bip-0011.mediawiki)
- [Bitcoin Core: Output Script Descriptors](https://github.com/bitcoin/bitcoin/blob/master/doc/descriptors.md)
- [BIP141: Segregated Witness](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki)
"""
    return text.encode("utf-8")


def _artifacts() -> tuple[tuple[str, bytes], ...]:
    return (
        ("G01.svg", render_g01_svg()),
        ("G01-notes.md", notes_g01()),
        ("G02.svg", render_g02_svg()),
        ("G02-notes.md", notes_g02()),
        ("G03.svg", render_g03_svg()),
        ("G03-notes.md", notes_g03()),
        ("G04.svg", render_g04_svg()),
        ("G04-notes.md", notes_g04()),
        ("G05.svg", render_g05_svg()),
        ("G05-notes.md", notes_g05()),
        ("G06.svg", render_g06_svg()),
        ("G06-notes.md", notes_g06()),
        ("G07.svg", render_g07_svg()),
        ("G07-notes.md", notes_g07()),
        ("G08.svg", render_g08_svg()),
        ("G08-notes.md", notes_g08()),
        ("G09.svg", render_g09_svg()),
        ("G09-notes.md", notes_g09()),
        ("G10.svg", render_g10_svg()),
        ("G10-notes.md", notes_g10()),
        ("G11.svg", render_g11_svg()),
        ("G11-notes.md", notes_g11()),
        ("G12.svg", render_g12_svg()),
        ("G12-notes.md", notes_g12()),
        ("G13.svg", render_g13_svg()),
        ("G13-notes.md", notes_g13()),
        ("G14.svg", render_g14_svg()),
        ("G14-notes.md", notes_g14()),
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
