# G04 — Centralized versus distributed ledgers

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
