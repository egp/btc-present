# Question Bank — v0.2 (Draft)

Prepare answers for every question. The audience-facing FAQ is a short subset, not the complete bank. Ask for audience questions first; offer a prompt if needed. Do not attempt to cover every question in the 20-minute Q&A.

## Prioritization

Accessibility: A = accessible without technical background; B = needs some context; C = advanced. Suggested priority: 1 = prepare first, potential audience prompt; 2 = likely follow-up; 3 = specialist or conditional. Presenter readiness is maintained separately, outside the public repository: G = comfortable answering now; Y = needs review or practice; R = needs research or a carefully bounded answer. Priority reflects audience relevance and accessibility, not measured presenter confidence. Reorder after presenter review; high-priority questions rated Y/R receive preparation first. Every question receives sourced answer notes before release, with current legal, tax and technical claims rechecked as appropriate.

| ID | Question | Session | Access | Priority |
|---|---|---|---|---|
| Q01 | What backs Bitcoin? | I | A | 1 |
| Q02 | Why does Bitcoin have value? | I | A | 1 |
| Q03 | Is Bitcoin a Ponzi scheme? | I | A | 1 |
| Q04 | Why does its price fluctuate so much? | I | A | 1 |
| Q05 | Do I have to purchase an entire Bitcoin? | I | A | 1 |
| Q06 | Who controls Bitcoin? | I/II | A | 1 |
| Q07 | Can someone change the 21-million limit? | I/II | B | 1 |
| Q08 | How is Bitcoin different from other cryptocurrencies? | I | A | 1 |
| Q09 | How can I recognize a Bitcoin scam? | I/II | A | 1 |
| Q10 | What happens if my wallet or computer breaks or I lose my keys? | II | A | 1 |
| Q11 | How would my heirs inherit my Bitcoin? | II | A | 1 |
| Q12 | How do exchange custody, ETFs and direct ownership differ? | I | A | 1 |
| Q13 | Where is Bitcoin actually stored? | II | A | 1 |
| Q14 | Can Bitcoin be counterfeited or spent twice? | II | B | 1 |
| Q15 | Why does Bitcoin consume so much electricity? | II | A | 1 |
| Q16 | Is Bitcoin anonymous? | II | A | 2 |
| Q17 | What happens if the Internet goes down? | II | A | 2 |
| Q18 | What happens when all Bitcoin has been mined? | II | B | 2 |
| Q19 | Can governments outlaw Bitcoin? | I/II | A | 2 |
| Q20 | How is Bitcoin taxed? | I/II | A | 2 |
| Q21 | Can quantum computers break Bitcoin? | II | C | 2 |
| Q22 | What can I buy with Bitcoin? | I | A | 2 |
| Q23 | Can I reverse a mistaken payment? | II | A | 2 |
| Q24 | What is a hardware wallet and why use one? | II | A | 1 |
| Q25 | What are recovery words and why must they be protected? | II | A | 1 |
| Q26 | What happens if one key in a 2-of-3 wallet is lost? | II | B | 2 |
| Q27 | What is a Bitcoin halving? | I/II | B | 2 |
| Q28 | Why do transactions have fees and why do fees vary? | II | B | 2 |
| Q29 | How fast can Bitcoin process transactions? | II | B | 2 |
| Q30 | What is the Lightning Network? | II | B | 2 |
| Q31 | How does proof of work and difficulty adjustment work? | II | C | 3 |
| Q32 | What is a hash and what is elliptic curve cryptography? | II | C | 3 |
| Q33 | What is a UTXO and how does change work? | II | C | 3 |
| Q34 | Could a majority of mining power attack Bitcoin? | II | C | 3 |
| Q35 | How do software upgrades and forks affect Bitcoin? | II | C | 3 |
| Q36 | Is a savings account losing value when interest is below inflation? | I | A | 1 |
| Q37 | Does a fixed supply guarantee stable purchasing power? | I | A | 1 |
| Q38 | Can I verify my own transactions without trusting an exchange? | II | B | 2 |
| Q39 | What is a reasonable way to distinguish scams from legitimate wallet software? | II | A | 2 |
| Q40 | What if Bitcoin software has a serious bug? | II | B | 2 |
| Q41 | How long must miners wait before spending their mining rewards? | II | B | 3 |

## Proposed audience-facing prompts

Part I: Q01, Q02, Q04, Q05, Q06, Q12. Consider Q09 or Q37 if space permits.

Part II: Q13, Q10, Q14, Q15, Q24, Q11. Consider Q07 or Q09 if space permits.

Introduce as: Here are a few freebie questions to ask, if you are not sure where to begin. Your own questions are welcome.

## Answer preparation

For each question retain a short answer suitable for spoken delivery, a more detailed answer, sources, verification date where appropriate and caveats. Prepare at least one indexed supplementary slide per question, with diagrams or charts when useful. The optional separate FAQ sheet lists questions only; personal readiness ratings remain private. Tax, regulatory and estate questions require jurisdiction-specific current verification; explain general principles rather than give individualized advice. For unresolved questions acknowledge uncertainty; do not improvise facts or disclose wallet credentials or personal holdings. No answer notes are yet accepted.

Q41 technical starting point: a coinbase output created at height h may be spent in a block at height h+100 or later (approximately 16 hours 40 minutes at the target interval). See [consensus constant](https://github.com/bitcoin/bitcoin/blob/master/src/consensus/consensus.h) and [input validation](https://github.com/bitcoin/bitcoin/blob/master/src/consensus/tx_verify.cpp). Pin the source revision during claim verification. Ordinary transaction outputs have no coinbase maturity restriction.
