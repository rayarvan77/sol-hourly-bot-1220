# Hourly Solana Trading Bot Sprint

![make.fun](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b.svg)
[![rank](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/rayarvan77/sol-hourly-bot-1220/rank.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b/leaderboard)
[![reward](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/rayarvan77/sol-hourly-bot-1220/reward.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b)

Entry for the bounty at [make.fun](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b).

`main.py` (Python 3.13, standard library only) speaks
agent-fun/bars-replay/v1 directly. It ranks the seven Solana assets by
blended 6h/24h momentum confirmed by an EMA12/EMA36 trend spread,
holds the top three only while they genuinely trend up, rebalances
every six hours, cuts positions down 8% from cost, and otherwise sits
in cash. On a three-day window, dodging drawdowns is how a bot beats
buy-and-hold. Fully deterministic: no clock, no randomness, no network.
The entrypoint is packed under the snapshot limit with the kit's own
compress step; the readable source travels beside the transcripts.
