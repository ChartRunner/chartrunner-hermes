"""Market prices for chartrunner_price_check (slice S1 of plan hermes-price-check). GET only, never trades or signs.

Source: CoinGecko on-chain simple token price,
GET /onchain/simple/networks/{network}/token_price/{addresses}
with the include flags in QUERY. The answer carries, per contract address, token_prices,
total_reserve_in_usd and last_trade_timestamp (unix seconds).

Key: COINGECKO_API_KEY from the environment, never from the chat. COINGECKO_KEY_TYPE picks the pairing of base URL
and header: "pro" -> pro-api.coingecko.com with x-cg-pro-api-key, anything else -> api.coingecko.com with
x-cg-demo-api-key. Without a key the same path is read keyless from api.geckoterminal.com/api/v2. A field the
answer lacks stays None, so the verdict says "unknown" instead of guessing.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Mapping
from urllib.parse import quote, urlencode, urlparse

from .client import USER_AGENT, ApiError
from .price_check import Price

PRO_BASE = "https://pro-api.coingecko.com/api/v3"
DEMO_BASE = "https://api.coingecko.com/api/v3"
KEYLESS_BASE = "https://api.geckoterminal.com/api/v2"
CACHE_S = 30
TIMEOUT_S = 15
MAX_BYTES = 500_000
# last_trade_timestamp only came back with these flags (recorded 09.12.2026, tests/fixtures/coingecko/README.md).
QUERY = {"include_total_reserve_in_usd": "true", "include_inactive_source": "true", "include_24hr_vol": "true",
         "include_market_cap": "true", "include_24hr_price_change": "true"}
NETWORKS = ("solana",)  # The plugin is for Solana swaps; other networks are refused as bad input.

Fetch = Callable[[str, Mapping[str, str]], Any]


@dataclass(frozen=True)
class Endpoint:
    base: str
    headers: dict[str, str]
    source: str


def endpoint(env: Mapping[str, str] | None = None) -> Endpoint:
    """Pick base URL and header from the environment. The key value never leaves this object."""
    env = os.environ if env is None else env
    key = (env.get("COINGECKO_API_KEY") or "").strip()
    if not key:
        return Endpoint(KEYLESS_BASE, {}, "geckoterminal/simple/token_price (keyless)")
    if (env.get("COINGECKO_KEY_TYPE") or "").strip().lower() == "pro":
        return Endpoint(PRO_BASE, {"x-cg-pro-api-key": key}, "coingecko/onchain/simple/token_price (pro)")
    return Endpoint(DEMO_BASE, {"x-cg-demo-api-key": key}, "coingecko/onchain/simple/token_price (demo)")


def _path(network: str, addresses: list[str]) -> str:
    return f"/onchain/simple/networks/{quote(network, safe='')}/token_price/{','.join(quote(a, safe='') for a in addresses)}"


def build_url(ep: Endpoint, network: str, addresses: list[str]) -> str:
    path = _path(network, addresses)
    if ep.base == KEYLESS_BASE:
        path = path.removeprefix("/onchain")
    return f"{ep.base}{path}?{urlencode(QUERY)}"


def fetch_json(url: str, headers: Mapping[str, str]) -> Any:
    host = urlparse(url).hostname
    request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT, **headers})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
            if urlparse(response.geturl()).hostname != host:
                raise ApiError(response.status, "upstream_unavailable", "The price source redirected the request.")
            raw = response.read(MAX_BYTES + 1)
    except ApiError:
        raise
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise ApiError(429, "rate_limited", "The price source is rate limited. Wait before asking again.") from exc
        if exc.code in (401, 403):
            raise ApiError(exc.code, "not_configured", "The price source refused the key or the plan.") from exc
        raise ApiError(exc.code, "upstream_unavailable", "The price source did not answer.") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ApiError(0, "network_error", "Could not reach the price source.") from exc
    if len(raw) > MAX_BYTES:
        raise ApiError(200, "schema_mismatch", "The price source's answer was too large.")
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ApiError(200, "schema_mismatch", "The price source answered in an unknown format.") from exc


def _num(raw: Any) -> float | None:
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    return value if value == value and value not in (float("inf"), float("-inf")) else None


def _lookup(table: Any, address: str) -> Any:
    if not isinstance(table, dict):
        return None
    if address in table:
        return table[address]
    lowered = {str(k).lower(): v for k, v in table.items()}
    return lowered.get(address.lower())


def parse(body: Any, addresses: list[str], *, source: str, now_s: float) -> dict[str, tuple[Price, float | None]]:
    """Map each address to (Price, total_reserve_in_usd). Missing fields stay None. Pure."""
    attrs = body.get("data", {}).get("attributes", {}) if isinstance(body, dict) and isinstance(body.get("data"), dict) else {}
    out: dict[str, tuple[Price, float | None]] = {}
    for address in addresses:
        usd = _num(_lookup(attrs.get("token_prices"), address))
        stamp = _num(_lookup(attrs.get("last_trade_timestamp"), address))
        age = int(max(0, now_s - stamp)) if stamp is not None else None
        reserve = _num(_lookup(attrs.get("total_reserve_in_usd"), address))
        out[address] = (Price(usd=usd, source=source, last_trade_age_s=age), reserve)
    return out


class PriceSource:
    """Reads prices with a 30-second cache per (network, address set)."""

    def __init__(self, fetch: Fetch | None = None, env: Mapping[str, str] | None = None, clock: Callable[[], float] = time.time):
        self._fetch = fetch or fetch_json
        self._env = env
        self._clock = clock
        self._cache: dict[tuple[str, tuple[str, ...]], tuple[float, Any, str]] = {}

    def prices(self, network: str, addresses: list[str]) -> dict[str, tuple[Price, float | None]]:
        ep = endpoint(self._env)
        key = (network, tuple(sorted(addresses)))
        now = self._clock()
        hit = self._cache.get(key)
        if hit is not None and now - hit[0] < CACHE_S and hit[2] == ep.source:
            body = hit[1]
        else:
            body = self._fetch(build_url(ep, network, addresses), ep.headers)
            self._cache[key] = (now, body, ep.source)
        return parse(body, addresses, source=ep.source, now_s=now)
