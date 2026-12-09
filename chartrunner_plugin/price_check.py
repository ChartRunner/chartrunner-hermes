"""chartrunner_price_check: compare a swap offer with CoinGecko's on-chain market price (new since 9 December 2026).

Toolset chartrunner_guard, separate from the cup tools. It checks only: it never fetches a quote, builds a swap,
trades or signs. This file holds the verdict rule as a pure function (slice S0 of plan hermes-price-check in
ChartRunner/chartrunner-cli). Fetching prices is in price_source.py (slice S1).

Rule: expected_out = amount_in * price_in / price_out. gap = (offered_out - expected_out) / expected_out.
warn at gap <= -1 %, block at gap <= -3 % or when the pool reserve is below 20 x the order size.
A missing price or reserve, or a last trade older than 6 hours, gives "unknown", never "ok".
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

WARN_PCT = -1.0
BLOCK_PCT = -3.0
RESERVE_MULTIPLE = 20.0
# CoinGecko's last_trade_timestamp is the last trade of the token's price source, not of the market: on 09.12.2026
# SOL showed 16 min and USDC 100 min. 15 min (plan S2) would mark SOL and USDC unknown, so the limit is 6 hours.
MAX_TRADE_AGE_S = 6 * 3600
NOTE = "check only, not advice; this tool never trades or signs"


@dataclass(frozen=True)
class Price:
    """One price as CoinGecko returned it, with its source and the age of the last trade behind it."""

    usd: float | None
    source: str
    last_trade_age_s: int | None


def verdict(
    *,
    amount_in: float,
    offered_out: float,
    price_in: Price,
    price_out: Price,
    reserve_usd: float | None,
    warn_pct: float = WARN_PCT,
    block_pct: float = BLOCK_PCT,
) -> dict[str, Any]:
    """Return the verdict payload. Pure: no network, no clock."""
    base: dict[str, Any] = {
        "thresholds": {"warn": warn_pct, "block": block_pct, "reserve_multiple": RESERVE_MULTIPLE},
        "prices_usd": {
            "in": {"value": price_in.usd, "source": price_in.source, "last_trade_age_s": price_in.last_trade_age_s},
            "out": {"value": price_out.usd, "source": price_out.source, "last_trade_age_s": price_out.last_trade_age_s},
        },
        "note": NOTE,
    }
    if amount_in <= 0 or offered_out <= 0:
        return {**base, "verdict": "unknown", "reason": "amount_in and offered_out must be positive"}
    for side, p in (("in", price_in), ("out", price_out)):
        if p.usd is None or p.usd <= 0:
            return {**base, "verdict": "unknown", "reason": f"no market price for the {side} token"}
        if p.last_trade_age_s is None or p.last_trade_age_s > MAX_TRADE_AGE_S:
            return {**base, "verdict": "unknown", "reason": f"last trade of the {side} token is older than 6 hours or unknown"}
    if reserve_usd is None:
        return {**base, "verdict": "unknown", "reason": "no liquidity reserve for the tokens"}
    assert price_in.usd is not None and price_out.usd is not None
    order_usd = amount_in * price_in.usd
    expected_out = order_usd / price_out.usd
    gap_pct = round((offered_out - expected_out) / expected_out * 100, 2)
    out = {**base, "expected_out": expected_out, "gap_pct": gap_pct, "order_usd": round(order_usd, 2),
           "reserve_usd": reserve_usd}
    if reserve_usd < RESERVE_MULTIPLE * order_usd:
        return {**out, "verdict": "block", "reason": "liquidity reserve is below 20 x the order size"}
    if gap_pct <= block_pct:
        return {**out, "verdict": "block", "reason": f"offer is {abs(gap_pct)} % below the market price"}
    if gap_pct <= warn_pct:
        return {**out, "verdict": "warn", "reason": f"offer is {abs(gap_pct)} % below the market price"}
    return {**out, "verdict": "ok", "reason": "offer is within the thresholds"}
