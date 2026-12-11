# SOFR futures: what volume and open interest say about a challenger exchange

*Kaylee Wang · December 2026*

This note looks at the U.S. SOFR futures market through two numbers, volume and open
interest (OI), and asks what they reveal about FMX, the LCH-cleared exchange that has
been competing with CME since 2024. It complements the Treasury (TLT) results in this
repo, where regime-aware positioning mattered most for long-duration rates.

## 1. The contract in one paragraph

A three-month SOFR future (CME code SR3) settles on the compounded Secured Overnight
Financing Rate over its reference quarter. It is quoted as 100 minus that rate, so a
price of 96.25 implies 3.75%. One basis point is worth $25 per contract. A one-month
contract (SR1) tracks the arithmetic average over a calendar month. Traders strip
consecutive quarterly contracts together (packs and bundles) to hedge or express views
on the path of the Fed's policy rate over several years.

## 2. Volume vs open interest

| | Volume | Open interest |
|---|---|---|
| Measures | Contracts traded in a day | Contracts still open at the end of the day |
| Tells you | How active the market is today | How much risk participants choose to *keep* there |
| Moves on | News, data releases, rolls, incentives | New hedges and positions, minus closures and expiries |

Reading them together:

- **Volume up, OI up**: new positions are being opened. This is real adoption.
- **Volume up, OI flat**: the same risk is changing hands (day trading, rolls, or
  activity driven by fee incentives). Busy, but not sticky.
- **Volume flat, OI up**: steady accumulation of longer-held hedges.
- **OI falling into an expiry**: normal; check the next contract month before
  concluding interest is leaving.

The **OI-to-ADV ratio** (days of volume needed to turn over the open positions) is a
compact way to compare venues: a low ratio means activity without commitment.

## 3. The incumbent: CME

- 2025 was CME's third straight record year for SOFR futures and options, at close to
  5.4 million contracts a day ([CME Rates Recap, Jan 2026][cme-jan26]).
- Activity rose further in 2026. March set a record of 9.4 million SOFR futures and
  options contracts a day ([CME, Apr 2026][cme-apr26]), and SOFR futures OI passed
  15.8 million contracts in June, an all-time high, as Fed uncertainty kept hedging
  demand high ([CME Rates Recap, Jul 2026][cme-jul26]).
- CME's daily SOFR report for mid-December 2025 showed futures averaging about 4.1
  million contracts a day against roughly 15.2 million contracts of open interest
  ([CME SOFR Market Overview][cme-sofr]). That is an OI-to-ADV ratio of about 3.7:
  positions are held for days to weeks, not minutes.

## 4. The challenger: FMX

**Timeline.** FMX, built by BGC with a group of banks and trading firms, opened with
SOFR futures in September 2024, added 2-year and 5-year Treasury futures in May 2025
([Markets Media][mm-ust]), and listed the full Treasury futures curve in August 2026
([BGC Q3 2026 call][bgc-q3]). Its futures clear at LCH, which runs a listed-rates
service that portfolio-margins them against interest rate swaps cleared at SwapClear
([LSEG][lch]).

**Why that matters.** Many dealers and funds hold much larger swap books at LCH than
at CME. If a SOFR hedge offsets swap risk in the same clearinghouse, it can lower the
initial margin the firm must post ([Clarus, Q1 2026][clarus-q1]). FMX's pitch is
capital efficiency, not a cheaper or tighter order book.

**What the numbers show.**

| Period | Signal | Source |
|---|---|---|
| Nov 2024 | Early volumes called underwhelming; clearing access and limits on non-U.S. users blamed | [Risk.net][risk] |
| Q3 2025 | SOFR ADV and OI both roughly tripled from the prior quarter | [Finance Magnates][fm-q3-25] |
| Q4 2025 | SOFR ADV +82% and OI +97% vs Q3 | [Markets Media][mm-q4] |
| Dec 2025 | 0.65% of USD SOFR futures notional; monthly notional about $621bn vs $13bn a year earlier | [Clarus][clarus-2025] |
| Q1 2026 | 0.60% share; $2.39tn notional, up 18x year over year | [Clarus][clarus-q1] |
| Q3 2026 | Futures ADV above 80,000 contracts, about 7x a year earlier; 112,000 a day in September | [BGC Q3 2026 call][bgc-q3] |

Three readings:

1. **Open interest is growing at least as fast as volume.** In Q4 2025, OI grew faster
   than volume (+97% vs +82%). By the logic of section 2, that points to positions being
   held at LCH, which is exactly where the margin offset pays off. Rising volume with
   flat OI would have suggested incentive-driven churn instead. FMX does run a volume
   incentive program for SOFR ([CFTC filing, Aug 2026][cftc]), so OI is the cleaner
   adoption signal.
2. **Share is still under 1%.** Rapid growth from a tiny base has not yet changed the
   structure of a market where CME holds over 99% of notional. Clarus suggests about
   5% would mark real competition ([Clarus, Q1 2026][clarus-q1]).
3. **The 2026 numbers mix products.** BGC reports one futures ADV for SOFR and
   Treasury futures together, and the August listing of the full Treasury curve drove
   the September jump. SOFR share in Q3 2026 can't be computed from those figures; it
   needs a venue-level split such as Clarus CCPView or FMX's own daily statistics.

