# G12 — Transaction inputs, outputs, change and fees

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
