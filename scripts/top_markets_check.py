"""Top-20 drift check: does the fixed top-20 list still match the market?

The plugin's list (chartrunner_plugin/links.py TOP_MARKETS) is fixed per release on purpose: the plugin never fetches a
coin list at runtime. This script, run weekly by .github/workflows/top-markets.yml and by hand, rebuilds the list with
the same rules as the README and reports drift, so a person can decide on a release:

    python3 scripts/top_markets_check.py            # exit 0 = no drift, 1 = drift, 2 = a source did not answer

Rules (README "The top-20 list"): the largest coins by market cap on CoinGecko, without stablecoins, wrapped, bridged
and liquid-staking tokens and tokenized gold, and without coins Hyperliquid does not list (or
has delisted). MANUAL_EXCLUDED holds coins left out for a reason no API shows (ChartRunner has no candle history yet).

To keep the list from flapping on rank noise, drift needs a margin: a listed coin counts as gone only when it is not in
the eligible top 25, and a new coin counts as in only when it reaches the eligible top 15.

Sources, both public and free, no key: api.coingecko.com (about 7 calls, spaced for the free rate limit; set
COINGECKO_DEMO_API_KEY to use a free demo key instead) and api.hyperliquid.xyz/info. It only reads.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chartrunner_plugin.links import TOP_COINS, TOP_MARKETS  # noqa: E402

COINGECKO = "https://api.coingecko.com/api/v3/coins/markets"
HYPERLIQUID_INFO = "https://api.hyperliquid.xyz/info"
USER_AGENT = "chartrunner-hermes-top-markets-check (+https://github.com/ChartRunner/chartrunner-hermes)"
EXCLUDED_CATEGORIES = (
    "stablecoins",
    "wrapped-tokens",
    "bridged-tokens",
    "liquid-staking-tokens",
    "tokenized-gold",
)
# Not "real-world-assets-rwa": CoinGecko files infrastructure coins such as Chainlink and Stellar there too, and the
# rule means tokenized assets. Tokenized stocks and treasuries are not perps on Hyperliquid's main dex, so the listing
# check keeps them out.
# Coins that meet the rules on paper but stay out, with the reason. Change together with the README.
MANUAL_EXCLUDED = {
    "NEAR": "ChartRunner has no Hyperliquid candle history for it yet (0.3.0)",
    "BTW": "ChartRunner has no Hyperliquid candle history for it yet (0.3.0)",
}
# CoinGecko symbol -> the coin name the list and Hyperliquid use.
SYMBOL_ALIASES = {"TON": "GRAM"}
LIST_SIZE = 20
KEEP_WITHIN = 25
ENTER_WITHIN = 15
SPACING_S = 13.0  # free public CoinGecko allows a few calls a minute


class SourceError(Exception):
    pass


def _fetch(url: str, data: bytes | None = None) -> object:
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if data is not None:
        headers["Content-Type"] = "application/json"
    key = os.environ.get("COINGECKO_DEMO_API_KEY")
    if key and url.startswith(COINGECKO):
        headers["x-cg-demo-api-key"] = key
    request = urllib.request.Request(url, data=data, headers=headers)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310 (fixed https URLs)
                return json.loads(response.read())
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 2:
                time.sleep(60)
                continue
            raise SourceError(f"{urllib.parse.urlparse(url).hostname} answered {exc.code}") from exc
        except (OSError, ValueError) as exc:
            raise SourceError(f"{urllib.parse.urlparse(url).hostname}: {exc}") from exc
    raise SourceError("unreachable")


def coingecko_markets(category: str | None = None) -> list[dict]:
    query = {"vs_currency": "usd", "order": "market_cap_desc", "per_page": "250" if category else "100", "page": "1"}
    if category:
        query["category"] = category
    body = _fetch(f"{COINGECKO}?{urllib.parse.urlencode(query)}")
    if not isinstance(body, list):
        raise SourceError(f"coingecko {category or 'markets'}: unexpected answer")
    return [row for row in body if isinstance(row, dict)]


def hyperliquid_listed() -> set[str]:
    meta = _fetch(HYPERLIQUID_INFO, b'{"type":"meta"}')
    universe = meta.get("universe") if isinstance(meta, dict) else None
    if not isinstance(universe, list):
        raise SourceError("hyperliquid meta has no universe")
    return {u["name"] for u in universe if isinstance(u, dict) and isinstance(u.get("name"), str) and not u.get("isDelisted")}


def eligible(markets: list[dict], excluded_ids: set[str], listed: set[str]) -> list[tuple[str, str, int]]:
    """(coin, name, CoinGecko rank) in market-cap order, after the rules. First entry wins when a symbol repeats."""
    out: list[tuple[str, str, int]] = []
    seen: set[str] = set()
    for rank, row in enumerate(markets, start=1):
        coin = str(row.get("symbol") or "").upper()
        coin = SYMBOL_ALIASES.get(coin, coin)
        if not coin or coin in seen or row.get("id") in excluded_ids or coin in MANUAL_EXCLUDED or coin not in listed:
            continue
        seen.add(coin)
        out.append((coin, str(row.get("name") or coin), int(row.get("market_cap_rank") or rank)))
    return out


def drift(current: tuple[str, ...], ranked: list[tuple[str, str, int]]) -> dict[str, list[str]]:
    coins = [coin for coin, _, _ in ranked]
    keep = set(coins[:KEEP_WITHIN])
    gone = [coin for coin in current if coin not in keep]
    new = [coin for coin in coins[:ENTER_WITHIN] if coin not in current]
    return {"gone": gone, "new": new}


def proposal(current: tuple[str, ...], ranked: list[tuple[str, str, int]]) -> list[tuple[str, str]]:
    names = dict(TOP_MARKETS)
    return [(coin, names.get(coin, name)) for coin, name, _ in ranked[:LIST_SIZE]]


def main() -> int:
    try:
        markets = coingecko_markets()
        excluded: set[str] = set()
        for category in EXCLUDED_CATEGORIES:
            time.sleep(SPACING_S)
            excluded |= {str(row.get("id")) for row in coingecko_markets(category)}
        listed = hyperliquid_listed()
    except SourceError as exc:
        print(json.dumps({"ok": False, "error": "source_unavailable", "message": str(exc)}, indent=2))
        return 2
    ranked = eligible(markets, excluded, listed)
    found = drift(TOP_COINS, ranked)
    proposed = proposal(TOP_COINS, ranked)
    report = {
        "ok": not (found["gone"] or found["new"]),
        "current": list(TOP_COINS),
        "gone": found["gone"],
        "new": found["new"],
        "proposed": [coin for coin, _ in proposed],
        "eligibleTop25": [{"coin": coin, "name": name, "coingeckoRank": rank} for coin, name, rank in ranked[:KEEP_WITHIN]],
        "proposedBlock": "TOP_MARKETS: tuple[tuple[str, str], ...] = (\n"
        + "".join(f'    ("{coin}", "{name}"),\n' for coin, name in proposed)
        + ")",
    }
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