## 5. What I would track every day

| Metric | Why | How |
|---|---|---|
| Volume and OI share by contract, in notional | Contracts differ in size across products | FMX and CME daily bulletins |
| OI-to-ADV ratio, FMX vs CME | Separates sticky positions from churn | `OI / 20-day average volume` |
| Share by tenor (front year vs 2–5 years out) | Swap hedgers use the back months; margin offsets should show up there first | OI by contract month |
| Share of volume in packs, bundles and spreads | Curve trades are what swap desks run | Exchange spread statistics |
| OI around incentive-program changes | Tests whether activity survives when rebates end | Event window on program dates |
| Large open interest holders | Breadth of real users, not just market makers | CFTC Commitments of Traders |

These would fit the warehouse in this repo: a raw table of daily exchange statistics,
a staging model per venue, and a mart with share and turnover by contract month, tested
the same way as the price data (one row per venue, contract and day; OI never negative;
venue shares summing to 100%).

## 6. Questions this leaves open

- How much LCH initial margin does a typical swap-hedging SOFR position actually save?
  The answer sets how large FMX's share can get.
- Does FMX OI concentrate in back months, as the swap-hedging story predicts?
- Does the Treasury clearing mandate, which pushes more cash Treasury and repo activity
  into central clearing, strengthen the case for keeping futures and cash risk at
  related clearinghouses?

## Sources

- [CME Group, Rates Recap: A first-rate year in review (Jan 2026)](https://www.cmegroup.com/news/2026/2026-01-rates-recap.html)
- [CME Group press release, 2 Apr 2026](https://www.cmegroup.com/media-room/press-releases/2026/4/02/cme_group_reachesall-timerecordmonthlyandquarterlyaveragedailyvo.html)
- [CME Group, Rates Recap (Jul 2026)](https://www.cmegroup.com/news/2026/2026-07-rates-recap.html)
- [CME Group, SOFR Market Overview report (figures as of 19 Dec 2025; the report updates daily)](https://www.cmegroup.com/reports/sofr-market-overview-report.pdf)
- [Markets Media, BGC Group launches U.S. Treasury futures](https://www.marketsmedia.com/bgc-group-launches-u-s-treasury-futures)
- [BGC Group Q3 2026 earnings call transcript](https://www.earningswhispers.com/transcript/BGC/Q32026)
- [LSEG, LCH Listed Rates](https://www.lseg.com/en/post-trade/clearing/lch-services/listed-rates)
- [Clarus FT, Q1 2026 exchange/CCP shares of cleared rates derivatives](https://www.clarusft.com/q1-2026-exchange-ccp-shares-of-cleared-rates-derivatives/)
- [Clarus FT, 2025 rates ETD exchange and CCP competition](https://www.clarusft.com/2025-rates-etd-exchange-and-ccp-competition/)
- [Risk.net, Clearing bottlenecks blamed for muted volumes at FMX (Nov 2024)](https://www.risk.net/markets/7960344/clearing-bottlenecks-blamed-for-muted-volumes-at-fmx)
- [Finance Magnates, BGC Q3 2025 results](https://www.financemagnates.com/institutional-forex/bgc-reports-record-quarter-with-31-jump-in-revenue-and-strong-earnings)
- [Markets Media, FMX Futures Exchange increases volumes (Feb 2026)](https://www.marketsmedia.com/fmx-futures-exchange-increases-volumes/)
- [CFTC, FMX rule filing: SOFR volume incentive program (Aug 2026)](https://www.cftc.gov/IndustryOversight/IndustryFilings/TradingOrganizationRules/62469)

[cme-jan26]: https://www.cmegroup.com/news/2026/2026-01-rates-recap.html
[cme-apr26]: https://www.cmegroup.com/media-room/press-releases/2026/4/02/cme_group_reachesall-timerecordmonthlyandquarterlyaveragedailyvo.html
[cme-jul26]: https://www.cmegroup.com/news/2026/2026-07-rates-recap.html
[cme-sofr]: https://www.cmegroup.com/reports/sofr-market-overview-report.pdf
[mm-ust]: https://www.marketsmedia.com/bgc-group-launches-u-s-treasury-futures
[bgc-q3]: https://www.earningswhispers.com/transcript/BGC/Q32026
[lch]: https://www.lseg.com/en/post-trade/clearing/lch-services/listed-rates
[clarus-q1]: https://www.clarusft.com/q1-2026-exchange-ccp-shares-of-cleared-rates-derivatives/
[clarus-2025]: https://www.clarusft.com/2025-rates-etd-exchange-and-ccp-competition/
[risk]: https://www.risk.net/markets/7960344/clearing-bottlenecks-blamed-for-muted-volumes-at-fmx
[fm-q3-25]: https://www.financemagnates.com/institutional-forex/bgc-reports-record-quarter-with-31-jump-in-revenue-and-strong-earnings
[mm-q4]: https://www.marketsmedia.com/fmx-futures-exchange-increases-volumes/
[cftc]: https://www.cftc.gov/IndustryOversight/IndustryFilings/TradingOrganizationRules/62469
