"""Offline tests for scripts/top_markets_check.py: the rules and the drift margin, no network."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import top_markets_check as tm  # noqa: E402
from chartrunner_plugin.links import TOP_COINS  # noqa: E402


def row(symbol: str, rank: int, cg_id: str | None = None) -> dict:
    return {"id": cg_id or symbol.lower(), "symbol": symbol.lower(), "name": symbol.title(), "market_cap_rank": rank}


class Rules(unittest.TestCase):
    def test_exclusions(self):
        markets = [row("BTC", 1), row("USDT", 2, "tether"), row("STETH", 3, "staked-ether"), row("TON", 4), row("NEAR", 5), row("FOO", 6), row("BTC", 7, "other-btc")]
        listed = {"BTC", "GRAM", "NEAR", "STETH"}
        ranked = tm.eligible(markets, {"tether", "staked-ether"}, listed)
        # Stablecoin and LST by category, NEAR by the manual list, FOO not on Hyperliquid, the second BTC is a repeat;
        # TON is listed as GRAM.
        self.assertEqual([coin for coin, _, _ in ranked], ["BTC", "GRAM"])

    def test_no_drift_on_rank_noise(self):
        # Current list in order, then two outsiders: a listed coin at eligible rank 21-25 is still kept.
        order = list(TOP_COINS[:18]) + ["NEW1", "NEW2"] + list(TOP_COINS[18:])
        ranked = [(coin, coin, i + 1) for i, coin in enumerate(order)]
        self.assertEqual(tm.drift(TOP_COINS, ranked), {"gone": [], "new": []})

    def test_drift_needs_the_margin(self):
        order = ["NEW1"] + list(TOP_COINS[:-1]) + [f"X{i}" for i in range(10)] + [TOP_COINS[-1]]
        ranked = [(coin, coin, i + 1) for i, coin in enumerate(order)]
        self.assertEqual(tm.drift(TOP_COINS, ranked), {"gone": [TOP_COINS[-1]], "new": ["NEW1"]})

    def test_proposal_keeps_known_names(self):
        ranked = [(coin, "x", i + 1) for i, coin in enumerate(TOP_COINS)]
        self.assertEqual(tm.proposal(TOP_COINS, ranked)[18], ("GRAM", "Gram (Toncoin)"))


if __name__ == "__main__":
    unittest.main()
