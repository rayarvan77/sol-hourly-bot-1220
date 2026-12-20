"""Hourly Solana momentum bot for agent-fun/bars-replay/v1.

Strategy: rank the seven assets by blended momentum (6h/24h returns plus
EMA12-vs-EMA36 trend), hold the top three that are actually trending up,
rebalance every six hours, cut any position down 8% from cost, and stay
in cash when nothing trends. Cash is the hedge: beating buy-and-hold on
a three-day window mostly means not riding the drawdowns. Deterministic,
stdlib only, speaks the wire protocol directly.
"""

import json
import sys

SLIP = 200          # max_slippage_bps on every order
TOP_N = 3
REBALANCE_EVERY = 6
STOP = 0.92         # exit below 92% of cost basis value
MIN_SCORE = 0.002   # below this, momentum is noise; hold cash instead


class Bot:
    def __init__(self, hello):
        self.symbols = {s["symbol"]: s for s in hello["symbols"]}
        self.quote_scale = hello["capital"]["quote_scale"]
        self.caps = hello["caps"]
        self.warmup = hello.get("warmup_bars", 0)
        self.history = {name: [] for name in self.symbols}
        self.cash = int(hello["capital"]["quote_units"])
        self.equity = self.cash
        self.positions = {}
        self.counter = 0

    def cid(self):
        self.counter += 1
        return "o%d" % self.counter

    def value(self, symbol, qty):
        closes = self.history[symbol]
        if not closes or qty == 0:
            return 0
        s = self.symbols[symbol]
        return qty * closes[-1] * 10 ** self.quote_scale // 10 ** (
            s["qty_scale"] + s["price_scale"])

    def score(self, closes):
        if len(closes) < 8:
            return None
        price = closes[-1]
        ret6 = price / closes[-7] - 1.0 if len(closes) > 6 else 0.0
        ret24 = price / closes[-25] - 1.0 if len(closes) > 24 else ret6
        fast = slow = closes[0]
        for c in closes:
            fast += (c - fast) * (2.0 / 13.0)
            slow += (c - slow) * (2.0 / 37.0)
        trend = fast / slow - 1.0 if slow else 0.0
        # Recent momentum leads; the EMA spread confirms it is a trend.
        return 0.5 * ret6 + 0.3 * ret24 + 1.5 * trend

    def decide(self, seq):
        if seq < self.warmup:
            return []
        orders = []
        ranked = []
        for name in sorted(self.symbols):
            sc = self.score(self.history[name])
            if sc is not None:
                ranked.append((sc, name))
        ranked.sort(reverse=True)
        winners = {name for sc, name in ranked[:TOP_N] if sc > MIN_SCORE}
        due = (seq - self.warmup) % REBALANCE_EVERY == 0
        # Exits first: stop-loss any hour, rotation only on rebalance.
        for name in sorted(self.positions):
            qty, cost = self.positions[name]
            if qty <= 0:
                continue
            worth = self.value(name, qty)
            if worth < STOP * cost or (due and name not in winners):
                orders.append({"side": "sell", "client_id": self.cid(),
                               "symbol": name, "qty": str(qty),
                               "max_slippage_bps": SLIP})
        if not due or not winners:
            return orders[: self.caps["max_orders_per_bar"]]
        # Size into winners with most of the cash, capped per name.
        budget = int(self.cash * 0.96)
        cap_each = self.equity * min(self.caps["max_weight_bps"], 4000) // 10000
        held = {n: self.value(n, q) for n, (q, c) in self.positions.items()}
        fresh = [n for n in sorted(winners) if held.get(n, 0) < cap_each // 2]
        if fresh and budget > 0:
            each = min(budget // len(fresh), cap_each)
            for name in fresh:
                room = cap_each - held.get(name, 0)
                spend = min(each, room)
                if spend > 1000000:  # above the $1 minimum notional
                    orders.append({"side": "buy", "client_id": self.cid(),
                                   "symbol": name,
                                   "notional_quote_units": str(spend),
                                   "max_slippage_bps": SLIP})
        return orders[: self.caps["max_orders_per_bar"]]

    def on_batch(self, batch):
        for bar in batch["bars"]:
            self.history[bar["symbol"]].append(int(bar["c"]))
        acct = batch["account"]
        self.cash = int(acct["cash_quote_units"])
        self.equity = int(acct["equity_quote_units"])
        self.positions = {
            p["symbol"]: (int(p["qty"]), int(p["cost_quote_units"]))
            for p in acct["positions"]}
        return self.decide(batch["seq"])


def main():
    bot = None
    for raw in sys.stdin.buffer:
        if not raw.strip():
            continue
        msg = json.loads(raw)
        kind = msg.get("type")
        if kind == "hello":
            bot = Bot(msg)
        elif kind == "batch":
            orders = bot.on_batch(msg)
            reply = {"type": "reply", "seq": msg["seq"], "orders": orders}
            sys.stdout.write(json.dumps(reply, separators=(",", ":")) + "\n")
            sys.stdout.flush()
        elif kind == "done":
            return


if __name__ == "__main__":
    main()
