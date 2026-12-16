# C10 — Bitcoin block subsidy

Placement: Part II, II.3. Chart interpretation draft, not a timed slide.

- Objective: explain the difference between newly issued bitcoin (block subsidy) and transaction fees paid from existing bitcoin. A miner may claim up to the scheduled subsidy plus transaction fees. Fees do not create new bitcoin.
- Starting subsidy: 50 BTC per block. The subsidy is halved every 210,000 blocks with integer satoshi truncation. The first reductions are to 25, 12.5, 6.25 and 3.125 BTC. Use integer satoshis and exact rational arithmetic until rendering.
- There are 33 positive-subsidy eras. At block 6,929,999 the scheduled subsidy is still 1 satoshi; from block 6,930,000 it is zero indefinitely under current consensus rules. The display ends at the nominal start of 2050, well before the open-ended zero-subsidy era; the model retains all 34 eras. Zero subsidy does not end block production.
- The linear scale emphasizes the early halvings. Very small positive subsidies appear indistinguishable from zero at chart resolution; the exact values are retained in DS06 and the model. The first zero subsidy is outside the plotted range. The step changes at the starting height of each new era, not gradually.
- Block height is authoritative. At the target ten-minute average block interval, 210,000 blocks take approximately 4 years. The lower axis uses the genesis date 2009-01-03 and a nominal 144 blocks per day. These are not actual historical dates or predictions of future halving dates. The first zero subsidy falls around 2140 on this nominal calendar scale. Actual calendar dates vary. The upper axis retains exact block heights. The first labeled year is 2009, followed by five-year ticks from 2015.
- This is the maximum scheduled subsidy, not circulating supply, actual claimed rewards or spendable balances. The genesis block subsidy is unspendable. C11 illustrates cumulative scheduled issuance and its limit.

Source: Bitcoin mainnet consensus rules; independently calculated (DS06).
https://github.com/bitcoin/bitcoin/blob/master/src/validation.cpp
https://github.com/bitcoin/bitcoin/blob/master/src/kernel/chainparams.cpp
https://github.com/bitcoin/bips/blob/master/bip-0042.mediawiki (BIP 42)
