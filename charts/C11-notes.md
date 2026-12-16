# C11 — Bitcoin issuance: new coins and total issued

Placement: Part II, II.3. Chart interpretation draft, not a timed slide.

- Preferred presentation view: combined incremental and cumulative issuance. C10 remains available as the separately approved subsidy-only chart.
- Solid blue steps use the left axis, new BTC per block. Dashed brown line uses the right axis, total scheduled issuance in millions of BTC. Each halving reduces the slope of the cumulative curve: fewer new bitcoin are added per block. The crossing of the curves has no physical meaning because the scales differ.
- The cumulative amount at height h counts the maximum scheduled subsidy for blocks strictly before h, including the genesis block for h greater than zero. Thus height zero has zero accumulated subsidy; at height one it is 50 BTC. Each era contributes its integer satoshi subsidy times the number of completed blocks in that era. Use exact integer and rational arithmetic until rendering. The piecewise linear line represents discrete per-block increments at chart resolution.
- The nominal start of 2050 corresponds to height 2,156,112 and approximately 20,982,232 BTC of scheduled issuance. The exact cap under current consensus rules is 20,999,999.9769 BTC, including the unspendable 50 BTC genesis subsidy, or 20,999,949.9769 BTC excluding genesis. The guide marks the exact scheduled cap; 21 million is its rounded description. The full model retains all 33 paying eras and the open-ended zero-subsidy era starting at height 6,930,000 (around 2140).
- Block height is authoritative. Calendar labels assume 144 blocks per day from 2009-01-03, not actual historical dates or precise future predictions. The chart ends at the nominal start of 2050; omission of later eras is only a display choice.
- The unlabeled vertical line at 2027-01-01 is a nominal calendar reference, not a protocol event or a measured chain height.
- This is maximum scheduled issuance, not circulating supply or actual spendable bitcoin. Miners may claim less than the maximum; lost coins do not change the scheduled limit. Transaction fees are transfers of existing bitcoin and do not create additional issuance.

Source: Bitcoin mainnet consensus rules (DS06). Scheduled maximum issuance, including genesis.
https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp
https://github.com/bitcoin/bitcoin/blob/master/src/kernel/chainparams.cpp
https://github.com/bitcoin/bips/blob/master/bip-0042.mediawiki (BIP 42)
