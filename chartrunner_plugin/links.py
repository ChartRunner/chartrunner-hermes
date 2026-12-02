"""ChartRunner links. The plugin builds these. It never signs a transaction, and no link opens real-money trading."""

from __future__ import annotations

import re
from urllib.parse import quote, urlparse

ORIGIN = "https://app.chartrunner.xyz"
# Hosts the plugin may talk to. CHARTRUNNER_ORIGIN can only pick one of these (or a local dev server), so a changed
# environment cannot point the agent at a look-alike "ChartRunner".
ALLOWED_HOSTS = frozenset({"app.chartrunner.xyz"})
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1"})

ROOM_RE = re.compile(r"^[0-9A-HJKMNP-TV-Z]{8}$")
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")

# The 20 largest established coins by market cap (stablecoins, real-world-asset tokens and exchange tokens that
# Hyperliquid does not list left out), in rank order. Mirrors HERMES_TOP_MARKETS in the ChartRunner app
# (apps/web/lib/market/universe.ts); a change there lands here in the same release. BTC, ETH and SOL open their Binance
# perps (the app's listed, scored markets); the others open Hyperliquid's market ("hl:<coin>"). Every link is practice
# mode: paper money.
TOP_MARKETS: tuple[tuple[str, str], ...] = (
    ("BTC", "Bitcoin"),
    ("ETH", "Ethereum"),
    ("BNB", "BNB"),
    ("XRP", "XRP"),
    ("SOL", "Solana"),
    ("TRX", "TRON"),
    ("HYPE", "Hyperliquid"),
    ("ZEC", "Zcash"),
    ("DOGE", "Dogecoin"),
    ("XMR", "Monero"),
    ("LINK", "Chainlink"),
    ("ADA", "Cardano"),
    ("XLM", "Stellar"),
    ("BCH", "Bitcoin Cash"),
    ("LTC", "Litecoin"),
    ("UNI", "Uniswap"),
    ("CC", "Canton Network"),
    ("AVAX", "Avalanche"),
    ("GRAM", "Gram (Toncoin)"),
    ("SUI", "Sui"),
)
TOP_COINS = tuple(coin for coin, _ in TOP_MARKETS)
_BINANCE_LISTED = frozenset({"BTC", "ETH", "SOL"})
# Other names a user may type for a listed coin. Toncoin trades on Hyperliquid as GRAM since July 2026.
_ALIASES = {
    **{name.upper().replace(" ", ""): coin for coin, name in TOP_MARKETS},
    "TON": "GRAM", "TONCOIN": "GRAM", "GRAM(TONCOIN)": "GRAM", "XBT": "BTC", "RIPPLE": "XRP", "CANTON": "CC",
}


def market_chart(value: str) -> tuple[str, str] | None:
    """(coin, chart symbol) for one of the top-20 coins, else None. Accepts BTC, btc-perp, BTCUSDT, hl:XRP, Toncoin."""
    text = value.strip().upper().replace(" ", "")
    if text.startswith("HL:"):
        text = text[3:]
    if text.endswith("-PERP"):
        text = text[: -len("-PERP")]
    for suffix in ("/USDT", "-USDT", "USDT", "/USD", "-USD", "USD"):
        if text.endswith(suffix) and len(text) > len(suffix):
            text = text[: -len(suffix)]
            break
    coin = _ALIASES.get(text, text)
    if coin not in TOP_COINS:
        return None
    return coin, (f"{coin}USDT" if coin in _BINANCE_LISTED else f"hl:{coin}")


def origin_of(value: str | None) -> str:
    text = (value or ORIGIN).strip().rstrip("/")
    parsed = urlparse(text)
    host = parsed.hostname or ""
    if parsed.path or parsed.query or parsed.fragment or parsed.username or " " in text:
        raise ValueError("ChartRunner origin must be a bare origin such as https://app.chartrunner.xyz")
    if host in LOCAL_HOSTS and parsed.scheme in ("http", "https"):
        return text
    if parsed.scheme != "https" or host not in ALLOWED_HOSTS:
        raise ValueError("ChartRunner origin must be https://app.chartrunner.xyz (or localhost for development)")
    return text


def normalise_code(value: str) -> str | None:
    """Room, cup, and battle invite codes. Crockford: O is 0, I and L are 1."""
    compact = re.sub(r"[\s\-._]", "", value.upper()).replace("O", "0").replace("I", "1").replace("L", "1")
    return compact if ROOM_RE.fullmatch(compact) else None


def normalise_uuid(value: str) -> str | None:
    text = value.strip().lower()
    return text if UUID_RE.fullmatch(text) else None


def cup_key(value: str) -> str | None:
    return normalise_uuid(value) or normalise_code(value)


def practice_chart_url(origin: str, chart_symbol: str) -> str:
    return f"{origin}/terminal?s={quote(chart_symbol, safe='')}&mode=practice"


def room_url(origin: str, code: str) -> str:
    return f"{origin}/r/{code}"


def battle_lobby_url(origin: str, code: str) -> str:
    return f"{origin}/battles/{code}"


def battle_result_url(origin: str, battle_id: str) -> str:
    return f"{origin}/battles/r/{battle_id}"
